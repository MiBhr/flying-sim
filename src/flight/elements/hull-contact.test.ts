import {
  QUAT_IDENTITY,
  type Quat,
  quatFromAxisAngle,
  quatMultiply,
  quatRotateVec3,
  VEC3_ZERO,
  type Vec3,
} from '@usf/core';
import { createBasicIntegrator, createPhysicsSystem, Forces, RigidBody } from '@usf/physics';
import { createWorld, LocalTransform } from '@usf/world';
import { describe, expect, it } from 'vitest';
import type { Airframe } from '../airframe.js';
import { loadAirframe, loadFiles } from '../airframes.test-helpers.js';
import { flatGround } from '../ground.js';
import { angularAccelerationWorld } from '../inertia.js';
import type { Mat3 } from '../math.js';
import {
  groundContactPoints,
  type HullStep,
  hullContactForce,
  hullSkipSet,
  solveContacts,
} from './hull-contact.js';

const G = 9.80665;
const DT = 1 / 60;
const NO_SKIP: ReadonlySet<number> = new Set();

const CUBE: Vec3[] = [];
for (const x of [-0.5, 0.5]) {
  for (const y of [-0.5, 0.5]) {
    for (const z of [-0.5, 0.5]) {
      CUBE.push({ x, y, z });
    }
  }
}
/** A solid 1 m cube of 1000 kg: I = m·a²/6. */
const CUBE_MASS = 1000;
const CUBE_INERTIA: Mat3 = [1000 / 6, 0, 0, 0, 1000 / 6, 0, 0, 0, 1000 / 6];

/** The step's velocities without contact: gravity only. */
function freeStep(v: Vec3, w: Vec3): HullStep {
  return {
    dtS: DT,
    massKg: CUBE_MASS,
    inertiaBody: CUBE_INERTIA,
    velocity: { x: v.x, y: v.y - G * DT, z: v.z },
    angularVelocity: w,
  };
}

describe('hull contact (velocity-level, spec §6.9)', () => {
  const resting = {
    position: { x: 0, y: 0.5, z: 0 },
    rotation: QUAT_IDENTITY,
    velocity: VEC3_ZERO,
    angularVelocity: VEC3_ZERO,
  };

  it('a cube resting on flat ground: the contact carries its weight exactly, no torque', () => {
    const r = hullContactForce(
      CUBE,
      resting,
      flatGround(0.001),
      NO_SKIP,
      freeStep(VEC3_ZERO, VEC3_ZERO),
    );
    expect(r.contacts).toHaveLength(4);
    // the weight plus a gentle push out of the 1 mm penetration
    expect(r.forceWorld.y).toBeGreaterThanOrEqual(CUBE_MASS * G - 1e-6);
    expect(r.forceWorld.y).toBeLessThan(CUBE_MASS * G * 1.2);
    expect(Math.abs(r.forceWorld.x) + Math.abs(r.forceWorld.z)).toBeLessThan(0.01);
    expect(Math.hypot(r.torqueWorld.x, r.torqueWorld.y, r.torqueWorld.z)).toBeLessThan(1e-3);
  });

  it('reports each point its own share of the force (they sum to the total)', () => {
    const step = freeStep(VEC3_ZERO, VEC3_ZERO);
    const points = groundContactPoints(CUBE, resting, flatGround(0.001), NO_SKIP, step, (i) => i);
    expect(points).toHaveLength(4);
    expect(points.every((p) => p.kind === 'hull' && p.tag === p.index)).toBe(true);
    const r = solveContacts(points, resting, step);
    expect(r.pointForces).toHaveLength(points.length);
    const sum = r.pointForces.reduce(
      (a, f) => ({ x: a.x + f.x, y: a.y + f.y, z: a.z + f.z }),
      VEC3_ZERO,
    );
    expect(sum.x).toBeCloseTo(r.forceWorld.x, 6);
    expect(sum.y).toBeCloseTo(r.forceWorld.y, 6);
    expect(sum.z).toBeCloseTo(r.forceWorld.z, 6);
    for (const f of r.pointForces) {
      expect(f.y / (r.forceWorld.y / 4)).toBeGreaterThan(0.9);
      expect(f.y / (r.forceWorld.y / 4)).toBeLessThan(1.1);
    }
  });

  it('a slow slide stops within the step: static friction holds (no creep)', () => {
    const k = { ...resting, velocity: { x: 0.02, y: 0, z: 0 } };
    const r = hullContactForce(CUBE, k, flatGround(0), NO_SKIP, freeStep(k.velocity, VEC3_ZERO));
    // the impulse removes the 0.02 m/s: F·dt = m·v
    expect(r.forceWorld.x * DT).toBeCloseTo(-CUBE_MASS * 0.02, 3);
  });

  it('a fast slide: sliding friction μ·N against the motion, never more', () => {
    const k = { ...resting, velocity: { x: 5, y: 0, z: 0 } };
    const r = hullContactForce(CUBE, k, flatGround(0), NO_SKIP, freeStep(k.velocity, VEC3_ZERO));
    expect(r.forceWorld.x).toBeLessThan(0);
    expect(Math.abs(r.forceWorld.x)).toBeLessThanOrEqual(0.5 * r.forceWorld.y + 1e-6);
    expect(Math.abs(r.forceWorld.x)).toBeGreaterThan(0.49 * r.forceWorld.y);
  });

  it('the impact speed is reported per point before the contact acts', () => {
    const k = { ...resting, velocity: { x: 0, y: -2.5, z: 0 } };
    const r = hullContactForce(
      CUBE,
      k,
      flatGround(0.001),
      NO_SKIP,
      freeStep(k.velocity, VEC3_ZERO),
    );
    expect(r.contacts[0]?.normalSpeedMs).toBeCloseTo(-2.5, 12);
    expect(r.contacts[0]?.kind).toBe('hull');
  });

  it('skipped points give no force', () => {
    const r = hullContactForce(
      CUBE,
      resting,
      flatGround(0.001),
      new Set([0, 1, 4, 5]),
      freeStep(VEC3_ZERO, VEC3_ZERO),
    );
    expect(r.contacts).toHaveLength(0);
    expect(r.forceWorld.y).toBe(0);
  });
});

