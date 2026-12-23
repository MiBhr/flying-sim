// ECS wiring of the flight model (spec §5.2, §5.4, §6.9): the flight system turns input and the
// aircraft's state into the `Forces` the USF physics integrates; the status system, after the
// physics, derives flying / on_ground / crashed from the contacts of the step.

import {
  type Quat,
  quatFromAxisAngle,
  quatMultiply,
  quatRotateVec3,
  VEC3_ZERO,
  type Vec3,
  vec3Add,
} from '@usf/core';
import { Forces, RigidBody } from '@usf/physics';
import type { System } from '@usf/runtime';
import { type Entity, LocalTransform, type World } from '@usf/world';
import type { Airframe } from './airframe.js';
import { isa } from './atmosphere.js';
import { applyFilters, type CommandFilter, readCommands } from './commands.js';
import { breaksThisStep } from './damage/break.js';
import { damagedAirframe } from './damage/damaged-airframe.js';
import { motionOf, partStrengths, rootLoads, strengthShare } from './damage/strength.js';
import type { GroundFn } from './ground.js';
import { angularAccelerationWorld } from './inertia.js';
import { bodyToWorld, vec3Cross, vec3Length, vec3Sub } from './math.js';
import {
  advance,
  type Contact,
  computeLoads,
  currentMassKg,
  initialState,
  type Kinematics,
  type Loads,
} from './model.js';
import { NO_OBSTACLES, type ObstacleField } from './obstacles/field.js';
import { AircraftState, type AircraftStateData, type DamageState, NO_COMMANDS } from './state.js';
import { type FuselageLoad, nextStatus } from './status.js';
import type { GearState } from './subsystems/gear.js';
import { solveLevelFlight, stateFromTrim } from './trim.js';

export interface StartSpec {
  readonly kind: 'air' | 'ground';
  readonly kinematics: Kinematics;
  readonly state: AircraftStateData;
}

/** Height of the airborne start above the ground (spec §7.7). */
export const AIR_START_HEIGHT_M = 1000;

/**
 * Level flight 1000 m (or `heightAboveGroundM`) above the ground, trimmed with the stick centred, engines running; trimmed in
 * the air of its height above sea level (world y + `datumAltitudeM`, the sea-level height of y = 0).
 */
export function airStart(
  airframe: Airframe,
  ground: GroundFn,
  datumAltitudeM = 0,
  heightAboveGroundM = AIR_START_HEIGHT_M,
): StartSpec {
  const altitudeM = ground(0, 0).heightM + heightAboveGroundM;
  const gearDown = !airframe.fsim.gear.retractable;
  const trim = solveLevelFlight(airframe, {
    altitudeM: altitudeM + datumAltitudeM,
    massKg: airframe.massKg,
    config: { flapsRad: 0, gearDown },
  });
  if (!trim.converged) {
    console.warn(
      `flight: no stick-free trim for ${airframe.id}; starting from the closest condition`,
    );
  }
  const { kinematics, state } = stateFromTrim(airframe, trim, altitudeM);
  return { kind: 'air', kinematics, state };
}

/**
 * On the wheels at the origin, heading north, legs at half travel (their static compression),
 * engines off, brakes on. A taildragger rests on its main wheels and tail; the attitude is found
 * so that all of them touch.
 */
export function groundStart(airframe: Airframe, ground: GroundFn): StartSpec {
  const pitch = airframe.groundPitchRad;
  const mains = airframe.legs.filter((l) => l.isMain);
  const restY =
    mains.reduce(
      (s, l) => s + l.contact.y * Math.cos(pitch) - l.contact.z * Math.sin(pitch) + 0.5 * l.travelM,
      0,
    ) / mains.length;
  const groundY = ground(0, 0).heightM;
  const kinematics: Kinematics = {
    position: { x: 0, y: groundY - restY, z: 0 },
    rotation: quatFromAxisAngle({ x: 1, y: 0, z: 0 }, pitch),
    velocity: VEC3_ZERO,
    angularVelocity: VEC3_ZERO,
  };
  return { kind: 'ground', kinematics, state: initialState(airframe, 'ground') };
}

