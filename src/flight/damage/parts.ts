// Breakable parts (damage model spec §1): the airframe split into the parts of the colliders file,
// one per propeller and one per gear leg; which part owns each strip, hull point, body element,
// engine and leg; each part's mass (from the fsim mass budget), centre of mass, inertia and the
// point where it is attached to its parent. Built once per airframe; pure.

import { QUAT_IDENTITY, type Quat, quatRotateVec3, type Vec3, vec3Add } from '@usf/core';
import type { Airframe } from '../airframe.js';
import type { FsimMassLine } from '../fsim.js';
import {
  type Mat3,
  mat3FromQuat,
  mat3Mul,
  mat3Transpose,
  vec3Cross,
  vec3Dot,
  vec3Normalize,
  vec3Scale,
} from '../math.js';
import {
  closestPoint,
  contains,
  corePoint,
  corners,
  type Primitive,
  signedDistance,
} from './primitive.js';

export type PartKind = 'root' | 'wing' | 'stab_h' | 'stab_v' | 'nose' | 'prop' | 'gear' | 'leg';

export interface Part {
  /** Primitive name (`Wing_Upper_R`, `Nose` …), or `Prop_<n>` / `Leg_<index>`. */
  readonly id: string;
  readonly kind: PartKind;
  /** The part it hangs on; undefined for the root (the fuselage). */
  readonly parent: string | undefined;
  readonly primitive: Primitive;
  readonly massKg: number;
  /** Centre of mass, model frame. */
  readonly cg: Vec3;
  /** About its own centre of mass, model axes (assumed: a uniform box of the primitive's size). */
  readonly inertiaBody: Mat3;
  /** Attachment point (spec §2), model frame. */
  readonly attach: Vec3;
  /** Prop, nose or nacelle: the engine it carries. */
  readonly engineIndex?: number;
  readonly legIndex?: number;
  /**
   * The extreme points of the model's meshes that go with the part, model frame: a piece of debris
   * and a damaged aircraft touch the ground with what is drawn of them (damage model spec §4, §6).
   * None without a visual model.
   */
  readonly drawn?: readonly Vec3[];
}

export interface PartModel {
  readonly parts: readonly Part[];
  /** Per `airframe.strips` index: index into `parts`. */
  readonly stripPart: readonly number[];
  readonly hullPart: readonly number[];
  readonly bodyPart: readonly number[];
  /** The part an engine is mounted on (nose, nacelle or root). */
  readonly enginePart: readonly number[];
  /** The leg's own part. */
  readonly legPart: readonly number[];
  /** Ids of the broken parts (empty on a whole airframe). */
  readonly broken: ReadonlySet<string>;
}

const ROOT = 'Fuselage';
/** Thickness of a synthesized propeller disc, m. */
const PROP_DISC_M = 0.1;
/** A part the mass budget leaves empty takes this share of the root's mass (assumed). */
const MIN_MASS_SHARE = 0.005;
/** A budget line this close to the plane of symmetry is shared by the mirrored parts, m. */
const SYMMETRIC_M = 0.1;
/** Candidates within this of the nearest share a budget line, m. */
const SHARE_TOLERANCE_M = 0.05;

/** A fin further than this from a part does not stand on it, m. */
const FIN_CLEAR_M = 0.3;

/** Distance from `a` to `b`, m; ≤ 0 where they touch (from the point of `a` nearest b's centre). */
function gapM(a: Primitive, b: Primitive): number {
  return signedDistance(b, closestPoint(a, b.center));
}

function kindOf(name: string): PartKind | undefined {
  if (name === ROOT) {
    return 'root';
  }
  if (name.startsWith('Wing')) {
    return 'wing';
  }
  if (name.startsWith('StabH')) {
    return 'stab_h';
  }
  if (name.startsWith('StabV')) {
    return 'stab_v';
  }
  if (name === 'Nose' || name.startsWith('Nacelle')) {
    return 'nose';
  }
  if (name.startsWith('Prop')) {
    return 'prop';
  }
  if (name.startsWith('Gear')) {
    return 'gear';
  }
  return undefined;
}

