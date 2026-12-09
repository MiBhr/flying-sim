import { describe, expect, it } from 'vitest';
import {
  inSlipstream,
  propellerCoefficients,
  propellerForces,
  SWIRL_FACTOR,
  slipstreamVelocity,
  swirlVelocity,
} from './propeller.js';

describe('propellerCoefficients', () => {
  it.each([0.6, 0.8, 1.0])(
    'P/D %s: efficiency ≤ 0.9, peak in [0.75, 0.88], ct ≤ 0 past zero thrust',
    (pd) => {
      let peak = 0;
      let zeroThrustJ = Number.POSITIVE_INFINITY;
      for (let j = 0.05; j <= 2.5; j += 0.01) {
        const { ct, cp } = propellerCoefficients(j, pd);
        if (ct > 0 && cp > 0) {
          const eta = (ct * j) / cp;
          expect(eta).toBeLessThanOrEqual(0.9);
          peak = Math.max(peak, eta);
        }
        if (ct <= 0 && zeroThrustJ === Number.POSITIVE_INFINITY) {
          zeroThrustJ = j;
        }
        if (j >= zeroThrustJ) {
          expect(ct).toBeLessThanOrEqual(1e-9);
        }
      }
      expect(peak).toBeGreaterThanOrEqual(0.75);
      expect(peak).toBeLessThanOrEqual(0.88);
      expect(zeroThrustJ).toBeLessThan(2.5);
    },
  );

  it('more blades absorb more power', () => {
    expect(propellerCoefficients(0.3, 0.8, 3).cp).toBeGreaterThan(
      propellerCoefficients(0.3, 0.8, 2).cp,
    );
  });
});

describe('propellerForces', () => {
  it('at rest: no thrust, no torque', () => {
    const f = propellerForces(0, 0, 1.225, 2.8, 2.2, 2);
    expect(f.thrustN).toBe(0);
    expect(f.torqueNm).toBe(0);
  });

  it('stopped propeller in an airflow: drag and a torque that turns it (windmilling)', () => {
    const f = propellerForces(50, 0, 1.225, 2.8, 2.2, 2);
    expect(f.thrustN).toBeLessThan(0);
    expect(f.torqueNm).toBeLessThan(0);
    expect(Number.isFinite(f.thrustN) && Number.isFinite(f.torqueNm)).toBe(true);
  });
});

describe('slipstream', () => {
  it('velocity increment √(V² + 2T/(ρA)) − V', () => {
    expect(slipstreamVelocity(2000, 1.225, 6, 40)).toBeCloseTo(
      Math.sqrt(1600 + 4000 / 7.35) - 40,
      9,
    );
    expect(slipstreamVelocity(-100, 1.225, 6, 40)).toBe(0);
  });

  it('a point behind the disc within the radius is in the slipstream', () => {
    const dir = { x: 0, y: 0, z: -1 };
    const at = { x: 0, y: 0, z: -2 };
    expect(inSlipstream({ x: 0.5, y: 0, z: 1 }, at, dir, 1.4)).toBe(true);
    expect(inSlipstream({ x: 2, y: 0, z: 1 }, at, dir, 1.4)).toBe(false);
    expect(inSlipstream({ x: 0, y: 0, z: -3 }, at, dir, 1.4)).toBe(false);
  });
});

describe('slipstream swirl', () => {
  const e = {
    thrustPoint: { x: 0, y: 0, z: -1.5 },
    spinAxis: { x: 0, y: 0, z: 1 },
    spin: -1 as const,
    diameterM: 2.8,
  };

  it('right-hand propeller (clockwise from the cockpit): above the shaft the air turns right, solid-body Ω = 2Q/(ṁR²)', () => {
    // Q 800 N·m, ρ 1.225, disc velocity 20 m/s: ṁ = 1.225·π·1.4²·20
    const mdot = 1.225 * Math.PI * 1.4 * 1.4 * 20;
    const omega = (2 * 800) / (mdot * 1.4 * 1.4);
    const u = swirlVelocity(e.thrustPoint, e.spinAxis, e.spin, e.diameterM, 800, mdot, {
      x: 0,
      y: 0.7,
      z: 5,
    });
    expect(u.x).toBeCloseTo(SWIRL_FACTOR * omega * 0.7, 6);
    expect(Math.abs(u.y)).toBeLessThan(1e-12);
    expect(Math.abs(u.z)).toBeLessThan(1e-12);
  });

  it('no torque or no mass flow: no swirl', () => {
    expect(
      swirlVelocity(e.thrustPoint, e.spinAxis, e.spin, e.diameterM, 0, 50, { x: 0, y: 0.7, z: 5 }),
    ).toEqual({ x: 0, y: 0, z: 0 });
    expect(
      swirlVelocity(e.thrustPoint, e.spinAxis, e.spin, e.diameterM, 800, 0, { x: 0, y: 0.7, z: 5 }),
    ).toEqual({ x: 0, y: 0, z: 0 });
  });
});