// The D.VII on its hull alone (no aerodynamics, no gear), stepped at the game's 60 Hz with USF's
// integrator. Reference values from Bullet 3.2.7 (pybullet) with the same mass, inertia and hull
// points as spheres, μ 0.5, no restitution, at 240 Hz (scratch comparison, 2026-12-13).

interface Run {
  readonly distanceM: number;
  readonly stopS: number | undefined;
  readonly riseM: number;
  readonly minPitchDeg: number;
  readonly endPitchDeg: number;
  readonly endSpeedMs: number;
}

const D = Math.PI / 180;

function attitude(pitchDeg: number, rollDeg: number): Quat {
  return quatMultiply(
    quatFromAxisAngle({ x: 1, y: 0, z: 0 }, pitchDeg * D),
    quatFromAxisAngle({ x: 0, y: 0, z: -1 }, rollDeg * D),
  );
}

function pitchOf(q: Quat): number {
  const f = quatRotateVec3(q, { x: 0, y: 0, z: -1 });
  return Math.asin(Math.max(-1, Math.min(1, f.y))) / D;
}

function runHull(
  airframe: Airframe,
  o: { pitchDeg: number; rollDeg: number; heightM: number; velocity: Vec3; seconds: number },
): Run {
  const q0 = attitude(o.pitchDeg, o.rollDeg);
  const low = Math.min(...airframe.hull.map((p) => quatRotateVec3(q0, p).y));
  const ground = flatGround(0);
  const world = createWorld();
  const e = world.createEntity();
  world.add(e, LocalTransform, { position: { x: 0, y: o.heightM - low, z: 0 }, rotation: q0 });
  world.add(e, RigidBody, {
    mass: airframe.massKg,
    inertia: 1,
    linearVelocity: o.velocity,
    angularVelocity: VEC3_ZERO,
  });
  world.add(e, Forces);
  const physics = createPhysicsSystem(createBasicIntegrator(), { gravity: { x: 0, y: -G, z: 0 } });
  physics.init?.(world);
  const input = { isDown: () => false, pressed: () => false, released: () => false, axis: () => 0 };
  const y0 = o.heightM - low;
  let rise = 0;
  let minPitch = o.pitchDeg;
  let stop: number | undefined;
  const steps = Math.round(o.seconds / DT);
  for (let i = 0; i < steps; i++) {
    const t = world.get(e, LocalTransform);
    const b = world.get(e, RigidBody);
    const f = world.get(e, Forces);
    if (t === undefined || b === undefined || f === undefined) {
      throw new Error('missing component');
    }
    const k = {
      position: t.position,
      rotation: t.rotation,
      velocity: b.linearVelocity,
      angularVelocity: b.angularVelocity,
    };
    const gyro = angularAccelerationWorld(
      airframe.inertiaBody,
      t.rotation,
      VEC3_ZERO,
      b.angularVelocity,
      VEC3_ZERO,
    );
    const c = hullContactForce(airframe.hull, k, ground, NO_SKIP, {
      dtS: DT,
      massKg: airframe.massKg,
      inertiaBody: airframe.inertiaBody,
      velocity: { x: k.velocity.x, y: k.velocity.y - G * DT, z: k.velocity.z },
      angularVelocity: {
        x: k.angularVelocity.x + gyro.x * DT,
        y: k.angularVelocity.y + gyro.y * DT,
        z: k.angularVelocity.z + gyro.z * DT,
      },
    });
    f.force = c.forceWorld;
    f.torque = angularAccelerationWorld(
      airframe.inertiaBody,
      t.rotation,
      c.torqueWorld,
      b.angularVelocity,
      VEC3_ZERO,
    );
    world.beginStep();
    physics.fixedUpdate?.({ dt: DT, tick: i, world, input });
    world.endStep();
    const after = world.get(e, LocalTransform);
    const body = world.get(e, RigidBody);
    if (after === undefined || body === undefined) {
      throw new Error('missing component');
    }
    rise = Math.max(rise, after.position.y - y0);
    minPitch = Math.min(minPitch, pitchOf(after.rotation));
    const v = body.linearVelocity;
    if (stop === undefined && i * DT > 0.2 && Math.hypot(v.x, v.y, v.z) < 0.2) {
      stop = (i + 1) * DT;
    }
  }
  const t = world.get(e, LocalTransform);
  const b = world.get(e, RigidBody);
  if (t === undefined || b === undefined) {
    throw new Error('missing component');
  }
  const v = b.linearVelocity;
  return {
    distanceM: Math.hypot(t.position.x, t.position.z),
    stopS: stop,
    riseM: rise,
    minPitchDeg: minPitch,
    endPitchDeg: pitchOf(t.rotation),
    endSpeedMs: Math.hypot(v.x, v.y, v.z),
  };
}