/** Budget line → the part kinds that carry it, in priority order (spec §1). */
function lineKinds(part: string): readonly PartKind[] {
  if (/propeller/.test(part)) {
    return ['prop'];
  }
  if (/engine|nacelle|cowl|radiator|exhaust/.test(part)) {
    return ['nose'];
  }
  if (/undercarriage|gear|wheel|skid/.test(part)) {
    return ['gear', 'leg'];
  }
  if (/^(upper_|lower_)?wing/.test(part)) {
    return ['wing'];
  }
  if (/^tail_unit|^tail$/.test(part)) {
    return ['stab_h', 'stab_v'];
  }
  if (/stab|tailplane|elevator/.test(part)) {
    return ['stab_h'];
  }
  if (/fin|rudder/.test(part)) {
    return ['stab_v'];
  }
  return ['root'];
}

/** Quaternion turning +Z onto `axis`. */
function quatFromZ(axis: Vec3): Quat {
  const a = vec3Normalize(axis);
  const c = a.z;
  if (c > 1 - 1e-9) {
    return QUAT_IDENTITY;
  }
  if (c < -1 + 1e-9) {
    return { x: 1, y: 0, z: 0, w: 0 };
  }
  const v = vec3Cross({ x: 0, y: 0, z: 1 }, a);
  const w = 1 + c;
  const n = Math.hypot(v.x, v.y, v.z, w);
  return { x: v.x / n, y: v.y / n, z: v.z / n, w: w / n };
}

/** Uniform box of the primitive's size and mass `m`, model axes, about its own centre. */
function boxInertia(p: Primitive, m: number): Mat3 {
  const sx = p.size.x;
  const sy = p.size.y;
  const sz = p.shape === 'box' ? p.size.z : p.size.x;
  const local: Mat3 = [
    (m * (sy * sy + sz * sz)) / 12,
    0,
    0,
    0,
    (m * (sx * sx + sz * sz)) / 12,
    0,
    0,
    0,
    (m * (sx * sx + sy * sy)) / 12,
  ];
  const r = mat3FromQuat(p.rotation);
  return mat3Mul(mat3Mul(r, local), mat3Transpose(r));
}

/** Parallel-axis term `m (|d|² E − d dᵀ)`. */
export function parallelAxis(m: number, d: Vec3): Mat3 {
  const dd = vec3Dot(d, d);
  return [
    m * (dd - d.x * d.x),
    -m * d.x * d.y,
    -m * d.x * d.z,
    -m * d.y * d.x,
    m * (dd - d.y * d.y),
    -m * d.y * d.z,
    -m * d.z * d.x,
    -m * d.z * d.y,
    m * (dd - d.z * d.z),
  ];
}

export function mat3Add(a: Mat3, b: Mat3, k = 1): Mat3 {
  return a.map((v, i) => v + k * (b[i] as number)) as unknown as Mat3;
}

/**
 * Attachment point (spec §2). A side wing or tailplane panel: the centre of its inner face (the
 * root rib). Anything else: the point of the part nearest the parent's core (`corePoint`) beside
 * its centre of mass.
 */
function attachPoint(p: Primitive, kind: PartKind, cg: Vec3, parent: Primitive): Vec3 {
  if (p.shape === 'box' && (kind === 'wing' || kind === 'stab_h') && Math.abs(p.center.x) > 0.3) {
    const local = { x: (-Math.sign(p.center.x) * p.size.x) / 2, y: 0, z: 0 };
    const face = vec3Add(p.center, quatRotateVec3(p.rotation, local));
    if (Math.abs(face.x) < Math.abs(p.center.x)) {
      return face;
    }
  }
  return closestPoint(p, corePoint(parent, cg));
}

interface Draft {
  id: string;
  kind: PartKind;
  primitive: Primitive;
  parent?: string;
  attach?: Vec3;
  engineIndex?: number;
  legIndex?: number;
  /** Weight for sharing a budget line among candidates (wing and stab: strip area). */
  shareWeight: number;
  massKg: number;
  moment: Vec3;
}

