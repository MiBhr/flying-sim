import type { Vec3 } from '@usf/core';
import { describe, expect, it } from 'vitest';
import { isa } from './atmosphere.js';
import { flatGround } from './ground.js';
import { createHeadlessFlight } from './harness.test-helpers.js';
import { bodyToWorld } from './math.js';
import { computeLoads } from './model.js';

const sum = (vs: readonly Vec3[]): Vec3 =>
  vs.reduce((a, v) => ({ x: a.x + v.x, y: a.y + v.y, z: a.z + v.z }), { x: 0, y: 0, z: 0 });

function expectClose(a: Vec3, b: Vec3, tolerance: number): void {
  expect(Math.abs(a.x - b.x)).toBeLessThan(tolerance);
  expect(Math.abs(a.y - b.y)).toBeLessThan(tolerance);
  expect(Math.abs(a.z - b.z)).toBeLessThan(tolerance);
}

async function loadsAfter(start: 'air' | 'ground', seconds: number) {
  // the air start has the engine running; on the ground: magnetos on, start, full throttle
  const f = await createHeadlessFlight('fokker_d7', start, (t) =>
    start === 'air'
      ? {}
      : {
          pressed: t < 1 / 60 ? ['magnetos'] : [],
          down: t < 3 ? ['engineStart'] : [],
          axes: { throttle: t > 4 ? 1 : 0 },
        },
  );
  f.step(seconds);
  const k = f.kinematics();
  return {
    k,
    loads: computeLoads(f.airframe, k, f.state(), isa(k.position.y), flatGround(0), {
      dtS: 1 / 60,
      gravity: { x: 0, y: -9.81, z: 0 },
    }),
  };
}

describe('load breakdown (HUD telemetry)', () => {
  it('in flight: wing, tailplane, fin, fuselage and engine, summing to the total force and moment', async () => {
    const { k, loads } = await loadsAfter('air', 2);
    const parts = loads.outputs.loads;
    expect(parts.map((p) => p.id)).toEqual(
      expect.arrayContaining(['wing', 'stab_h', 'stab_v', 'body', 'engine_1']),
    );
    const force = bodyToWorld(k.rotation, sum(parts.map((p) => p.forceBodyN)));
    const torque = bodyToWorld(k.rotation, sum(parts.map((p) => p.torqueBodyNm)));
    expectClose(force, loads.forceWorld, 1e-6);
    expectClose(torque, loads.torqueWorld, 1e-6);
    // the engine pulls forward (−Z in the body frame)
    expect(parts.find((p) => p.id === 'engine_1')?.forceBodyN.z).toBeLessThan(-500);
  });

  it('on the ground: the gear carries the aircraft and the sum still matches', async () => {
    const { k, loads } = await loadsAfter('ground', 6);
    const parts = loads.outputs.loads;
    const gear = parts.find((p) => p.id === 'gear');
    expect(gear?.forceBodyN.y).toBeGreaterThan(5000);
    expectClose(
      bodyToWorld(k.rotation, sum(parts.map((p) => p.forceBodyN))),
      loads.forceWorld,
      1e-6,
    );
    expectClose(
      bodyToWorld(k.rotation, sum(parts.map((p) => p.torqueBodyNm))),
      loads.torqueWorld,
      1e-6,
    );
  });
});