const D7 = await loadFiles('fokker_d7');

describe.skipIf(!D7.hullValid)('real hull of fokker_d7 (needs re-exported colliders)', () => {
  it('skips the hull points at the wheels and has points under the nose', async () => {
    const airframe = await loadAirframe('fokker_d7');
    const skip = hullSkipSet(airframe);
    expect(skip.size).toBeGreaterThan(0);
    expect(skip.size).toBeLessThan(airframe.hull.length);
  });

  it('a 20 m/s slide in level attitude at 60 Hz: noses over and stops as in Bullet (41.1 m, 4.05 s)', async () => {
    const r = runHull(await loadAirframe('fokker_d7'), {
      pitchDeg: 0,
      rollDeg: 0,
      heightM: 0,
      velocity: { x: 0, y: 0, z: -20 },
      seconds: 8,
    });
    expect(r.distanceM).toBeGreaterThan(41.1 * 0.95);
    expect(r.distanceM).toBeLessThan(41.1 * 1.05);
    expect(r.stopS).toBeGreaterThan(3.8);
    expect(r.stopS).toBeLessThan(4.3);
    expect(r.riseM).toBeLessThan(0.6);
    expect(r.minPitchDeg).toBeLessThan(-80);
    expect(r.endSpeedMs).toBeLessThan(0.05);
  });

  it('a 15 m/s slide on three points at 60 Hz: as in Bullet (23.2 m, 3.03 s)', async () => {
    const r = runHull(await loadAirframe('fokker_d7'), {
      pitchDeg: 12.6,
      rollDeg: 0,
      heightM: 0,
      velocity: { x: 0, y: 0, z: -15 },
      seconds: 8,
    });
    expect(r.distanceM).toBeGreaterThan(23.2 * 0.95);
    expect(r.distanceM).toBeLessThan(23.2 * 1.05);
    expect(r.stopS).toBeGreaterThan(2.8);
    expect(r.stopS).toBeLessThan(3.3);
    expect(r.riseM).toBeLessThan(0.6);
    expect(r.endSpeedMs).toBeLessThan(0.05);
  });

  it('a 5 m/s slide on three points: the nose dips to about −31° and it settles back (Bullet −31.6°)', async () => {
    const r = runHull(await loadAirframe('fokker_d7'), {
      pitchDeg: 12.6,
      rollDeg: 0,
      heightM: 0,
      velocity: { x: 0, y: 0, z: -5 },
      seconds: 6,
    });
    expect(r.minPitchDeg).toBeGreaterThan(-36);
    expect(r.minPitchDeg).toBeLessThan(-26);
    expect(r.endPitchDeg).toBeGreaterThan(12);
    expect(r.endPitchDeg).toBeLessThan(14);
    expect(r.endSpeedMs).toBeLessThan(0.05);
  });

  it('a 1 m drop in level attitude: comes to rest on three points (Bullet 13.0°, 1.17 s)', async () => {
    const r = runHull(await loadAirframe('fokker_d7'), {
      pitchDeg: 0,
      rollDeg: 0,
      heightM: 1,
      velocity: VEC3_ZERO,
      seconds: 4,
    });
    expect(r.distanceM).toBeLessThan(0.7);
    expect(r.endPitchDeg).toBeGreaterThan(12);
    expect(r.endPitchDeg).toBeLessThan(14);
    expect(r.stopS).toBeLessThan(1.6);
    expect(r.endSpeedMs).toBeLessThan(0.05);
  });

  it('a wingtip strike at 15 m/s and 20° bank: no fling, stops as in Bullet (22.7 m, 3.07 s)', async () => {
    const r = runHull(await loadAirframe('fokker_d7'), {
      pitchDeg: 0,
      rollDeg: -20,
      heightM: 0.01,
      velocity: { x: 0, y: -2, z: -15 },
      seconds: 6,
    });
    expect(r.distanceM).toBeGreaterThan(22.7 * 0.9);
    expect(r.distanceM).toBeLessThan(22.7 * 1.1);
    expect(r.riseM).toBeLessThan(0.6);
    expect(r.endSpeedMs).toBeLessThan(0.05);
  });
});
