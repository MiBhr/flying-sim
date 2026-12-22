import { describe, expect, it } from 'vitest';
import type { SlenderBody } from '../airframe.js';
import { loadAirframe } from '../airframes.test-helpers.js';
import { slenderBodyForce } from './slender-body.js';

const jet = await loadAirframe('fa50');
const [forebody, strakes] = jet.slenderBodies as readonly [SlenderBody, SlenderBody];
const RHO = 1.225;
const V = 100;
const DEG = Math.PI / 180;
const at = (alpha: number, beta = 0) => ({
  x: V * Math.sin(beta),
  y: -V * Math.sin(alpha) * Math.cos(beta),
  z: -V * Math.cos(alpha) * Math.cos(beta),
});

describe('slender bodies', () => {
  it('no force straight ahead', () => {
    const f = slenderBodyForce(strakes, at(0), RHO);
    expect(Math.hypot(f.x, f.y, f.z)).toBeLessThan(1e-9);
  });

  it('strakes: potential and vortex lift after Polhamus', () => {
    const a = 20 * DEG;
    const { x, y, z } = slenderBodyForce(strakes, at(a), RHO);
    const q = 0.5 * RHO * V * V * strakes.areaM2;
    const normal = strakes.kp * Math.sin(a) * Math.cos(a) + strakes.kv * Math.sin(a) ** 2;
    expect(Math.hypot(x, y, z) / q).toBeCloseTo(normal, 1);
    expect(y).toBeGreaterThan(0);
  });

  it('the forebody pushes sideways in a sideslip, away from the wind; the strakes do not', () => {
    // moving to the right: the air pushes the nose to the left
    expect(slenderBodyForce(forebody, at(0, 10 * DEG), RHO).x).toBeLessThan(0);
    expect(slenderBodyForce(strakes, at(0, 10 * DEG), RHO).x).toBeCloseTo(0, 9);
  });
});
