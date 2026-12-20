// Headless flight for tests: a real world, the flight system, USF physics and the status system,
// stepped at 1/60 s without a loop or a renderer.

import type { InputReader } from '@usf/core';
import { createBasicIntegrator, createPhysicsSystem, Forces, RigidBody } from '@usf/physics';
import type { System } from '@usf/runtime';
import { createWorld, LocalTransform } from '@usf/world';
import { GRAVITY } from '../scene.js';
import type { AircraftFlightData } from './aircraft-data.js';
import type { Airframe } from './airframe.js';
import { type FlyingId, loadAirframe } from './airframes.test-helpers.js';
import { flatGround, type GroundFn } from './ground.js';
import type { Kinematics } from './model.js';
import type { ObstacleField } from './obstacles/field.js';
import { AircraftState, type AircraftStateData } from './state.js';
import {
  airStart,
  applyStart,
  createFlightSystem,
  createStatusSystem,
  groundStart,
  type StartSpec,
} from './system.js';

export interface FakeInput {
  readonly axes?: Readonly<Record<string, number>>;
  readonly down?: readonly string[];
  readonly pressed?: readonly string[];
}

const DT = 1 / 60;

function reader(i: FakeInput): InputReader {
  return {
    isDown: (a) => i.down?.includes(a) ?? false,
    pressed: (a) => i.pressed?.includes(a) ?? false,
    released: () => false,
    axis: (a) => i.axes?.[a] ?? 0,
  };
}

export interface HeadlessFlight {
  readonly airframe: Airframe;
  step(seconds: number): void;
  kinematics(): Kinematics;
  /** The rigid body's mass, kg (the damaged airframe's after a break). */
  massKg(): number;
  state(): AircraftStateData;
  mutateState(change: (s: AircraftStateData) => AircraftStateData): void;
}

export async function createHeadlessFlight(
  id: FlyingId,
  /** A named start, or a start built from the airframe (e.g. just above the ground, sinking). */
  start: 'air' | 'ground' | ((airframe: Airframe) => StartSpec),
  script: (t: number) => FakeInput = () => ({}),
  change?: (data: AircraftFlightData) => AircraftFlightData,
  options: {
    readonly obstacles?: ObstacleField;
    readonly datumAltitudeM?: number;
    /** Default: flat at 0. */
    readonly ground?: GroundFn;
  } = {},
): Promise<HeadlessFlight> {
  const airframe = await loadAirframe(id, change);
  const ground = options.ground ?? flatGround(0);
  const spec =
    typeof start === 'function'
      ? start(airframe)
      : start === 'air'
        ? airStart(airframe, ground, options.datumAltitudeM)
        : groundStart(airframe, ground);
  const world = createWorld();
  const entity = world.createEntity();
  world.add(entity, LocalTransform);
  world.add(entity, RigidBody, { mass: airframe.massKg, inertia: 1 });
  world.add(entity, Forces);
  applyStart(world, entity, spec);
  const flight = createFlightSystem({
    entity,
    airframe,
    ground,
    start: spec,
    gravity: GRAVITY,
    ...(options.obstacles === undefined ? {} : { obstacles: options.obstacles }),
    ...(options.datumAltitudeM === undefined ? {} : { datumAltitudeM: options.datumAltitudeM }),
  });
  const systems: System[] = [
    flight,
    createPhysicsSystem(createBasicIntegrator(), { gravity: GRAVITY }),
    createStatusSystem({ entity, airframe, flight }),
  ];
  for (const s of systems) {
    s.init?.(world);
  }
  let tick = 0;
  const get = <T extends object>(v: T | undefined): T => {
    if (v === undefined) {
      throw new Error('harness: missing component');
    }
    return v;
  };
  return {
    airframe,
    step(seconds) {
      const n = Math.round(seconds / DT);
      for (let i = 0; i < n; i++) {
        const input = reader(script(tick * DT));
        world.beginStep();
        for (const s of systems) {
          s.fixedUpdate?.({ dt: DT, tick, world, input });
        }
        world.endStep();
        tick++;
      }
    },
    kinematics() {
      const t = get(world.get(entity, LocalTransform));
      const b = get(world.get(entity, RigidBody));
      return {
        position: t.position,
        rotation: t.rotation,
        velocity: b.linearVelocity,
        angularVelocity: b.angularVelocity,
      };
    },
    massKg: () => get(world.get(entity, RigidBody)).mass,
    state: () => get(world.get(entity, AircraftState)),
    mutateState(change) {
      const s = get(world.get(entity, AircraftState));
      Object.assign(s, change(s));
    },
  };
}
