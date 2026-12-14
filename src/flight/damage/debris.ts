// Debris bodies (damage model spec §6): a part that broke off becomes a rigid body of its own,
// with the part's mass and inertia, plate drag and the hull contact solver against the ground.
// It sleeps once still; at most MAX_DEBRIS pieces are kept, and a reset clears them all.

import { type Quat, quatRotateVec3, VEC3_ZERO, type Vec3, vec3Add } from '@usf/core';
import { Forces, RigidBody } from '@usf/physics';
import { Renderable } from '@usf/render';
import type { System } from '@usf/runtime';
import { type ComponentType, defineComponent, type Entity, LocalTransform } from '@usf/world';
import type { Airframe } from '../airframe.js';
import { isa } from '../atmosphere.js';
import { type ContactPoint, groundContactPoints, solveContacts } from '../elements/hull-contact.js';
import type { GroundFn } from '../ground.js';
import { angularAccelerationWorld } from '../inertia.js';
import type { Mat3 } from '../math.js';
import { vec3Cross, vec3Length, vec3Scale, vec3Sub, worldToBody } from '../math.js';
import type { Kinematics } from '../model.js';
import { collide } from '../obstacles/collide.js';
import { NO_OBSTACLES, type ObstacleField } from '../obstacles/field.js';
import { AircraftState } from '../state.js';
import type { BreakEvent } from '../system.js';
import type { Part } from './parts.js';
import { corners, type Primitive } from './primitive.js';

/** A broken-off part (plain data). */
export interface DebrisData {
  partId: string;
  /** The aircraft id it came from: the renderer draws the part's nodes of that model. */
  aircraft: string;
  /** Seconds it has been still. */
  restS: number;
}

export const Debris: ComponentType<DebrisData> = defineComponent<DebrisData>('Debris', {
  partId: '',
  aircraft: '',
  restS: 0,
});

/** `Renderable.kind` of a piece of debris. */
export const DEBRIS_KIND = 'debris';
/** At most this many pieces; the oldest still one goes first, else the oldest. */
export const MAX_DEBRIS = 12;
/** Flat plate drag coefficient (assumed). */
const PLATE_CD = 1.2;
const SLEEP_SPEED_MS = 0.05;
const SLEEP_RATE_RAD_S = 0.05;
const SLEEP_S = 3;

/** A part as a body of its own: frame at the part's centre of mass, axes the aircraft's. */
export interface DebrisSpec {
  readonly massKg: number;
  readonly inertiaBody: Mat3;
  /** Contact points: the part's hull points and its primitive's corners. */
  readonly points: readonly Vec3[];
  /** The part's primitive, about the part's centre of mass. */
  readonly primitive: Primitive;
}

const specCache = new WeakMap<Airframe, Map<string, DebrisSpec>>();

/** The debris body of part `partId` of the whole (undamaged) airframe `base`. */
export function debrisSpec(base: Airframe, partId: string): DebrisSpec {
  let byId = specCache.get(base);
  if (byId === undefined) {
    byId = new Map();
    specCache.set(base, byId);
  }
  const cached = byId.get(partId);
  if (cached !== undefined) {
    return cached;
  }
  const model = base.parts;
  const index = model?.parts.findIndex((p) => p.id === partId) ?? -1;
  const part: Part | undefined = model?.parts[index];
  if (model === undefined || part === undefined) {
    throw new Error(`debris: ${base.id} has no part ${partId}`);
  }
  // what is drawn of it touches the ground; without a visual model, the airframe's hull points on
  // it (where it reaches the outside, a wing panel's tip) and its primitive's corners
  const drawn = part.drawn ?? [
    ...base.hull.filter((_, i) => model.hullPart[i] === index),
    ...corners(part.primitive),
  ];
  const points = drawn.map((p) => vec3Sub(p, part.cg));
  const spec: DebrisSpec = {
    massKg: part.massKg,
    inertiaBody: part.inertiaBody,
    points,
    primitive: { ...part.primitive, center: vec3Sub(part.primitive.center, part.cg) },
  };
  byId.set(partId, spec);
  return spec;
}

/** The area `primitive` shows to a flow along the unit vector `dir` (its own body frame), m². */
export function projectedArea(primitive: Primitive, dir: Vec3): number {
  const s = primitive.size;
  if (primitive.shape === 'sphere') {
    return Math.PI * (s.x / 2) ** 2;
  }
  // a capsule is drawn as its box
  const d = quatRotateVec3(conjugate(primitive.rotation), dir);
  return Math.abs(d.x) * s.y * s.z + Math.abs(d.y) * s.x * s.z + Math.abs(d.z) * s.x * s.y;
}

function conjugate(q: Quat): Quat {
  return { x: -q.x, y: -q.y, z: -q.z, w: q.w };
}

