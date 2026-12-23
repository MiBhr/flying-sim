// Damage model scenarios (spec "Testing"), headless through the flight system and USF physics:
// ordinary flying breaks nothing; strikes, hard landings and overstress break the right parts.

import { describe, expect, it } from 'vitest';
import { createHeadlessFlight, type HeadlessFlight } from '../harness.test-helpers.js';
import { type Obstacle, obstacleField } from '../obstacles/field.js';
import {
  bankedStrike,
  bellyTouchdown,
  fastAirStart,
  G,
  groundSpeed,
  idle,
  rolling,
  run,
  takeoffPilot,
  threePoint,
  touchdown,
} from './scenarios.test-helpers.js';

describe('phantom breakage guards: ordinary flying breaks nothing', () => {
  it.each([
    ['fokker_d7', 1.5],
    ['fokker_d7', 2],
    ['fokker_d7', 3],
    ['pzl_los', 1.5],
    ['pzl_los', 2],
    ['pzl_los', 3],
  ] as const)('%s touchdown at %s m/s sink', async (id, sink) => {
    const f = await createHeadlessFlight(id, touchdown(sink), idle);
    run(f, 3);
    expect(f.state().damage.broken).toEqual([]);
    expect(f.state().status.mode).not.toBe('crashed');
  });

  it.each([0.5, 1])(
    'pzl_los gear-up landing at %s m/s sink: it slides on, no wing or tail surface lost',
    async (sink) => {
      const f = await createHeadlessFlight('pzl_los', bellyTouchdown(sink), idle);
      run(f, 3);
      expect(f.state().damage.broken.filter((id) => /^(Wing|Stab)/.test(id))).toEqual([]);
      expect(f.state().status.mode).not.toBe('crashed');
    },
  );

  it('fokker_d7 three-point landing at 81 km/h, 0.4 m/s sink, rolled out for 20 s', async () => {
    // stick neutral on the roll-out, full back below 70 km/h (the landing runs of 2026-12-13)
    let pitch = 0;
    const f = await createHeadlessFlight('fokker_d7', threePoint(81 / 3.6, 0.4), () => ({
      axes: { throttle: -1, pitch },
    }));
    for (let i = 0; i < 20 * 60; i++) {
      f.step(1 / 60);
      pitch = groundSpeed(f) < 70 / 3.6 ? 1 : 0;
    }
    expect(f.state().damage.broken).toEqual([]);
    expect(f.state().status.mode).not.toBe('crashed');
  });

  it.each([
    ['fokker_d7', 80, 20],
    ['pzl_los', 140, 40],
  ] as const)(
    '%s takeoff run at full throttle, rotated at %s km/h, then a climb at 8° to %s s',
    async (id, rotateKmh, seconds) => {
      let flight: HeadlessFlight | undefined;
      flight = await createHeadlessFlight(
        id,
        rolling(5),
        takeoffPilot(() => flight, rotateKmh, 8),
      );
      run(flight, seconds);
      expect(flight.state().damage.broken).toEqual([]);
      expect(flight.state().status.mode).toBe('flying');
    },
    30_000,
  );

  it.each([
    ['fokker_d7', 220, 4],
    ['pzl_los', 300, 3.5],
  ] as const)('%s pull-up at %s km/h to %s g (its limit load or 4 g)', async (id, kmh, target) => {
    let pull = 0;
    let n = 1;
    const f = await createHeadlessFlight(id, fastAirStart(kmh), () => ({ axes: { pitch: pull } }));
    let v = f.kinematics().velocity;
    let held = 0;
    for (let i = 0; i < 6 * 60 && held < 60; i++) {
      // the stick moved in proportion to the load factor still wanted, held there for a second
      pull = Math.max(0, Math.min(1, pull + 0.005 * (target - n)));
      f.step(1 / 60);
      const nv = f.kinematics().velocity;
      n = Math.hypot((nv.x - v.x) * 60, (nv.y - v.y) * 60 + G, (nv.z - v.z) * 60) / G;
      v = nv;
      if (n > 0.9 * target) {
        held++;
      }
    }
    expect(held).toBeGreaterThanOrEqual(60);
    expect(f.state().damage.broken).toEqual([]);
  });
});

