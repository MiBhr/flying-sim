import { describe, expect, it } from 'vitest';
import { FLIGHT_DATA } from '../aircraft/flight-data.js';
import type { Airframe } from './airframe.js';
import { buildAirframe } from './build.js';
import { initialCockpit, updateCockpit } from './cockpit.js';
import type { PilotCommands } from './commands.js';
import { parseAircraftFiles } from './load.js';
import { collidersPath, modelPath, readPublicFile } from './test-files.test-helpers.js';

async function airframeOf(id: 'fokker_d7' | 'pzl_los' | 'fa50' | 'b25'): Promise<Airframe> {
  const files = parseAircraftFiles(
    await readPublicFile(modelPath(id)),
    await readPublicFile(collidersPath(id)),
  );
  const data = FLIGHT_DATA[id];
  if (data === undefined) {
    throw new Error(id);
  }
  return buildAirframe(files, data);
}

const D7 = await airframeOf('fokker_d7');
const LOS = await airframeOf('pzl_los');
const JET = await airframeOf('fa50');
const B25 = await airframeOf('b25');

const IDLE: PilotCommands = {
  pitch: 0,
  roll: 0,
  pitchKeys: 0,
  rollKeys: 0,
  stickCenter: false,
  yaw: 0,
  yawKeys: 0,
  pedalsCenter: false,
  throttle: 0,
  throttleAbsolute: false,
  rpm: 0,
  engineStart: false,
  engineStop: false,
  magnetosToggle: false,
  flaps: 0,
  trim: 0,
  brakes: 0,
  gearToggle: false,
  airbrakeToggle: false,
  brakeChute: false,
  reset: false,
};

const DT = 1 / 60;

describe('cockpit', () => {
  it('throttle up held 1 s moves the lever 0.5, clamped to [0, 1]', () => {
    let c = initialCockpit(D7, 'ground');
    for (let i = 0; i < 60; i++) {
      c = updateCockpit(c, { ...IDLE, throttle: 1 }, D7, DT);
    }
    expect(c.throttle[0]).toBeCloseTo(0.5, 9);
    for (let i = 0; i < 120; i++) {
      c = updateCockpit(c, { ...IDLE, throttle: 1 }, D7, DT);
    }
    expect(c.throttle[0]).toBe(1);
    for (let i = 0; i < 300; i++) {
      c = updateCockpit(c, { ...IDLE, throttle: -1 }, D7, DT);
    }
    expect(c.throttle[0]).toBe(0);
  });

  it('absolute throttle sets the lever directly', () => {
    const c = updateCockpit(
      initialCockpit(D7, 'ground'),
      { ...IDLE, throttle: 0.3, throttleAbsolute: true },
      D7,
      DT,
    );
    expect(c.throttle[0]).toBeCloseTo(0.3, 12);
  });

  it('fokker_d7 has no trim device, fixed gear and no rpm lever', () => {
    let c = initialCockpit(D7, 'air');
    c = updateCockpit(c, { ...IDLE, trim: 1, gearToggle: true, rpm: -1 }, D7, DT);
    expect(c.trim).toBe(0);
    expect(c.gearLever).toBe('down');
    expect(c.rpmLever[0]).toBe(1);
  });

  it('pzl_los: gear toggles, trim moves, flaps step through the notches', () => {
    let c = initialCockpit(LOS, 'air');
    expect(c.gearLever).toBe('up');
    c = updateCockpit(c, { ...IDLE, gearToggle: true, trim: 1 }, LOS, DT);
    expect(c.gearLever).toBe('down');
    expect(c.trim).toBeGreaterThan(0);
    for (let i = 0; i < 10; i++) {
      c = updateCockpit(c, { ...IDLE, flaps: 1 }, LOS, DT);
    }
    expect(c.flapNotch).toBe(3);
    c = updateCockpit(c, { ...IDLE, flaps: -1 }, LOS, DT);
    expect(c.flapNotch).toBe(2);
  });

  it('b25: rpm lever moves on a constant-speed propeller', () => {
    let c = initialCockpit(B25, 'air');
    c = updateCockpit(c, { ...IDLE, rpm: -1 }, B25, 1);
    expect(c.rpmLever.every((r) => r < 1)).toBe(true);
  });

  it('pzl_los: the lever of a two-position propeller starts in fine on the ground, coarse in the air', () => {
    expect(initialCockpit(LOS, 'ground').rpmLever).toEqual([1, 1]);
    let c = initialCockpit(LOS, 'air');
    expect(c.rpmLever).toEqual([0, 0]);
    c = updateCockpit(c, { ...IDLE, rpm: 1 }, LOS, 1);
    expect(c.rpmLever.every((r) => r > 0)).toBe(true);
  });

  it('starts: ground = magnetos off, brakes on; air = magnetos on', () => {
    const g = initialCockpit(LOS, 'ground');
    expect(g.magnetos).toEqual([false, false]);
    expect(g.brakes).toBe(1);
    expect(g.gearLever).toBe('down');
    expect(initialCockpit(LOS, 'air').magnetos).toEqual([true, true]);
  });

  it('magnetos toggle flips all, starter follows engineStart', () => {
    let c = initialCockpit(LOS, 'ground');
    c = updateCockpit(c, { ...IDLE, magnetosToggle: true, engineStart: true }, LOS, DT);
    expect(c.magnetos).toEqual([true, true]);
    expect(c.starter).toEqual([true, true]);
    c = updateCockpit(c, IDLE, LOS, DT);
    expect(c.starter).toEqual([false, false]);
  });
});

