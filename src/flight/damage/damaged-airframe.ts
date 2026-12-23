// The airframe that is left after parts break (damage model spec §4). Pure and memoised per base
// airframe and set of broken parts. The broken parts' strips, hull points and body elements go;
// engines and legs stay in place (their indexes key subsystems and outputs), marked broken. Mass,
// centre of mass and inertia follow the remaining parts, and every model-frame position moves so
// the origin stays at the new centre of mass.

import { type Vec3, vec3Add } from '@usf/core';
import type { Airframe } from '../airframe.js';
import { type Mat3, vec3Scale, vec3Sub } from '../math.js';
import { mat3Add, type Part, type PartModel, parallelAxis } from './parts.js';
import { corners, type Primitive } from './primitive.js';

export interface Damaged {
  readonly airframe: Airframe;
  /** The new centre of mass in the base airframe's model frame. */
  readonly cgShiftBody: Vec3;
}

/** A remaining part with fewer hull points than this gets its primitive's corners (spec §6). */
const MIN_HULL_POINTS = 4;
const ZERO: Vec3 = { x: 0, y: 0, z: 0 };

const memo = new WeakMap<Airframe, Map<string, Damaged>>();

function shiftPrimitive(p: Primitive, d: Vec3): Primitive {
  return { ...p, center: vec3Sub(p.center, d) };
}

function shiftPart(p: Part, d: Vec3): Part {
  return {
    ...p,
    cg: vec3Sub(p.cg, d),
    attach: vec3Sub(p.attach, d),
    primitive: shiftPrimitive(p.primitive, d),
    ...(p.drawn === undefined ? {} : { drawn: p.drawn.map((q) => vec3Sub(q, d)) }),
  };
}

function inertiaOf(parts: readonly Part[], about: Vec3): Mat3 {
  let sum: Mat3 = [0, 0, 0, 0, 0, 0, 0, 0, 0];
  for (const p of parts) {
    sum = mat3Add(sum, mat3Add(p.inertiaBody, parallelAxis(p.massKg, vec3Sub(p.cg, about))));
  }
  return sum;
}