/** Drag and ground contact on one piece for the step: force, and angular acceleration (§5.4). */
export function debrisLoads(
  spec: DebrisSpec,
  k: Kinematics,
  ground: GroundFn,
  gravity: Vec3,
  dtS: number,
  obstacles: ObstacleField = NO_OBSTACLES,
): { forceWorld: Vec3; angularAccelerationWorld: Vec3 } {
  const speed = vec3Length(k.velocity);
  let force = VEC3_ZERO;
  if (speed > 1e-6) {
    const dirBody = worldToBody(k.rotation, vec3Scale(k.velocity, 1 / speed));
    const q = 0.5 * isa(k.position.y).densityKgM3 * speed * speed;
    force = vec3Scale(k.velocity, (-q * PLATE_CD * projectedArea(spec.primitive, dirBody)) / speed);
  }
  const free = angularAccelerationWorld(
    spec.inertiaBody,
    k.rotation,
    VEC3_ZERO,
    k.angularVelocity,
    VEC3_ZERO,
    dtS,
  );
  const step = {
    dtS,
    massKg: spec.massKg,
    inertiaBody: spec.inertiaBody,
    velocity: vec3Add(
      k.velocity,
      vec3Scale(vec3Add(vec3Scale(force, 1 / spec.massKg), gravity), dtS),
    ),
    angularVelocity: vec3Add(k.angularVelocity, vec3Scale(free, dtS)),
  };
  // the ground, and the buildings and trunks within the piece's reach (damage model §9)
  const reach = vec3Length(spec.primitive.center) + vec3Length(spec.primitive.size);
  const near = obstacles.near(
    vec3Sub(k.position, { x: reach, y: reach, z: reach }),
    vec3Add(k.position, { x: reach, y: reach, z: reach }),
  );
  const points: ContactPoint[] = [
    ...groundContactPoints(spec.points, k, ground, new Set(), step),
    ...near.flatMap((o, index) =>
      collide(
        spec.primitive,
        k,
        o,
        (p) => vec3Add(k.velocity, vec3Cross(k.angularVelocity, vec3Sub(p, k.position))),
        3 * dtS,
      ).map(
        (c): ContactPoint => ({
          arm: vec3Sub(c.point, k.position),
          normal: c.normal,
          depth: c.depth,
          tag: -1,
          kind: 'obstacle',
          index,
        }),
      ),
    ),
  ];
  const contact = solveContacts(points, k, step);
  return {
    forceWorld: vec3Add(force, contact.forceWorld),
    angularAccelerationWorld: angularAccelerationWorld(
      spec.inertiaBody,
      k.rotation,
      contact.torqueWorld,
      k.angularVelocity,
      VEC3_ZERO,
      dtS,
    ),
  };
}

/**
 * Spawns a body for every part the flight system broke off this step, moves them with drag and
 * ground contact, puts the still ones to sleep and clears them all when the aircraft is whole
 * again (reset). Runs after the flight system and before the physics system.
 */
export function createDebrisSystem(o: {
  /** The aircraft entity (its `AircraftState` says when a reset made it whole again). */
  readonly entity: Entity;
  /** The whole airframe. */
  readonly airframe: () => Airframe;
  readonly flight: { lastBreaks(): readonly BreakEvent[] };
  readonly ground: GroundFn;
  readonly gravity: Vec3;
  /** Buildings and trees (damage model §9); none when left out. */
  readonly obstacles?: ObstacleField;
}): System {
  let wasBroken = 0;
  return {
    name: 'flying-sim-debris',
    fixedUpdate({ world, dt }) {
      // a reset makes the aircraft whole again: its broken parts go from some to none
      const broken = world.get(o.entity, AircraftState)?.damage.broken.length ?? 0;
      if (wasBroken > 0 && broken === 0) {
        for (const [e] of world.query(Debris)) {
          world.destroyEntity(e);
        }
      }
      wasBroken = broken;

      const base = o.airframe();
      const breaks = o.flight.lastBreaks();
      // the pieces kept, oldest first (entity ids are never reused); kept here, since a destroyed
      // entity stays in the queries until the end of the step
      const pieces =
        breaks.length === 0
          ? []
          : world
              .query(Debris, RigidBody)
              .map(([e, , body]) => ({ e, asleep: body.type === 'kinematic' }))
              .sort((a, b) => a.e - b.e);
      for (const b of breaks) {
        if (pieces.length >= MAX_DEBRIS) {
          // the oldest sleeping piece goes, else the oldest
          const at = Math.max(
            0,
            pieces.findIndex((p) => p.asleep),
          );
          const [victim] = pieces.splice(at, 1);
          if (victim !== undefined) {
            world.destroyEntity(victim.e);
          }
        }
        const spec = debrisSpec(base, b.id);
        const e = world.createEntity();
        world.add(e, LocalTransform, {
          position: b.poseWorld.position,
          rotation: b.poseWorld.rotation,
        });
        world.add(e, RigidBody, {
          mass: spec.massKg,
          inertia: 1,
          linearVelocity: b.velocity,
          angularVelocity: b.angularVelocity,
        });
        world.add(e, Forces);
        world.add(e, Debris, { partId: b.id, aircraft: base.id, restS: 0 });
        world.add(e, Renderable, { kind: DEBRIS_KIND });
        pieces.push({ e, asleep: false });
      }

      for (const [, debris, t, body, forces] of world.query(
        Debris,
        LocalTransform,
        RigidBody,
        Forces,
      )) {
        if (body.type !== 'dynamic') {
          continue;
        }
        const spec = debrisSpec(base, debris.partId);
        const k: Kinematics = {
          position: t.position,
          rotation: t.rotation,
          velocity: body.linearVelocity,
          angularVelocity: body.angularVelocity,
        };
        const loads = debrisLoads(spec, k, o.ground, o.gravity, dt, o.obstacles);
        forces.force = loads.forceWorld;
        forces.torque = loads.angularAccelerationWorld;
        const still =
          vec3Length(k.velocity) < SLEEP_SPEED_MS &&
          vec3Length(k.angularVelocity) < SLEEP_RATE_RAD_S;
        debris.restS = still ? debris.restS + dt : 0;
        if (debris.restS >= SLEEP_S) {
          body.type = 'kinematic';
          body.linearVelocity = VEC3_ZERO;
          body.angularVelocity = VEC3_ZERO;
          forces.force = VEC3_ZERO;
          forces.torque = VEC3_ZERO;
        }
      }
    },
  };
}