function nearestOf(
  drafts: readonly Draft[],
  point: Vec3,
  pred: (d: Draft) => boolean,
): Draft | undefined {
  let best: Draft | undefined;
  let bestD = Number.POSITIVE_INFINITY;
  for (const d of drafts) {
    if (!pred(d)) {
      continue;
    }
    const dist = signedDistance(d.primitive, point);
    if (dist < bestD) {
      bestD = dist;
      best = d;
    }
  }
  return best;
}

/** Index of the part owning `point`: contained by a non-root part (priority order), else the root, else the nearest. */
function ownerOf(drafts: readonly Draft[], point: Vec3, eligible: (d: Draft) => boolean): number {
  const order: readonly PartKind[] = ['prop', 'wing', 'stab_h', 'stab_v', 'nose', 'gear', 'root'];
  for (const kind of order) {
    const i = drafts.findIndex(
      (d) => d.kind === kind && eligible(d) && contains(d.primitive, point),
    );
    if (i >= 0) {
      return i;
    }
  }
  let best = 0;
  let bestD = Number.POSITIVE_INFINITY;
  drafts.forEach((d, i) => {
    if (!eligible(d)) {
      return;
    }
    const dist = signedDistance(d.primitive, point);
    if (dist < bestD) {
      bestD = dist;
      best = i;
    }
  });
  return best;
}

/** The strip's part by its surface name (`Stab_H_L` → `StabH`, `Stab_V_R` → `StabV_R`), else -1. */
function partBySurface(drafts: readonly Draft[], surface: string): number {
  const name = surface.replace(/^Stab_([HV])/, 'Stab$1');
  const exact = drafts.findIndex((d) => d.id === name);
  if (exact >= 0) {
    return exact;
  }
  const trimmed = name.replace(/_[^_]+$/, '');
  return drafts.findIndex((d) => d.id === trimmed);
}

/**
 * The part model of an airframe, or undefined when its colliders file has no part primitives
 * (no fuselage primitive) or its flight data has no `structure`.
 */