describe('pedals', () => {
  function hold(yaw: number, seconds: number, start = initialCockpit(D7, 'ground')) {
    let c = start;
    for (let i = 0; i < Math.round(seconds / DT); i++) {
      c = updateCockpit(c, { ...IDLE, yaw }, D7, DT);
    }
    return c;
  }

  it('move at 1.5 per second: a 0.2 s key press gives 0.3, a held key reaches full in 2/3 s', () => {
    expect(hold(1, 0.2).pedals).toBeCloseTo(0.3, 6);
    expect(hold(1, 1).pedals).toBe(1);
    expect(hold(-1, 0.4).pedals).toBeCloseTo(-0.6, 6);
  });

  it('return to centre at the same rate when released', () => {
    const full = hold(1, 1);
    expect(hold(0, 0.4, full).pedals).toBeCloseTo(0.4, 6);
    expect(hold(0, 1, full).pedals).toBe(0);
  });
});

describe('pedal keys', () => {
  function keys(
    yawKeys: number,
    seconds: number,
    start = initialCockpit(D7, 'ground'),
    extra: Partial<PilotCommands> = {},
  ) {
    let c = start;
    for (let i = 0; i < Math.round(seconds / DT); i++) {
      c = updateCockpit(c, { ...IDLE, ...extra, yawKeys }, D7, DT);
    }
    return c;
  }

  it('move the pedals at 1 per second and leave them where released', () => {
    const pressed = keys(1, 0.3);
    expect(pressed.pedals).toBeCloseTo(0.3, 6);
    expect(keys(0, 2, pressed).pedals).toBeCloseTo(0.3, 6);
    expect(keys(-1, 0.5, pressed).pedals).toBeCloseTo(-0.2, 6);
  });

  it('F centres them, as fast as the feet move', () => {
    const full = keys(1, 1.2);
    expect(full.pedals).toBe(1);
    const once = updateCockpit(full, { ...IDLE, pedalsCenter: true }, D7, DT);
    expect(once.pedalsHeld).toBe(0);
    expect(keys(0, 0.4, once).pedals).toBeCloseTo(1 - 1.5 * (0.4 + DT), 6);
    expect(keys(0, 1, once).pedals).toBe(0);
  });

  it('the gamepad pedal axis adds to where the keys left them', () => {
    const held = keys(1, 0.3);
    expect(keys(0, 1, held, { yaw: 0.5 }).pedals).toBeCloseTo(0.8, 6);
    expect(keys(0, 1, held, { yaw: 1 }).pedals).toBe(1);
  });
});

describe('stick keys', () => {
  function keys(
    pitchKeys: number,
    rollKeys: number,
    seconds: number,
    start = initialCockpit(D7, 'air'),
  ) {
    let c = start;
    for (let i = 0; i < Math.round(seconds / DT); i++) {
      c = updateCockpit(c, { ...IDLE, pitchKeys, rollKeys }, D7, DT);
    }
    return c;
  }

  it('move the stick at 0.5 per second: a 0.4 s press gives 0.2, a held key reaches full in 2 s', () => {
    expect(keys(-1, 0, 0.4).stick.pitch).toBeCloseTo(-0.2, 6);
    expect(keys(0, 1, 0.6).stick.roll).toBeCloseTo(0.3, 6);
    expect(keys(1, 0, 3).stick.pitch).toBe(1);
  });

  it('the stick stays where the keys left it', () => {
    const held = keys(-1, 1, 0.4);
    const later = keys(0, 0, 5, held);
    expect(later.stick.pitch).toBeCloseTo(-0.2, 6);
    expect(later.stick.roll).toBeCloseTo(0.2, 6);
  });

  it('centring puts the held stick back in the middle', () => {
    const held = keys(-1, 1, 0.4);
    const c = updateCockpit(held, { ...IDLE, stickCenter: true }, D7, DT);
    expect(c.stick).toEqual({ pitch: 0, roll: 0 });
  });

  it('a stick axis (gamepad) adds its deflection to the held one, within [−1, 1]', () => {
    const held = keys(-1, 0, 0.4);
    expect(updateCockpit(held, { ...IDLE, pitch: 0.5 }, D7, DT).stick.pitch).toBeCloseTo(0.3, 6);
    expect(updateCockpit(held, { ...IDLE, pitch: -1 }, D7, DT).stick.pitch).toBe(-1);
    // released, the axis leaves only the held deflection
    expect(updateCockpit(held, IDLE, D7, DT).stick.pitch).toBeCloseTo(-0.2, 6);
  });
});

