import { Collider, Forces, RigidBody } from '@usf/physics';
import { Renderable } from '@usf/render';
import { createWorld, LocalTransform } from '@usf/world';
import { Quaternion, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { AIRFIELDS } from './airfields.js';
import { loadAirframe } from './flight/airframes.test-helpers.js';
import { flatGround } from './flight/ground.js';
import { AircraftState } from './flight/state.js';
import { airStart, applyStart } from './flight/system.js';
import { createScene, GROUND_LEVEL, runwayKind } from './scene.js';

const airframe = await loadAirframe('fokker_d7');
const start = airStart(airframe, flatGround(GROUND_LEVEL));

describe('scene', () => {
  it('a strip per airfield, at its origin turned to its heading, drawn only (no collider)', () => {
    const world = createWorld();
    const scene = createScene(world, { airframe, start });
    expect(scene.runways).toHaveLength(AIRFIELDS.length);
    AIRFIELDS.forEach((a, i) => {
      const runway = scene.runways[i];
      if (runway === undefined) {
        throw new Error('runway');
      }
      expect(world.get(runway, Renderable)?.kind).toBe(runwayKind(a.id));
      const t = world.get(runway, LocalTransform);
      expect(t?.position).toEqual({ x: a.originX, y: GROUND_LEVEL, z: a.originZ });
      // local −Z (the take-off direction) points to the heading: north (−Z) turned clockwise
      const q = t?.rotation ?? { x: 0, y: 0, z: 0, w: 1 };
      const along = new Quaternion(q.x, q.y, q.z, q.w);
      const d = new Vector3(0, 0, -1).applyQuaternion(along);
      const h = (a.headingDeg * Math.PI) / 180;
      expect(d.x).toBeCloseTo(Math.sin(h), 9);
      expect(d.z).toBeCloseTo(-Math.cos(h), 9);
      expect(world.has(runway, Collider)).toBe(false);
      expect(world.has(runway, RigidBody)).toBe(false);
    });
  });

  it('the ground is not drawn (the terrain layer draws it)', () => {
    const world = createWorld();
    const scene = createScene(world, { airframe, start });
    expect(world.has(scene.ground, Renderable)).toBe(false);
  });

  it('the scenery is drawn only: no collider, the flight model keeps the flat ground', () => {
    const world = createWorld();
    const scene = createScene(world, { airframe, start });
    expect(world.get(scene.scenery, Renderable)?.kind).toBe('scenery');
    expect(world.has(scene.scenery, Collider)).toBe(false);
    expect(world.has(scene.scenery, RigidBody)).toBe(false);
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
