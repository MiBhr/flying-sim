import { Collider, Forces, RigidBody } from '@usf/physics';
import { Renderable } from '@usf/render';
import { createWorld, LocalTransform } from '@usf/world';
import { describe, expect, it } from 'vitest';
import { loadAirframe } from './flight/airframes.test-helpers.js';
import { flatGround } from './flight/ground.js';
import { AircraftState } from './flight/state.js';
import { airStart, applyStart } from './flight/system.js';
import { createScene, GROUND_LEVEL } from './scene.js';

const airframe = await loadAirframe('fokker_d7');
const start = airStart(airframe, flatGround(GROUND_LEVEL));

describe('scene', () => {
  it('the runway is drawn on the ground at the origin and has no collider (the ground carries the aircraft)', () => {
    const world = createWorld();
    const scene = createScene(world, { airframe, start });
    expect(world.get(scene.runway, Renderable)?.kind).toBe('runway');
    expect(world.get(scene.runway, LocalTransform)?.position).toEqual({
      x: 0,
      y: GROUND_LEVEL,
      z: 0,
    });
    expect(world.has(scene.runway, Collider)).toBe(false);
    expect(world.has(scene.runway, RigidBody)).toBe(false);
  });

  it('the craft is the aircraft: AircraftState, inertia 1, its reference mass, Forces', () => {
    const world = createWorld();
    const scene = createScene(world, { airframe, start });
    const body = world.get(scene.craft, RigidBody);
    expect(body?.inertia).toBe(1);
    expect(body?.mass).toBe(airframe.fsim.mass.referenceKg);
    expect(body?.linearDamping).toBe(0);
    expect(body?.angularDamping).toBe(0);
    expect(world.has(scene.craft, Forces)).toBe(true);
    expect(world.get(scene.craft, AircraftState)?.status.mode).toBe('flying');
    expect(world.get(scene.craft, LocalTransform)?.position.y).toBeCloseTo(GROUND_LEVEL + 1000, 6);
  });

  it('reset after a crash restores the start; two resets equal one', () => {
    const world = createWorld();
    const scene = createScene(world, { airframe, start });
    const body = world.get(scene.craft, RigidBody);
    const state = world.get(scene.craft, AircraftState);
    const t = world.get(scene.craft, LocalTransform);
    if (body === undefined || state === undefined || t === undefined) {
      throw new Error('craft');
    }
    // a crashed, stopped aircraft with levers moved
    t.position = { x: 50, y: 0, z: 300 };
    body.type = 'kinematic';
    body.linearVelocity = { x: 0, y: 0, z: 0 };
    Object.assign(state, {
      status: { mode: 'crashed', reason: 'airframe_impact' },
      cockpit: { ...state.cockpit, throttle: [0], magnetos: [false] },
      aero: { downwashRad: 0.3 },
      subsystems: {
        ...state.subsystems,
        engine_1: { ...(state.subsystems.engine_1 as object), mode: 'off' },
      },
    });
    const snapshot = () => ({
      position: world.get(scene.craft, LocalTransform)?.position,
      rotation: world.get(scene.craft, LocalTransform)?.rotation,
      type: world.get(scene.craft, RigidBody)?.type,
      velocity: world.get(scene.craft, RigidBody)?.linearVelocity,
      omega: world.get(scene.craft, RigidBody)?.angularVelocity,
      state: structuredClone(world.get(scene.craft, AircraftState)),
    });
    applyStart(world, scene.craft, start);
    const once = snapshot();
    expect(once.position).toEqual(start.kinematics.position);
    expect(once.velocity).toEqual(start.kinematics.velocity);
    expect(once.type).toBe('dynamic');
    expect(once.state).toEqual(structuredClone(start.state));
    applyStart(world, scene.craft, start);
    expect(snapshot()).toEqual(once);
  });
});