/**
 * `start` turned about the world's vertical by `yawRad` (e.g. to a runway's heading): attitude,
 * velocity and rotation rate turned with it, position and state kept.
 */
export function turnedStart(start: StartSpec, yawRad: number): StartSpec {
  const yaw = quatFromAxisAngle({ x: 0, y: 1, z: 0 }, yawRad);
  const k = start.kinematics;
  return {
    ...start,
    kinematics: {
      ...k,
      rotation: quatMultiply(yaw, k.rotation),
      velocity: quatRotateVec3(yaw, k.velocity),
      angularVelocity: quatRotateVec3(yaw, k.angularVelocity),
    },
  };
}

/**
 * A start on the wheels set on the ground's slope under it: tilted with the ground about the point
 * it stands over, so that every wheel keeps its height above the surface.
 */
export function onSlope(start: StartSpec, ground: GroundFn): StartSpec {
  const k = start.kinematics;
  const { x, z } = k.position;
  const { heightM, normal } = ground(x, z);
  // the shortest turn from world up to the normal
  const w = 1 + normal.y;
  const l = Math.hypot(normal.z, normal.x, w);
  const tilt: Quat = { x: normal.z / l, y: 0, z: -normal.x / l, w: w / l };
  const foot = { x, y: heightM, z };
  return {
    ...start,
    kinematics: {
      ...k,
      position: vec3Add(foot, quatRotateVec3(tilt, vec3Sub(k.position, foot))),
      rotation: quatMultiply(tilt, k.rotation),
    },
  };
}

/** A part that broke off in the last step (damage model spec §6): where the debris starts. */
export interface BreakEvent {
  readonly id: string;
  /** The part's centre of mass and the aircraft's attitude, world frame. */
  readonly poseWorld: { readonly position: Vec3; readonly rotation: Quat };
  readonly velocity: Vec3;
  readonly angularVelocity: Vec3;
}

export interface FlightSystem extends System {
  /** Contacts of the last step (read by the status system). */
  lastContacts(): readonly Contact[];
  /** Parts that broke in the last step (read by the debris system). */
  lastBreaks(): readonly BreakEvent[];
  /** The fuselage's load in the last step, with what it can take; undefined without a part model. */
  lastFuselageLoad(): FuselageLoad | undefined;
}

/** Still below these speeds for SLEEP_S, a crashed wreck sleeps (assumed). */
const SLEEP_SPEED_MS = 0.05;
const SLEEP_RATE_RAD_S = 0.05;
const SLEEP_S = 3;
/** Parts listed in `damage.loadShare`. */
const LOAD_SHARE_COUNT = 5;
const G0 = 9.80665;
const ULTIMATE_FACTOR = 1.5;

type Mutable<T> = { -readonly [K in keyof T]: T[K] };

function writeState(world: World, entity: Entity, next: AircraftStateData): void {
  const stored = world.get(entity, AircraftState);
  if (stored !== undefined) {
    Object.assign(stored as Mutable<AircraftStateData>, next);
  }
}

/** Puts the entity at `start`: pose, velocities, a dynamic body and the start state. */
export function applyStart(world: World, entity: Entity, start: StartSpec): void {
  const t = world.get(entity, LocalTransform);
  const body = world.get(entity, RigidBody);
  if (t === undefined || body === undefined) {
    throw new Error('flight: the aircraft entity needs LocalTransform and RigidBody');
  }
  t.position = start.kinematics.position;
  t.rotation = start.kinematics.rotation;
  world.teleport(entity);
  body.type = 'dynamic';
  body.linearVelocity = start.kinematics.velocity;
  body.angularVelocity = start.kinematics.angularVelocity;
  if (world.has(entity, AircraftState)) {
    writeState(world, entity, start.state);
  } else {
    world.add(entity, AircraftState, start.state);
  }
}

