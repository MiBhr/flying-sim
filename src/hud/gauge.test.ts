import { describe, expect, it } from 'vitest';
import { pedalNeedleDeg, polar, throttleNeedleDeg, ticks, trimMarkerDeg } from './gauge.js';

describe('dial geometry (degrees clockwise from 12 o’clock)', () => {
  it('polar: 0° straight up, 90° to the right', () => {
    const up = polar(50, 10, 0);
    expect(up.x).toBeCloseTo(50, 9);
    expect(up.y).toBeCloseTo(40, 9);
    const right = polar(50, 10, 90);
    expect(right.x).toBeCloseTo(60, 9);
    expect(right.y).toBeCloseTo(50, 9);
  });

  it('throttle: closed at 7:30, half up, open at 4:30, like a rev counter', () => {
    expect(throttleNeedleDeg(0)).toBe(-135);
    expect(throttleNeedleDeg(0.5)).toBe(0);
    expect(throttleNeedleDeg(1)).toBe(135);
    expect(throttleNeedleDeg(1.4)).toBe(135);
  });

  it('pedals: centred up, the right pedal forward swings the needle right', () => {
    expect(pedalNeedleDeg(0)).toBe(0);
    expect(pedalNeedleDeg(1)).toBe(60);
    expect(pedalNeedleDeg(-0.5)).toBe(-30);
    expect(pedalNeedleDeg(-3)).toBe(-60);
  });

  it('trim: neutral at 3 o’clock, nose up above it', () => {
    expect(trimMarkerDeg(0)).toBe(90);
    expect(trimMarkerDeg(1)).toBe(40);
    expect(trimMarkerDeg(-1)).toBe(140);
  });

  it('ticks: evenly from one end to the other, both ends included', () => {
    expect(ticks(-135, 135, 4)).toEqual([-135, -67.5, 0, 67.5, 135]);
  });
});
