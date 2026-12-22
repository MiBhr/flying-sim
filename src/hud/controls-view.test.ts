import { describe, expect, it } from 'vitest';
import type { CockpitControls } from '../flight/cockpit.js';
import { controlsView } from './controls-view.js';

const COCKPIT: CockpitControls = {
  stick: { pitch: 0, roll: 0 },
  stickHeld: { pitch: 0, roll: 0 },
  pedals: 0,
  pedalsHeld: 0,
  throttle: [0],
  rpmLever: [1],
  magnetos: [true],
  starter: [false],
  flapNotch: 0,
  trim: 0,
  brakes: 0,
  parkingBrake: false,
  gearLever: 'down',
};

describe('controlsView (stick seen from above: forward is up, right is right)', () => {
  it('centred controls sit in the middle', () => {
    const v = controlsView(COCKPIT, false);
    expect(v.stick).toEqual({ x: 0, y: 0 });
    expect(v.held).toBeUndefined();
    expect(v.pedals).toBe(0);
    expect(v.stickText).toBe('centred');
  });

  it('stick forward and right: up and right, with the share in words', () => {
    const v = controlsView(
      { ...COCKPIT, stick: { pitch: -0.2, roll: 0.3 }, stickHeld: { pitch: -0.2, roll: 0.3 } },
      false,
    );
    expect(v.stick.x).toBeCloseTo(0.3, 9);
    expect(v.stick.y).toBeCloseTo(0.2, 9);
    expect(v.stickText).toBe('fwd 20 % · right 30 %');
  });

  it('the held stick shows apart only when a stick axis moves the stick away from it', () => {
    const same = { pitch: 0.5, roll: 0 };
    expect(controlsView({ ...COCKPIT, stick: same, stickHeld: same }, false).held).toBeUndefined();
    const v = controlsView(
      { ...COCKPIT, stick: { pitch: 0.5, roll: 0 }, stickHeld: { pitch: 0.2, roll: 0 } },
      false,
    );
    expect(v.held?.y).toBeCloseTo(-0.2, 9);
    expect(v.stickText).toBe('back 50 %');
  });

  it('pedals, throttle per engine and, with a trim device only, the trim', () => {
    const v = controlsView({ ...COCKPIT, pedals: -0.4, throttle: [0.75, 0.5] }, true);
    expect(v.pedals).toBeCloseTo(-0.4, 9);
    expect(v.throttle).toEqual([0.75, 0.5]);
    expect(controlsView({ ...COCKPIT, trim: 0.25 }, true).trim).toBe(0.25);
    expect(controlsView({ ...COCKPIT, trim: 0.25 }, false).trim).toBeUndefined();
  });

  it('each indicator has its own text', () => {
    const c = controlsView({ ...COCKPIT, pedals: -0.4, throttle: [0.75, 0.5], trim: -0.3 }, true);
    expect(c.pedalsText).toBe('left 40 %');
    expect(c.throttleText).toBe('75 % · 50 %');
    expect(c.trimText).toBe('nose down 30 %');
    const centred = controlsView(COCKPIT, true);
    expect(centred.pedalsText).toBe('centred');
    expect(centred.throttleText).toBe('0 %');
    expect(centred.trimText).toBe('neutral');
    expect(controlsView(COCKPIT, false).trimText).toBeUndefined();
  });
});

describe('jet throttle', () => {
  it('reads MIL at the stop and the afterburner above it', () => {
    expect(controlsView({ ...COCKPIT, throttle: [0.8] }, false, 0.8).throttleText).toBe('MIL');
    expect(controlsView({ ...COCKPIT, throttle: [0.9] }, false, 0.8).throttleText).toBe('AB 50 %');
    expect(controlsView({ ...COCKPIT, throttle: [0.9] }, false).throttleText).toBe('90 %');
  });
});
