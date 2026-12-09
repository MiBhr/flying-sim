import { quatRotateVec3, type Vec3 } from '@usf/core';
import { describe, expect, it } from 'vitest';
import { createHeadlessFlight } from './harness.test-helpers.js';
import type { PistonEngineState } from './subsystems/piston-engine.js';

function bankRad(rotation: Parameters<typeof quatRotateVec3>[0]): number {
  const right = quatRotateVec3(rotation, { x: 1, y: 0, z: 0 });
  return Math.asin(-right.y);
}

const speed = (v: Vec3) => Math.hypot(v.x, v.y, v.z);

describe('airborne start', () => {
  it('fokker_d7 hands-off for 30 s: holds height, speed and wings level', async () => {
    const f = await createHeadlessFlight('fokker_d7', 'air');
    const k0 = f.kinematics();
    f.step(30);
    const k = f.kinematics();
    expect(Math.abs(k.position.y - k0.position.y)).toBeLessThan(30);
    expect(Math.abs(speed(k.velocity) - speed(k0.velocity)) / speed(k0.velocity)).toBeLessThan(
      0.05,
    );
    expect(Math.abs(bankRad(k.rotation))).toBeLessThan((5 * Math.PI) / 180);
    expect(f.state().status.mode).toBe('flying');
  });

  it('fokker_d7: stick right for 1 s banks right more than 20°', async () => {
    const f = await createHeadlessFlight('fokker_d7', 'air', (t) => ({
      axes: { roll: t < 1 ? 1 : 0 },
    }));
    f.step(1.2);
    expect(bankRad(f.kinematics().rotation)).toBeGreaterThan((20 * Math.PI) / 180);
  });

  it('pzl_los: engine 1 off at cruise yaws the nose towards it', async () => {
    const f = await createHeadlessFlight('pzl_los', 'air');
    const e1 = f.airframe.engines[0];
    expect(e1?.thrustPoint.x).toBeLessThan(0);
    f.mutateState((s) => ({ ...s, cockpit: { ...s.cockpit, magnetos: [false, true] } }));
    f.step(5);
    const nose = quatRotateVec3(f.kinematics().rotation, { x: 0, y: 0, z: -1 });
    expect(nose.x).toBeLessThan(0);
  });
});

describe('ground start', () => {
  it('fokker_d7 at rest for 10 s: no drift, on the ground', async () => {
    const f = await createHeadlessFlight('fokker_d7', 'ground');
    f.step(0.5);
    const p0 = f.kinematics().position;
    f.step(10);
    const p = f.kinematics().position;
    expect(Math.hypot(p.x - p0.x, p.y - p0.y, p.z - p0.z)).toBeLessThan(0.01);
    expect(f.state().status.mode).toBe('on_ground');
  });

  it('fokker_d7: magnetos on, starter held → engine running, propeller turning', async () => {
    const f = await createHeadlessFlight('fokker_d7', 'ground', (t) => ({
      pressed: t < 1 / 60 ? ['magnetos'] : [],
      down: t < 4 ? ['engineStart'] : [],
    }));
    f.step(5);
    const engine = f.state().subsystems.engine_1 as PistonEngineState;
    expect(engine.mode).toBe('running');
    const a0 = f.state().outputs.shaftAngleRad[0] ?? 0;
    f.step(1 / 60);
    expect(f.state().outputs.shaftAngleRad[0]).not.toBe(a0);
    expect(f.state().status.mode).toBe('on_ground');
  });

  it('fokker_d7 cranking at a standstill: the wing downwash stays physical', async () => {
    const f = await createHeadlessFlight('fokker_d7', 'ground', (t) => ({
      pressed: t < 1 / 60 ? ['magnetos'] : [],
      down: ['engineStart'],
    }));
    for (let i = 0; i < 60; i++) {
      f.step(1 / 60);
      expect(Math.abs(f.state().aero.downwashRad)).toBeLessThan(0.3);
    }
  });

  it('reset puts the aircraft back at its start', async () => {
    const f = await createHeadlessFlight('fokker_d7', 'air', (t) => ({
      axes: { pitch: t < 2 ? -1 : 0 },
      pressed: Math.abs(t - 3) < 1e-6 ? ['reset'] : [],
    }));
    const k0 = f.kinematics();
    f.step(3.1);
    expect(f.kinematics().position.y).toBeCloseTo(k0.position.y, 0);
  });
});