function build(base: Airframe, model: PartModel, broken: ReadonlySet<string>): Damaged {
  const gone = (i: number | undefined): boolean =>
    i === undefined || broken.has(model.parts[i]?.id ?? '');
  const kept = model.parts.filter((p) => !broken.has(p.id));

  // mass and centre of mass
  const massKg = kept.reduce((s, p) => s + p.massKg, 0);
  const lost = model.parts.filter((p) => broken.has(p.id));
  // the parts' centre of mass, before and after (the budget's may sit a little off the origin)
  const cgOf = (ps: readonly Part[], m: number): Vec3 =>
    vec3Scale(
      ps.reduce((s, p) => vec3Add(s, vec3Scale(p.cg, p.massKg)), ZERO),
      1 / m,
    );
  const allMass = model.parts.reduce((s, p) => s + p.massKg, 0);
  const d = vec3Sub(cgOf(kept, massKg), cgOf(model.parts, allMass));

  // inertia: the published tensor less the lost parts, about the new centre of mass; floored by
  // the kept parts' own sum where that would leave it smaller (box inertias are estimates)
  let inertia = base.inertiaBody;
  for (const p of lost) {
    inertia = mat3Add(inertia, mat3Add(p.inertiaBody, parallelAxis(p.massKg, p.cg)), -1);
  }
  inertia = mat3Add(inertia, parallelAxis(massKg, d), -1);
  const floor = inertiaOf(
    kept.filter((p) => p.kind === 'root'),
    d,
  );
  if (inertia[0] < floor[0] || inertia[4] < floor[4] || inertia[8] < floor[8]) {
    inertia = inertiaOf(kept, d);
  }

  // elements
  const stripPart: number[] = [];
  const strips = base.strips.flatMap((s, i) => {
    const pi = model.stripPart[i];
    const from = base.strips.findIndex((o) => o.surface === s.carriedFrom);
    if (gone(pi) || (from >= 0 && gone(model.stripPart[from]))) {
      return [];
    }
    stripPart.push(pi as number);
    return [{ ...s, point: vec3Sub(s.point, d) }];
  });
  const hullPart: number[] = [];
  const hull: Vec3[] = [];
  model.parts.forEach((p, pi) => {
    if (broken.has(p.id)) {
      return;
    }
    const own = base.hull.filter((_, i) => model.hullPart[i] === pi);
    // a gear part stands on its wheels while one of its legs does
    const onWheels =
      p.kind === 'gear' &&
      model.parts.some((l) => l.kind === 'leg' && l.parent === p.id && !broken.has(l.id));
    let points: readonly Vec3[] = own;
    if (p.kind !== 'leg' && p.kind !== 'prop' && !onWheels) {
      // The hull wraps the whole aircraft: with a part gone, what stood behind it is bare, and the
      // hull has few points there or none. What is drawn of each part touches the ground, as on
      // debris; without a visual model, a part with too few hull points has its primitive's corners.
      points = p.drawn ?? (own.length < MIN_HULL_POINTS ? [...own, ...corners(p.primitive)] : own);
    }
    for (const q of points) {
      hull.push(vec3Sub(q, d));
      hullPart.push(pi);
    }
  });
  const bodyPart: number[] = [];
  const bodies = base.bodies.flatMap((b, i) => {
    const pi = model.bodyPart[i];
    if (gone(pi)) {
      return [];
    }
    bodyPart.push(pi as number);
    return [{ ...b, point: vec3Sub(b.point, d) }];
  });
  const slenderBodies = base.slenderBodies.map((b) => ({ ...b, point: vec3Sub(b.point, d) }));
  const airbrakes = base.airbrakes.map((b) => ({ ...b, point: vec3Sub(b.point, d) }));
  const engines = base.engines.map((e, i) => {
    const prop = model.parts.find((p) => p.kind === 'prop' && p.engineIndex === i);
    const off = gone(model.enginePart[i]) || (prop !== undefined && broken.has(prop.id));
    return {
      ...e,
      thrustPoint: vec3Sub(e.thrustPoint, d),
      ...(off ? { broken: true } : {}),
    };
  });
  const legs = base.legs.map((l, i) => ({
    ...l,
    contact: vec3Sub(l.contact, d),
    ...(gone(model.legPart[i]) ? { broken: true } : {}),
  }));
  const nodes = new Map<string, Vec3>();
  for (const [name, p] of base.nodes) {
    nodes.set(name, vec3Sub(p, d));
  }

  const parts: PartModel = {
    parts: model.parts.map((p) => shiftPart(p, d)),
    stripPart,
    hullPart,
    bodyPart,
    enginePart: model.enginePart,
    legPart: model.legPart,
    broken,
  };
  const stowed = hullPart.map((pi) => ['gear', 'leg'].includes(model.parts[pi]?.kind ?? ''));
  const hullGearUp = {
    points: hull.filter((_, i) => !stowed[i]),
    part: hullPart.filter((_, i) => !stowed[i]),
  };
  return {
    airframe: {
      ...base,
      ...(base.hullGearUp === undefined ? {} : { hullGearUp }),
      massKg,
      inertiaBody: inertia,
      strips,
      bodies,
      slenderBodies,
      airbrakes,
      engines,
      legs,
      hull,
      nodes,
      parts,
    },
    cgShiftBody: d,
  };
}

/** The airframe left when `broken` parts are gone (spec §4); the base itself when none are. */
export function damagedAirframe(base: Airframe, broken: ReadonlySet<string>): Damaged {
  const model = base.parts;
  if (model === undefined || broken.size === 0) {
    return { airframe: base, cgShiftBody: ZERO };
  }
  const key = [...broken].sort().join('|');
  let byKey = memo.get(base);
  if (byKey === undefined) {
    byKey = new Map();
    memo.set(base, byKey);
  }
  let d = byKey.get(key);
  if (d === undefined) {
    d = build(base, model, new Set(broken));
    byKey.set(key, d);
  }
  return d;
}