describe('breakage', () => {
  it('fokker_d7 at 4.5 m/s sink: a leg breaks, and that alone is no crash', async () => {
    const f = await createHeadlessFlight('fokker_d7', touchdown(4.5), idle);
    run(f, 1);
    expect(f.state().damage.broken.some((id) => id.startsWith('Leg_'))).toBe(true);
    expect(f.state().status.mode).not.toBe('crashed');
  });

  it('pzl_los at 4.5 m/s sink: a leg or gear part breaks', async () => {
    const f = await createHeadlessFlight('pzl_los', touchdown(4.5), idle);
    run(f, 1);
    expect(f.state().damage.broken.some((id) => /^(Leg_|Gear_)/.test(id))).toBe(true);
  });

  // past 25° of bank the lower wingtip, not the wheel, is the D.VII's lowest point
  // at 3 m/s the left wheel lands first and the tip only grazes: the structure takes a slow
  // approach over its crush depth (final review C1), so the strike needs a harder hit
  it('fokker_d7 wingtip strike at 15 m/s, 35° bank, 5 m/s sink: a left wing panel breaks first', async () => {
    const f = await createHeadlessFlight('fokker_d7', bankedStrike(15, 35, 5), idle);
    run(f, 2);
    // the first part to go is a left wing panel; what breaks as the wreck tumbles on is free
    const broken = f.state().damage.broken;
    expect(broken[0]).toMatch(/^Wing_.*_L$/);
  });

  it('fokker_d7 nose-over at 20 m/s, full power, stick forward, brakes: the propeller breaks', async () => {
    const f = await createHeadlessFlight('fokker_d7', rolling(20), () => ({
      axes: { pitch: -1, throttle: 1 },
      down: ['brakes'],
    }));
    run(f, 4);
    expect(f.state().damage.broken).toContain('Prop_1');
  });

  // at 250 km/h the wing stalls at 8 g, short of the 9 g ultimate load
  it('fokker_d7 full pull at 300 km/h: the wings fold', async () => {
    const f = await createHeadlessFlight('fokker_d7', fastAirStart(300), () => ({
      axes: { pitch: 1 },
    }));
    const peak = run(f, 3);
    expect(f.state().damage.broken.some((id) => id.startsWith('Wing_'))).toBe(true);
    expect(peak).toBeGreaterThan(6);
  });

  it('after a break, R restores the whole aircraft', async () => {
    let reset = false;
    const f = await createHeadlessFlight('fokker_d7', bankedStrike(15, 35, 3), () => ({
      axes: { throttle: -1 },
      pressed: reset ? ['reset'] : [],
    }));
    run(f, 2);
    expect(f.state().damage.broken.length).toBeGreaterThan(0);
    expect(f.massKg()).toBeLessThan(f.airframe.massKg);
    reset = true;
    f.step(1 / 60);
    // the start itself is a strike: look before the next step strikes again
    expect(f.state().damage.broken).toEqual([]);
    expect(f.state().status.mode).not.toBe('crashed');
    expect(f.massKg()).toBe(f.airframe.massKg);
  });
});

describe('hard landings: the undercarriage gives way first', () => {
  it.each([
    ['albatros_b2', 4.5],
    ['albatros_b2', 6],
    ['fokker_d7', 4.5],
    ['fokker_d7', 6],
    ['pzl_los', 4.5],
    ['pzl_los', 6],
  ] as const)('%s on its main wheels at %s m/s sink', async (id, sink) => {
    const f = await createHeadlessFlight(id, touchdown(sink), idle);
    for (let i = 0; i < 60 && f.state().damage.broken.length === 0; i++) {
      f.step(1 / 60);
    }
    // in the order they broke; the leg is the weak link, not the engine mount or the wing
    // (a biplane's main legs share one undercarriage, which goes as a whole)
    expect(f.state().damage.broken[0]).toMatch(id === 'pzl_los' ? /^Leg/ : /^(Gear|Leg)/);
  });
});