const CHUTE = {
  attachNode: 'Pt_Chute',
  areaM2: 17,
  cd: 1,
  openingS: 1.5,
  weakLinkN: 82_000,
  source: 'test',
};

describe('jet cockpit (fa50)', () => {
  const DT = 1 / 60;
  const run = (
    c: ReturnType<typeof initialCockpit>,
    cmd: Partial<PilotCommands>,
    seconds: number,
  ) => {
    let s = c;
    for (let i = 0; i < Math.round(seconds / DT); i++) {
      s = updateCockpit(s, { ...IDLE, ...cmd }, JET, DT);
    }
    return s;
  };

  it('the throttle stops at full dry thrust until its key is let go, then lights the burner', () => {
    let c = run(initialCockpit(JET, 'air'), { throttle: 1 }, 5);
    expect(c.throttle[0]).toBeCloseTo(0.8, 9);
    c = run(c, {}, 0.1);
    expect(c.throttle[0]).toBeCloseTo(0.8, 9);
    c = run(c, { throttle: 1 }, 5);
    expect(c.throttle[0]).toBe(1);
    // back below the stop it holds again
    c = run(c, { throttle: -1 }, 1);
    expect(c.throttle[0]).toBeLessThan(0.8);
    c = run(c, { throttle: 1 }, 5);
    expect(c.throttle[0]).toBeCloseTo(0.8, 9);
  });

  it('stick and pedals spring back when their keys are let go', () => {
    let c = run(initialCockpit(JET, 'air'), { pitchKeys: 1, rollKeys: -1, yawKeys: 1 }, 1);
    expect(c.stick.pitch).toBeGreaterThan(0.9);
    expect(c.stick.roll).toBeLessThan(-0.9);
    c = run(c, {}, 1.5);
    expect(c.stick.pitch).toBeCloseTo(0, 9);
    expect(c.stick.roll).toBeCloseTo(0, 9);
    expect(c.pedals).toBeCloseTo(0, 9);
  });

  it('the airbrake switch goes out and in; aircraft without airbrakes have none', () => {
    let c = initialCockpit(JET, 'air');
    expect(c.airbrake).toBe(0);
    c = updateCockpit(c, { ...IDLE, airbrakeToggle: true }, JET, DT);
    expect(c.airbrake).toBe(1);
    c = updateCockpit(c, { ...IDLE, airbrakeToggle: true }, JET, DT);
    expect(c.airbrake).toBe(0);
    const d7 = updateCockpit(initialCockpit(D7, 'air'), { ...IDLE, airbrakeToggle: true }, D7, DT);
    expect(d7.airbrake).toBeUndefined();
  });

  it('the brake parachute is streamed, then dropped for good; aircraft without one have none', () => {
    const mig = { ...JET, data: { ...JET.data, brakeChute: CHUTE } };
    let c = initialCockpit(mig, 'air');
    expect(c.brakeChute).toBe('stowed');
    for (const next of ['streamed', 'dropped', 'dropped']) {
      c = updateCockpit(c, { ...IDLE, brakeChute: true }, mig, DT);
      expect(c.brakeChute).toBe(next);
      c = updateCockpit(c, IDLE, mig, DT);
      expect(c.brakeChute).toBe(next);
    }
    expect(initialCockpit(JET, 'air').brakeChute).toBeUndefined();
  });
});

describe('three-axis trim and feathering (b25)', async () => {
  const air = initialCockpit(B25, 'air');

  it('moves the roll and yaw trims at the rate of the pitch trim, within ±1', () => {
    let c = updateCockpit(air, { ...IDLE, trimRoll: 1, trimYaw: -1 }, B25, 1);
    expect(c.trimRoll).toBeCloseTo(0.25, 9);
    expect(c.trimYaw).toBeCloseTo(-0.25, 9);
    c = updateCockpit(c, { ...IDLE, trimRoll: 1, trimYaw: -1 }, B25, 60);
    expect([c.trimRoll, c.trimYaw]).toEqual([1, -1]);
  });

  it('a feathering button cuts its own engine; pressed again it turns the ignition back on', () => {
    const cut = updateCockpit(air, { ...IDLE, feather: [true, false] }, B25, DT);
    expect(cut.feathered).toEqual([true, false]);
    expect(cut.magnetos).toEqual([false, true]);
    const held = updateCockpit(cut, IDLE, B25, DT);
    expect(held.feathered).toEqual([true, false]);
    const back = updateCockpit(held, { ...IDLE, feather: [true, false] }, B25, DT);
    expect(back.feathered).toEqual([false, false]);
    expect(back.magnetos).toEqual([true, true]);
  });

  it('an aircraft without the devices ignores the commands', () => {
    const c = updateCockpit(
      initialCockpit(D7, 'air'),
      { ...IDLE, trimRoll: 1, trimYaw: 1, feather: [true, true] },
      D7,
      DT,
    );
    expect(c.trimRoll).toBeUndefined();
    expect(c.trimYaw).toBeUndefined();
    expect(c.feathered).toBeUndefined();
    expect(c.magnetos).toEqual([true]);
  });
});