export function createFlightSystem(o: {
  readonly entity: Entity;
  readonly airframe: Airframe;
  readonly ground: GroundFn;
  readonly start: StartSpec;
  /** The physics system's gravity: the hull contact is solved against it (spec §6.9). */
  readonly gravity: Vec3;
  /** Buildings and trees (damage model spec §9); none when left out. */
  readonly obstacles?: ObstacleField;
  readonly filters?: readonly CommandFilter[];
  /** Height above sea level of the world plane y = 0, m (the air's density); 0 when left out. */
  readonly datumAltitudeM?: number;
}): FlightSystem {
  const { entity, ground } = o;
  const base = o.airframe;
  const strengths = partStrengths(base);
  const n = base.data.structure?.limitLoadFactor;
  const fuselageUltimateN =
    base.parts === undefined || n === undefined
      ? undefined
      : ULTIMATE_FACTOR * n * base.massKg * G0;
  const obstacles = o.obstacles ?? NO_OBSTACLES;
  let contacts: readonly Contact[] = [];
  let breaks: BreakEvent[] = [];
  let fuselage: FuselageLoad | undefined;
  let lastLoads: { airframe: Airframe; loads: Loads } | undefined;
  return {
    name: 'flying-sim-flight',
    lastContacts: () => contacts,
    lastBreaks: () => breaks,
    lastFuselageLoad: () => fuselage,
    fixedUpdate({ world, input, dt }) {
      const t = world.get(entity, LocalTransform);
      const body = world.get(entity, RigidBody);
      const forces = world.get(entity, Forces);
      const state = world.get(entity, AircraftState);
      if (t === undefined || body === undefined || forces === undefined || state === undefined) {
        return;
      }
      const piloted = applyFilters(readCommands(input), o.filters ?? [], { status: state.status });
      breaks = [];
      if (piloted.reset) {
        applyStart(world, entity, o.start);
        body.mass = base.massKg;
        contacts = [];
        fuselage = undefined;
        lastLoads = undefined;
        return;
      }
      const crashed = state.status.mode === 'crashed';
      if (crashed && body.type === 'kinematic') {
        // the wreck sleeps until reset
        contacts = [];
        return;
      }
      // damage model spec §5: after a crash the physics goes on; the pilot's commands do not
      const commands = crashed ? { ...NO_COMMANDS, engineStop: true } : piloted;
      let broken: ReadonlySet<string> = new Set(state.damage.broken);
      let damaged = damagedAirframe(base, broken);
      let airframe = damaged.airframe;
      let k: Kinematics = {
        position: t.position,
        rotation: t.rotation,
        velocity: body.linearVelocity,
        angularVelocity: body.angularVelocity,
      };
      const air = isa(t.position.y + (o.datumAltitudeM ?? 0));
      const step = { dtS: dt, gravity: o.gravity };
      const before =
        lastLoads?.airframe === airframe
          ? lastLoads.loads
          : computeLoads(airframe, k, state, air, ground, step, obstacles);
      const next = advance(airframe, state, commands, k, before, air, dt);
      let loads = computeLoads(airframe, k, next, air, ground, step, obstacles);

      /** Takes the parts off the aircraft, as debris at their place and speed. */
      const breakOff = (ids: readonly string[]): void => {
        for (const id of ids) {
          const part = airframe.parts?.parts.find((p) => p.id === id);
          if (part === undefined) {
            continue;
          }
          const arm = bodyToWorld(k.rotation, part.cg);
          breaks.push({
            id,
            poseWorld: { position: vec3Add(k.position, arm), rotation: k.rotation },
            velocity: vec3Add(k.velocity, vec3Cross(k.angularVelocity, arm)),
            angularVelocity: k.angularVelocity,
          });
        }
        broken = new Set([...broken, ...ids]);
        const after = damagedAirframe(base, broken);
        // the centre of mass moves to what is left: the body follows it, with its velocity
        const shift = bodyToWorld(k.rotation, vec3Sub(after.cgShiftBody, damaged.cgShiftBody));
        t.position = vec3Add(t.position, shift);
        body.linearVelocity = vec3Add(body.linearVelocity, vec3Cross(k.angularVelocity, shift));
        damaged = after;
        airframe = after.airframe;
        k = { ...k, position: t.position, velocity: body.linearVelocity };
      };

      // damage model spec §3–§4: the load at each part's attachment against its strength
      let failsNext: readonly string[] = [];
      let loadShare: DamageState['loadShare'] = [];
      fuselage = undefined;
      const model = airframe.parts;
      if (model !== undefined && loads.partLoads !== undefined && fuselageUltimateN !== undefined) {
        const roots = rootLoads(
          model,
          loads.partLoads,
          motionOf(airframe, k, loads, currentMassKg(airframe, next)),
        );
        loadShare = model.parts
          .map((p, i) => {
            const r = roots[i];
            const st = strengths[i];
            const share =
              r === undefined || st === undefined || broken.has(p.id) || p.kind === 'root'
                ? 0
                : strengthShare(r, st);
            return { id: p.id, share };
          })
          .filter((e) => e.share > 0)
          .sort((a, b) => b.share - a.share)
          .slice(0, LOAD_SHARE_COUNT);
        const rootIndex = model.parts.findIndex((p) => p.kind === 'root');
        const rootLoadN = (l: Loads): number => {
          const rootLoad = l.partLoads?.[rootIndex];
          return rootLoad === undefined ? 0 : vec3Length(rootLoad.forceBodyN);
        };
        let fuselageN = rootLoadN(loads);
        const newly = breaksThisStep(model, strengths, roots, broken);
        if (newly.length > 0) {
          breakOff(newly);
          loads = computeLoads(airframe, k, next, air, ground, step, obstacles);
          // what the lost part no longer takes, the fuselage may: the crash check sees that too
          fuselageN = Math.max(fuselageN, rootLoadN(loads));
          // and the part that takes over a contact fails under it, once it has: solved again
          // without it, the aircraft would go on through the obstacle
          if (airframe.parts !== undefined && loads.partLoads !== undefined) {
            const motion = motionOf(airframe, k, loads, currentMassKg(airframe, next));
            const taken = rootLoads(airframe.parts, loads.partLoads, motion);
            failsNext = breaksThisStep(airframe.parts, strengths, taken, broken);
          }
        }
        fuselage = { loadN: fuselageN, ultimateN: fuselageUltimateN };
      }

      lastLoads = { airframe, loads };
      contacts = loads.contacts;
      forces.force = loads.forceWorld;
      // spec §5.4: RigidBody.inertia = 1, so the "torque" handed to USF is the angular acceleration
      forces.torque = angularAccelerationWorld(
        airframe.inertiaBody,
        k.rotation,
        loads.torqueWorld,
        k.angularVelocity,
        loads.rotorMomentumWorld,
        dt,
      );
      body.mass = currentMassKg(airframe, next);
      if (failsNext.length > 0) {
        breakOff(failsNext);
      }

      // a still wreck sleeps (spec damage §5)
      const still =
        crashed &&
        vec3Length(k.velocity) < SLEEP_SPEED_MS &&
        vec3Length(k.angularVelocity) < SLEEP_RATE_RAD_S;
      const stillS = still ? state.damage.stillS + dt : 0;
      if (stillS >= SLEEP_S) {
        body.type = 'kinematic';
        body.linearVelocity = VEC3_ZERO;
        body.angularVelocity = VEC3_ZERO;
        forces.force = VEC3_ZERO;
        forces.torque = VEC3_ZERO;
      }
      writeState(world, entity, {
        ...next,
        outputs: loads.outputs,
        damage: { broken: [...broken], cgShiftBody: damaged.cgShiftBody, loadShare, stillS },
      });
    },
  };
}

/** Runs after the physics system: flying / on_ground / crashed from the step's contacts. */
export function createStatusSystem(o: {
  readonly entity: Entity;
  readonly airframe: Airframe;
  readonly flight: FlightSystem;
}): System {
  return {
    name: 'flying-sim-flight-status',
    fixedUpdate({ world }) {
      const state = world.get(o.entity, AircraftState);
      if (state === undefined) {
        return;
      }
      const gear = (state.subsystems.gear as GearState | undefined)?.mode ?? 'down_locked';
      const status = nextStatus(
        state.status,
        o.flight.lastContacts(),
        gear,
        o.airframe.data,
        o.flight.lastFuselageLoad(),
      );
      if (status !== state.status) {
        writeState(world, o.entity, { ...state, status });
      }
    },
  };
}
