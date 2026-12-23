import { quatFromAxisAngle } from '@usf/core';
import { describe, expect, it } from 'vitest';
import { loadAirframe } from '../../flight/airframes.test-helpers.js';
import { initialState } from '../../flight/model.js';
import { intakeShut } from './airframe-view.js';
import { instrumentPosition, throttleLeverRad } from './cockpit-view.js';
import { onQuad, type Quad } from './displays.js';
import { flightView, skyDirectionBody } from './flight-view.js';
import type { FsimInstrument } from './model.js';

const DEG = Math.PI / 180;
const jet = await loadAirframe('mig29');

describe('head-up display projection', () => {
  // a glass 0.2 m wide and high, 0.6 m ahead of the eye, its top leaning towards the nose
  const quad: Quad = {
    centre: { x: 0, y: 0, z: -0.6 },
    right: { x: 0.1, y: 0, z: 0 },
    top: { x: 0, y: 0.08, z: -0.06 },
  };
  const eye = { x: 0, y: 0, z: 0 };

  it('straight ahead is the middle; every direction lies where the eye sees it', () => {
    const middle = onQuad(quad, eye, { x: 0, y: 0, z: -1 });
    expect(middle?.x).toBeCloseTo(0, 12);
    expect(middle?.y).toBeCloseTo(0, 12);
    // a corner of the glass seen from the eye is the corner of the picture
    const corner = onQuad(quad, eye, { x: 0.1, y: 0.08, z: -0.66 });
    expect(corner?.x).toBeCloseTo(1, 12);
    expect(corner?.y).toBeCloseTo(1, 12);
  });

  it('nothing behind the pilot is drawn', () => {
    expect(onQuad(quad, eye, { x: 0, y: 0, z: 1 })).toBeUndefined();
  });

  it('in a climb of 10° the horizon lies 10° below the nose', () => {
    const pitch = quatFromAxisAngle({ x: 1, y: 0, z: 0 }, 10 * DEG);
    const d = skyDirectionBody(pitch, 0, 0);
    expect(Math.atan2(d.y, -d.z)).toBeCloseTo(-10 * DEG, 9);
  });
});

describe('flight view', () => {
  const state = initialState(jet, 'air');

  it('attitude from the pose: heading clockwise from north, right wing down positive', () => {
    const east = quatFromAxisAngle({ x: 0, y: 1, z: 0 }, -90 * DEG);
    expect(flightView(state, east).headingDeg).toBeCloseTo(90, 6);
    const right = quatFromAxisAngle({ x: 0, y: 0, z: 1 }, -30 * DEG);
    expect(flightView(state, right).rollDeg).toBeCloseTo(30, 6);
    const up = quatFromAxisAngle({ x: 1, y: 0, z: 0 }, 12 * DEG);
    expect(flightView(state, up).pitchDeg).toBeCloseTo(12, 6);
  });

  it('the flight path lies below the nose by the angle of attack', () => {
    const outputs = { ...state.outputs, tasMs: 200, alphaRad: 5 * DEG, betaRad: 0 };
    const { flightPathBody } = flightView({ ...state, outputs }, { x: 0, y: 0, z: 0, w: 1 });
    expect(Math.atan2(flightPathBody.y, -flightPathBody.z)).toBeCloseTo(-5 * DEG, 9);
  });

  it('full internal fuel is the published 3300 kg; both engines idle at the same speed', () => {
    const v = flightView(state, { x: 0, y: 0, z: 0, w: 1 });
    expect(v.fuelKg).toBe(3300);
    expect(v.rpmPercent).toHaveLength(2);
    expect(v.rpmPercent[0]).toBeCloseTo(v.rpmPercent[1] ?? Number.NaN, 9);
  });
});

describe('cockpit levers and instruments', () => {
  const instrument = (scale: FsimInstrument['scale'], wraps = false): FsimInstrument => ({
    node: 'Instr_Test',
    quantity: 'test',
    axis: 'Z',
    wraps,
    scale,
  });

  it('a needle follows the marks of its dial and stops at its ends', () => {
    const asi = instrument([
      { value: 0, angle_deg: 0 },
      { value: 100, angle_deg: -22 },
      { value: 400, angle_deg: -160 },
    ]);
    expect(instrumentPosition(asi, 250)).toBeCloseTo(-91 * DEG, 9);
    expect(instrumentPosition(asi, 900)).toBeCloseTo(-160 * DEG, 9);
  });

  it('a pointer that wraps goes round: 12 500 ft is a quarter past 10 000', () => {
    const altimeter = instrument(
      [
        { value: 0, angle_deg: 0 },
        { value: 10_000, angle_deg: -360 },
      ],
      true,
    );
    expect(instrumentPosition(altimeter, 12_500)).toBeCloseTo(-90 * DEG, 9);
    expect(instrumentPosition(altimeter, -2500)).toBeCloseTo(-270 * DEG, 9);
  });

  it('throttle: cut off with the master off, idle, full dry and full afterburner with it on', () => {
    expect(throttleLeverRad(0.5, false)).toBe(0);
    expect(throttleLeverRad(0, true)).toBeCloseTo(-6 * DEG, 12);
    expect(throttleLeverRad(0.8, true)).toBeCloseTo(-34 * DEG, 12);
    expect(throttleLeverRad(1, true)).toBeCloseTo(-48 * DEG, 12);
  });

  it('intakes: shut below 200 km/h with the engine running, open above and with it stopped', () => {
    expect(intakeShut(true, 20)).toBe(1);
    expect(intakeShut(true, 70)).toBe(0);
    expect(intakeShut(false, 0)).toBe(0);
  });
});
