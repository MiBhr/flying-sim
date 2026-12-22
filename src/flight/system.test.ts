import { quatRotateVec3, type Vec3 } from '@usf/core';
import { describe, expect, it } from 'vitest';
import type { Airframe } from './airframe.js';
import { flatGround } from './ground.js';
import { createHeadlessFlight } from './harness.test-helpers.js';
import { GEAR_DOWN } from './subsystems/gear.js';
import type { PistonEngineState } from './subsystems/piston-engine.js';
import { airStart, groundStart, onSlope, type StartSpec, turnedStart } from './system.js';

function bankRad(rotation: Parameters<typeof quatRotateVec3>[0]): number {
  const right = quatRotateVec3(rotation, { x: 1, y: 0, z: 0 });
  return Math.asin(-right.y);
}

const speed = (v: Vec3) => Math.hypot(v.x, v.y, v.z);

describe('airborne start', () => {
  it.each(['fokker_d7', 'pzl_los'] as const)(
    '%s hands-off for 30 s: holds height, speed and wings level',
    async (id) => {
      const f = await createHeadlessFlight(id, 'air');
      const k0 = f.kinematics();
      f.step(30);
      const k = f.kinematics();
      expect(Math.abs(k.position.y - k0.position.y)).toBeLessThan(30);
      expect(Math.abs(speed(k.velocity) - speed(k0.velocity)) / speed(k0.velocity)).toBeLessThan(
        0.05,
      );
      expect(Math.abs(bankRad(k.rotation))).toBeLessThan((5 * Math.PI) / 180);
      expect(f.state().status.mode).toBe('flying');
    },
  );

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

  it('albatros_b2: engine started, full throttle, it leaves the ground within 250 m', async () => {
    const f = await createHeadlessFlight('albatros_b2', 'ground', (t) => ({
      pressed: t < 1 / 60 ? ['magnetos'] : [],
      down: t < 4 ? ['engineStart'] : [],
      axes: { throttle: t > 5 && t < 9 ? 1 : 0 },
    }));
    f.step(19);
    expect(f.state().status.mode).toBe('flying');
    expect(Math.abs(f.kinematics().position.z)).toBeLessThan(250);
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

  it('above a raised datum: trimmed in the thinner air, faster, and it stays level', async () => {
    const low = await createHeadlessFlight('fokker_d7', 'air');
    const high = await createHeadlessFlight('fokker_d7', 'air', undefined, undefined, {
      datumAltitudeM: 3000,
    });
    const speed = (v: { x: number; y: number; z: number }) => Math.hypot(v.x, v.y, v.z);
    const k0 = high.kinematics();
    expect(k0.position.y).toBeCloseTo(low.kinematics().position.y, 6);
    expect(speed(k0.velocity)).toBeGreaterThan(speed(low.kinematics().velocity) * 1.1);
    high.step(3);
    expect(Math.abs(high.kinematics().position.y - k0.position.y)).toBeLessThan(5);
  });

  it('a start turned to a heading: the nose and the motion point that way, nothing else changes', async () => {
    const f = await createHeadlessFlight('fokker_d7', 'air');
    const s = airStart(f.airframe, flatGround(0));
    const heading = (289 * Math.PI) / 180;
    const t = turnedStart(s, -heading);
    const nose = quatRotateVec3(t.kinematics.rotation, { x: 0, y: 0, z: -1 });
    // clockwise from north (world −Z): east is +X
    expect(Math.atan2(nose.x, -nose.z)).toBeCloseTo(heading - 2 * Math.PI, 2);
    const v = t.kinematics.velocity;
    const v0 = s.kinematics.velocity;
    expect(Math.hypot(v.x, v.y, v.z)).toBeCloseTo(Math.hypot(v0.x, v0.y, v0.z), 9);
    expect(v.y).toBeCloseTo(v0.y, 9);
    expect(Math.atan2(v.x, -v.z)).toBeCloseTo(heading - 2 * Math.PI, 1);
    expect(t.kinematics.position).toEqual(s.kinematics.position);
    expect(t.state).toBe(s.state);
  });

  it('a ground start on a slope: every wheel as high above the surface as on the flat', async () => {
    const { airframe } = await createHeadlessFlight('fokker_d7', 'ground');
    // rises 5 cm per metre to the east, falls 3 cm per metre to the south
    const l = Math.hypot(0.05, 1, 0.03);
    const normal = { x: -0.05 / l, y: 1 / l, z: 0.03 / l };
    const slope = (x: number, z: number) => ({ heightM: 7 + 0.05 * x - 0.03 * z, normal });
    const flat = turnedStart(groundStart(airframe, flatGround(0)), 1.1);
    const tilted = onSlope(turnedStart(groundStart(airframe, slope), 1.1), slope);
    const above = (s: StartSpec, point: Vec3, ground: typeof slope): number => {
      const p = quatRotateVec3(s.kinematics.rotation, point);
      const at = s.kinematics.position;
      const g = ground(at.x + p.x, at.z + p.z);
      return (at.y + p.y - g.heightM) * g.normal.y;
    };
    for (const leg of airframe.legs) {
      expect(above(tilted, leg.contact, slope)).toBeCloseTo(
        above(flat, leg.contact, flatGround(0)),
        6,
      );
    }
    // and on the flat it changes nothing
    expect(onSlope(flat, flatGround(0))).toEqual(flat);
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

/**
 * Level flight at the trim speed, gear down, the lowest wheel just touching the ground and the
 * aircraft sinking at `sinkMs`.
 */
function touchdown(sinkMs: number): (airframe: Airframe) => StartSpec {
  return (airframe) => {
    const s = airStart(airframe, flatGround(0));
    const k = s.kinematics;
    const lowest = Math.min(...airframe.legs.map((l) => quatRotateVec3(k.rotation, l.contact).y));
    return {
      ...s,
      kinematics: {
        ...k,
        position: { ...k.position, y: -lowest + 0.005 },
        velocity: { ...k.velocity, y: -sinkMs },
      },
      state: {
        ...s.state,
        cockpit: { ...s.state.cockpit, gearLever: 'down' },
        subsystems: { ...s.state.subsystems, gear: GEAR_DOWN },
      },
    };
  };
}

describe('touchdown: the gear absorbs a landing, or breaks under the load (spec §6.9)', () => {
  const idle = () => ({ axes: { throttle: -1 } });
  it.each([
    ['fokker_d7', 1.5],
    ['fokker_d7', 3],
    ['pzl_los', 1.5],
    ['pzl_los', 3],
  ] as const)('%s, wings level at %s m/s sink: lands (it may bounce), no crash', async (id, v) => {
    const f = await createHeadlessFlight(id, touchdown(v), idle);
    f.step(3);
    expect(f.state().status.mode).not.toBe('crashed');
  });

  // with the damage model (spec 2026-12-13 §4) a broken leg is a broken part, not a crash
  it.each(['fokker_d7', 'pzl_los'] as const)(
    '%s, wings level at 4.5 m/s sink: the gear breaks',
    async (id) => {
      const f = await createHeadlessFlight(id, touchdown(4.5), idle);
      f.step(3);
      expect(f.state().damage.broken.some((p) => /^(Leg_|Gear)/.test(p))).toBe(true);
    },
  );
});