export function buildParts(
  airframe: Omit<Airframe, 'parts'>,
  primitives: readonly Primitive[],
  budget: readonly FsimMassLine[],
): PartModel | undefined {
  if (!primitives.some((p) => p.name === ROOT) || airframe.data.structure === undefined) {
    return undefined;
  }
  const drafts: Draft[] = [];
  const add = (d: Omit<Draft, 'massKg' | 'moment' | 'shareWeight'>): Draft => {
    const draft: Draft = { ...d, shareWeight: 1, massKg: 0, moment: { x: 0, y: 0, z: 0 } };
    drafts.push(draft);
    return draft;
  };
  // Root first: owners default to index 0.
  for (const p of [...primitives].sort((a, b) =>
    a.name === ROOT ? -1 : b.name === ROOT ? 1 : 0,
  )) {
    const kind = kindOf(p.name);
    if (kind !== undefined) {
      add({ id: p.name, kind, primitive: p });
    }
  }
  const root = drafts[0] as Draft;
  const sideOf = (v: Vec3): number => (Math.abs(v.x) < 0.3 ? 0 : Math.sign(v.x));

  // Parents of the primitive parts.
  for (const d of drafts) {
    const side = sideOf(d.primitive.center);
    if (d.kind === 'nose' && side !== 0) {
      const wing = nearestOf(
        drafts,
        d.primitive.center,
        (w) => w.kind === 'wing' && sideOf(w.primitive.center) === side,
      );
      d.parent =
        wing !== undefined && signedDistance(wing.primitive, d.primitive.center) < 0.5
          ? wing.id
          : ROOT;
    } else if (d.kind === 'gear' && side !== 0) {
      const mount =
        nearestOf(
          drafts,
          d.primitive.center,
          (n) =>
            n.kind === 'nose' &&
            sideOf(n.primitive.center) === side &&
            signedDistance(n.primitive, d.primitive.center) < 0.5 + d.primitive.size.y / 2,
        ) ??
        nearestOf(
          drafts,
          d.primitive.center,
          (w) => w.kind === 'wing' && sideOf(w.primitive.center) === side,
        );
      d.parent = mount?.id ?? ROOT;
    } else if (d.kind === 'stab_v' && gapM(root.primitive, d.primitive) > FIN_CLEAR_M) {
      // a fin that stands clear of the fuselage is carried by the tailplane it touches
      d.parent =
        nearestOf(
          drafts,
          d.primitive.center,
          (h) => h.kind === 'stab_h' && gapM(h.primitive, d.primitive) < FIN_CLEAR_M,
        )?.id ?? ROOT;
    } else if (d.kind !== 'root') {
      d.parent = ROOT;
    }
  }

  // Propellers: from the file, else a disc at the thrust point.
  const nosesFor = airframe.engines.map((e) =>
    nearestOf(
      drafts,
      e.thrustPoint,
      (n) => n.kind === 'nose' && signedDistance(n.primitive, e.thrustPoint) < 1,
    ),
  );
  airframe.engines.forEach((e, i) => {
    if (e.diameterM === 0) {
      return; // a jet
    }
    const id = `Prop_${i + 1}`;
    const nose = nosesFor[i];
    const existing = drafts.find((d) => d.id === id);
    const disc: Primitive = {
      name: id,
      shape: 'box',
      center: e.thrustPoint,
      rotation: quatFromZ(e.spinAxis),
      size: { x: e.diameterM, y: e.diameterM, z: PROP_DISC_M },
    };
    const prop = existing ?? add({ id, kind: 'prop', primitive: disc });
    prop.parent = nose?.id ?? ROOT;
    prop.attach = e.thrustPoint;
    prop.engineIndex = i;
    if (nose !== undefined) {
      nose.engineIndex = i;
    }
  });

  // Legs: a small box from the contact up by the wheel radius and travel.
  airframe.legs.forEach((leg, i) => {
    const h = Math.max(0.3, 2 * (leg.fsim.radiusM + leg.travelM));
    const center = { x: leg.contact.x, y: leg.contact.y + h / 2, z: leg.contact.z };
    const gear = drafts.find(
      (g) => g.kind === 'gear' && signedDistance(g.primitive, leg.contact) < 0.2,
    );
    add({
      id: `Leg_${i}`,
      kind: 'leg',
      primitive: {
        name: `Leg_${i}`,
        shape: 'box',
        center,
        rotation: QUAT_IDENTITY,
        size: { x: 0.3, y: h, z: 0.3 },
      },
      parent: gear?.id ?? ROOT,
      attach: { x: leg.contact.x, y: leg.contact.y + h, z: leg.contact.z },
      legIndex: i,
    });
  });

  // Ownership.
  const notLeg = (d: Draft): boolean => d.kind !== 'leg';
  const stripPart = airframe.strips.map((s) => {
    const named = partBySurface(drafts, s.surface);
    return named >= 0 ? named : ownerOf(drafts, s.point, notLeg);
  });
  const hullPart = airframe.hull.map((p) => ownerOf(drafts, p, notLeg));
  const bodyPart = airframe.bodies.map((b) =>
    ownerOf(drafts, b.point, (d) => notLeg(d) && d.kind !== 'prop'),
  );
  const enginePart = airframe.engines.map((_, i) => {
    const nose = nosesFor[i];
    return nose === undefined ? 0 : drafts.indexOf(nose);
  });
  const legPart = airframe.legs.map((_, i) => drafts.findIndex((d) => d.id === `Leg_${i}`));

  // Share weights: strip area for surfaces.
  const area = new Map<Draft, number>();
  stripPart.forEach((pi, si) => {
    const d = drafts[pi] as Draft;
    area.set(d, (area.get(d) ?? 0) + (airframe.strips[si]?.areaM2 ?? 0));
  });
  for (const [d, a] of area) {
    if (a > 0) {
      d.shareWeight = a;
    }
  }

  // Mass budget, scaled to the airframe's mass.
  const total = budget.reduce((s, l) => s + l.kg, 0);
  const scale = total > 0 ? airframe.massKg / total : 0;
  const credit = (d: Draft, kg: number, cg: Vec3): void => {
    d.massKg += kg;
    d.moment = vec3Add(d.moment, vec3Scale(cg, kg));
  };
  for (const line of budget) {
    const kg = line.kg * scale;
    const kinds = lineKinds(line.part);
    const candidates = drafts.filter((d) => kinds.includes(d.kind));
    if (candidates.length === 0 || kinds[0] === 'root') {
      credit(root, kg, line.cg);
      continue;
    }
    const symmetric = Math.abs(line.cg.x) < SYMMETRIC_M;
    const distance = (d: Draft): number =>
      signedDistance(d.primitive, symmetric ? { ...line.cg, x: d.primitive.center.x } : line.cg);
    const nearest = Math.min(...candidates.map(distance));
    let sharers = candidates.filter((d) => distance(d) <= Math.max(nearest, 0) + SHARE_TOLERANCE_M);
    // A gear part shares its line with the legs it carries.
    if (sharers.length === 1 && sharers[0]?.kind === 'gear') {
      const gearId = sharers[0].id;
      sharers = [sharers[0], ...drafts.filter((d) => d.kind === 'leg' && d.parent === gearId)];
    }
    const weight = sharers.reduce((s, d) => s + d.shareWeight, 0);
    for (const d of sharers) {
      const cg =
        symmetric && sharers.length > 1 ? { ...line.cg, x: d.primitive.center.x } : line.cg;
      credit(d, (kg * d.shareWeight) / weight, cg);
    }
  }
  if (total === 0) {
    credit(root, airframe.massKg, { x: 0, y: 0, z: 0 });
  }
  for (const d of drafts) {
    if (d.massKg <= 0) {
      const kg = root.massKg * MIN_MASS_SHARE;
      const rootCg = vec3Scale(root.moment, 1 / root.massKg);
      credit(root, -kg, rootCg);
      credit(d, kg, d.primitive.center);
    }
  }

  // Parts.
  const parts: Part[] = drafts.map((d) => {
    const cg = vec3Scale(d.moment, 1 / d.massKg);
    const attach =
      d.attach ??
      (d.kind === 'root'
        ? cg
        : attachPoint(
            d.primitive,
            d.kind,
            cg,
            (drafts.find((p) => p.id === d.parent) ?? root).primitive,
          ));
    return {
      id: d.id,
      kind: d.kind,
      parent: d.parent,
      primitive: d.primitive,
      massKg: d.massKg,
      cg,
      inertiaBody: boxInertia(d.primitive, d.massKg),
      attach,
      ...(d.engineIndex === undefined ? {} : { engineIndex: d.engineIndex }),
      ...(d.legIndex === undefined ? {} : { legIndex: d.legIndex }),
    };
  });
  // The root's inertia is what the others leave of the whole aircraft's (about its own cg).
  const rootPart = parts[0] as Part;
  let rest = airframe.inertiaBody;
  for (const p of parts.slice(1)) {
    rest = mat3Add(rest, mat3Add(p.inertiaBody, parallelAxis(p.massKg, p.cg)), -1);
  }
  rest = mat3Add(rest, parallelAxis(rootPart.massKg, rootPart.cg), -1);
  // Box inertias of light, long parts can exceed what the published tensor leaves; then the root
  // keeps its own box inertia (assumed).
  const positive = rest[0] > 0 && rest[4] > 0 && rest[8] > 0;
  parts[0] = { ...rootPart, inertiaBody: positive ? rest : rootPart.inertiaBody };

  return { parts, stripPart, hullPart, bodyPart, enginePart, legPart, broken: new Set() };
}

/**
 * Contact points for an airframe whose `COL_Hull` is unusable (spec §6.9): the corners of every
 * part's primitive but the gear's and legs' (the wheels carry the aircraft while the gear stands).
 */
export function cornerHull(model: PartModel): Vec3[] {
  return model.parts
    .filter((p) => p.kind !== 'gear' && p.kind !== 'leg')
    .flatMap((p) => corners(p.primitive));
}