describe('obstacles (damage model §9)', () => {
  it('fokker_d7 at 100 km/h meets a trunk 3 m left of its track: a left wing breaks, no right one', async () => {
    const trunk: Obstacle = {
      kind: 'trunk',
      base: { x: -3, y: 0, z: -40 },
      heightM: 2000,
      radiusM: 0.3,
    };
    const f = await createHeadlessFlight('fokker_d7', fastAirStart(100), idle, undefined, {
      obstacles: obstacleField([trunk]),
    });
    run(f, 2);
    const broken = f.state().damage.broken;
    expect(broken.some((id) => /^Wing_(Lower|Upper)_L$/.test(id))).toBe(true);
    expect(broken.some((id) => /^Wing_.*_R$/.test(id))).toBe(false);
  });

  it('fokker_d7 at 100 km/h into a 2 m building 3 m left of its track: a left wing breaks', async () => {
    const hut: Obstacle = {
      kind: 'box',
      center: { x: -3, y: 1000, z: -40 },
      rotation: { x: 0, y: 0, z: 0, w: 1 },
      size: { x: 2, y: 40, z: 2 },
    };
    const f = await createHeadlessFlight('fokker_d7', fastAirStart(100), idle, undefined, {
      obstacles: obstacleField([hut]),
    });
    run(f, 2);
    const broken = f.state().damage.broken;
    expect(broken.some((id) => /^Wing_(Lower|Upper)_L$/.test(id))).toBe(true);
    expect(broken.some((id) => /^Wing_.*_R$/.test(id))).toBe(false);
  });

  it.each([
    ['albatros_b2', 90, ['Prop_1', 'Nose']],
    ['fokker_d7', 140, ['Prop_1', 'Nose']],
    ['pzl_los', 340, ['Prop_1', 'Prop_2', 'Nacelle_L', 'Nacelle_R']],
  ] as const)('%s straight into a building at %s km/h: a crash', async (id, kmh, lost) => {
    // the propeller breaks first and takes the step's impulse with it; the fuselage behind it
    // stops the aircraft in the same step, and that is what the status has to see
    const house: Obstacle = {
      kind: 'box',
      center: { x: 0, y: 1000, z: -40 },
      rotation: { x: 0, y: 0, z: 0, w: 1 },
      size: { x: 12, y: 40, z: 12 },
    };
    const f = await createHeadlessFlight(id, fastAirStart(kmh), idle, undefined, {
      obstacles: obstacleField([house]),
    });
    run(f, 2.5);
    // what stands in front goes: the engines, not a propeller only
    expect(f.state().damage.broken).toEqual(expect.arrayContaining([...lost]));
    expect(f.state().status).toEqual({ mode: 'crashed', reason: 'collision' });
  });

  it('fokker_d7 through a tree crown at 100 km/h: slowed, nothing broken', async () => {
    const crown = (z: number): Obstacle => ({
      kind: 'crown',
      center: { x: 0, y: 1000, z },
      radii: { x: 6, y: 6, z: 6 },
    });
    const clear = await createHeadlessFlight('fokker_d7', fastAirStart(100), idle);
    const through = await createHeadlessFlight('fokker_d7', fastAirStart(100), idle, undefined, {
      obstacles: obstacleField([crown(-15)]),
    });
    run(clear, 1);
    run(through, 1);
    expect(groundSpeed(through)).toBeLessThan(groundSpeed(clear) - 0.5);
    expect(through.state().damage.broken).toEqual([]);
  });

  it('fokker_d7 through a dense crown at 250 km/h: the loads stay finite', async () => {
    const crowns = [-20, -28, -36].map(
      (z): Obstacle => ({
        kind: 'crown',
        center: { x: 0, y: 1000, z },
        radii: { x: 8, y: 8, z: 8 },
      }),
    );
    const f = await createHeadlessFlight('fokker_d7', fastAirStart(250), idle, undefined, {
      obstacles: obstacleField(crowns),
    });
    run(f, 1);
    for (const l of f.state().outputs.loads) {
      expect(Number.isFinite(l.forceBodyN.x + l.forceBodyN.y + l.forceBodyN.z)).toBe(true);
    }
    expect(Number.isFinite(f.kinematics().velocity.z)).toBe(true);
  });
});
