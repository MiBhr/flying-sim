// ECS wiring of the flight model (spec §5.2, §5.4, §6.9): the flight system turns input and the
// aircraft's state into the `Forces` the USF physics integrates; the status system, after the
// physics, derives flying / on_ground / crashed from the contacts of the step.

import { quatFromAxisAngle, VEC3_ZERO, type Vec3 } from '@usf/core';
import { Forces, RigidBody } from '@usf/physics';
import type { System } from '@usf/runtime';
import { type Entity, LocalTransform, type World } from '@usf/world';
import type { Airframe } from './airframe.js';
import { isa } from './atmosphere.js';
import { applyFilters, type CommandFilter, readCommands } from './commands.js';
import type { GroundFn } from './ground.js';
import { angularAccelerationWorld } from './inertia.js';
import {
  advance,
  type Contact,
  computeLoads,
  initialState,
  type Kinematics,
  type Loads,
} from './model.js';
import { AircraftState, type AircraftStateData } from './state.js';
import { nextStatus } from './status.js';
import type { GearState } from './subsystems/gear.js';
import { solveLevelFlight, stateFromTrim } from './trim.js';

export interface StartSpec {
  readonly kind: 'air' | 'ground';
  readonly kinematics: Kinematics;
  readonly state: AircraftStateData;
}

/** Height of the airborne start above the ground (spec §7.7). */
export const AIR_START_HEIGHT_M = 1000;

/** Level flight 1000 m above the ground, trimmed with the stick centred, engines running. */
export function airStart(airframe: Airframe, ground: GroundFn): StartSpec {
  const altitudeM = ground(0, 0).heightM + AIR_START_HEIGHT_M;
  const gearDown = !airframe.fsim.gear.retractable;
  const trim = solveLevelFlight(airframe, {
    altitudeM,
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

export interface FlightSystem extends System {
  /** Contacts of the last step (read by the status system). */
  lastContacts(): readonly Contact[];
}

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
  readonly filters?: readonly CommandFilter[];
}): FlightSystem {
  const { entity, airframe, ground } = o;
  let contacts: readonly Contact[] = [];
  let lastLoads: Loads | undefined;
  return {
    name: 'flying-sim-flight',
    lastContacts: () => contacts,
    fixedUpdate({ world, input, dt }) {
      const t = world.get(entity, LocalTransform);
      const body = world.get(entity, RigidBody);
      const forces = world.get(entity, Forces);
      const state = world.get(entity, AircraftState);
      if (t === undefined || body === undefined || forces === undefined || state === undefined) {
        return;
      }
      const commands = applyFilters(readCommands(input), o.filters ?? [], { status: state.status });
      if (commands.reset) {
        applyStart(world, entity, o.start);
        contacts = [];
        lastLoads = undefined;
        return;
      }
      if (state.status.mode === 'crashed') {
        // spec §6.9: the aircraft stops; nothing moves it until reset
        body.type = 'kinematic';
        body.linearVelocity = VEC3_ZERO;
        body.angularVelocity = VEC3_ZERO;
        contacts = [];
        return;
      }
      const k: Kinematics = {
        position: t.position,
        rotation: t.rotation,
        velocity: body.linearVelocity,
        angularVelocity: body.angularVelocity,
      };
      const air = isa(t.position.y);
      const step = { dtS: dt, gravity: o.gravity };
      const before = lastLoads ?? computeLoads(airframe, k, state, air, ground, step);
      const next = advance(airframe, state, commands, k, before, air, dt);
      const loads = computeLoads(airframe, k, next, air, ground, step);
      lastLoads = loads;
      contacts = loads.contacts;
      forces.force = loads.forceWorld;
      // spec §5.4: RigidBody.inertia = 1, so the "torque" handed to USF is the angular acceleration
      forces.torque = angularAccelerationWorld(
        airframe.inertiaBody,
        t.rotation,
        loads.torqueWorld,
        body.angularVelocity,
        loads.rotorMomentumWorld,
      );
      writeState(world, entity, { ...next, outputs: loads.outputs });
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
      const status = nextStatus(state.status, o.flight.lastContacts(), gear, o.airframe.data);
      if (status !== state.status) {
        writeState(world, o.entity, { ...state, status });
      }
    },
  };
}
