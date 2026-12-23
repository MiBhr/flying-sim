import { describe, expect, it } from 'vitest';
import { loadAirframe } from '../airframes.test-helpers.js';
import { vec3Length } from '../math.js';
import type { Part, PartModel } from './parts.js';
import {
  designConditions,
  partStrengths,
  rootLoads,
  stallSpeedEstimate,
  strengthShare,
} from './strength.js';

const G = 9.80665;
const ZERO = { x: 0, y: 0, z: 0 };

function model(m: PartModel | undefined): PartModel {
  if (m === undefined) {
    throw new Error('no part model');
  }
  return m;
}

const D7 = await loadAirframe('fokker_d7');
const LOS = await loadAirframe('pzl_los');
const B2 = await loadAirframe('albatros_b2');

describe('rootLoads (Newton per subtree)', () => {
  it('a part with no external load at rest in 1 g carries its weight upward', () => {
    const m = model(D7.parts);
    const ext = m.parts.map(() => ({ forceBodyN: ZERO, torqueBodyNm: ZERO }));
    const roots = rootLoads(m, ext, {
      specificForceBody: { x: 0, y: G, z: 0 },
      alphaBody: ZERO,
      omegaBody: ZERO,
    });
    const i = m.parts.findIndex((p) => p.id === 'StabV');
    const fin = m.parts[i] as Part;
    expect(roots[i]?.forceN.y).toBeCloseTo(fin.massKg * G, 6);
    expect(Math.abs(roots[i]?.forceN.x ?? 1)).toBeLessThan(1e-9);
  });

  it('a parent carries its children: the nose carries the propeller', () => {
    const m = model(D7.parts);
    const ext = m.parts.map(() => ({ forceBodyN: ZERO, torqueBodyNm: ZERO }));
    const roots = rootLoads(m, ext, {
      specificForceBody: { x: 0, y: G, z: 0 },
      alphaBody: ZERO,
      omegaBody: ZERO,
    });
    const nose = m.parts.findIndex((p) => p.id === 'Nose');
    const prop = m.parts.findIndex((p) => p.id === 'Prop_1');
    const mass = (m.parts[nose]?.massKg ?? 0) + (m.parts[prop]?.massKg ?? 0);
    expect(roots[nose]?.forceN.y).toBeCloseTo(mass * G, 6);
  });

  it('a blade strike loads the propeller root only: the nose does not carry it', () => {
    const m = model(D7.parts);
    const nose = m.parts.findIndex((p) => p.id === 'Nose');
    const prop = m.parts.findIndex((p) => p.id === 'Prop_1');
    const strike = { forceBodyN: { x: 50000, y: 0, z: 0 }, torqueBodyNm: { x: 0, y: 0, z: 20000 } };
    const none = m.parts.map(() => ({ forceBodyN: ZERO, torqueBodyNm: ZERO }));
    const struck = none.map((l, i) => (i === prop ? { ...l, rootOnly: strike } : l));
    const motion = { specificForceBody: { x: 0, y: G, z: 0 }, alphaBody: ZERO, omegaBody: ZERO };
    const before = rootLoads(m, none, motion);
    const after = rootLoads(m, struck, motion);
    expect(after[nose]).toEqual(before[nose]);
    expect(after[prop]?.forceN.x).toBeCloseTo((before[prop]?.forceN.x ?? 0) - 50000, 6);
  });
});

describe.each([
  ['fokker_d7', D7],
  ['pzl_los', LOS],
] as const)('partStrengths of %s', (_id, airframe) => {
  const m = model(airframe.parts);
  const strengths = partStrengths(airframe);

  it('every part but the fuselage has a finite, positive strength', () => {
    m.parts.forEach((p, i) => {
      const s = strengths[i];
      if (p.kind === 'root') {
        expect(s?.forceN.y).toBe(Number.POSITIVE_INFINITY);
        return;
      }
      for (const axis of ['x', 'y', 'z'] as const) {
        expect(s?.forceN[axis], p.id).toBeGreaterThan(0);
        expect(s?.momentNm[axis], p.id).toBeGreaterThan(0);
        expect(Number.isFinite(s?.forceN[axis]), p.id).toBe(true);
        // a leg is checked on its force alone
        expect(Number.isFinite(s?.momentNm[axis]), p.id).toBe(p.kind !== 'leg');
      }
    });
  });

  it('every part holds 1.5 × each design condition', () => {
    for (const c of designConditions(airframe)) {
      c.roots.forEach((r, i) => {
        const s = strengths[i];
        const share = s === undefined ? 1 : strengthShare(r, s);
        expect(share * 1.5, `${c.name} ${m.parts[i]?.id}`).toBeLessThanOrEqual(1.000001);
      });
    }
  });

  it('the propeller holds its own weight at the limit load factor', () => {
    const n = airframe.data.structure?.limitLoadFactor ?? 0;
    m.parts.forEach((p, i) => {
      if (p.kind === 'prop') {
        expect(strengths[i]?.forceN.y).toBeGreaterThan(p.massKg * G * n);
      }
    });
  });
});

describe('strength has a direction', () => {
  it.each([
    ['albatros_b2', B2],
    ['fokker_d7', D7],
    ['pzl_los', LOS],
  ] as const)('%s is also designed for a three-point landing, its nose up', (_, airframe) => {
    const m = model(airframe.parts);
    const gear = m.parts.findIndex((p) => p.kind === 'gear');
    const names = designConditions(airframe).map((c) => c.name);
    expect(names).toContain('landing_three_point');
    // the ground pushes along the vertical, which leans forward in a body with its nose up
    const c = designConditions(airframe).find((d) => d.name === 'landing_three_point');
    const f = c?.roots[gear]?.forceN ?? ZERO;
    expect(f.z / f.y).toBeCloseTo(-Math.tan(airframe.groundPitchRad), 1);
  });

  it.each([
    ['Nose', 'albatros_b2', B2],
    ['Nacelle_R', 'pzl_los', LOS],
  ] as const)('a hard landing sizes the %s of %s upward, not for a blow from ahead', (...row) => {
    const [id, , airframe] = row;
    const i = model(airframe.parts).parts.findIndex((p) => p.id === id);
    const s = partStrengths(airframe)[i];
    expect(s?.forceN.z).toBeLessThan(0.6 * (s?.forceN.y ?? 0));
  });

  it('along its main axis a mount holds its whole design load, drag and side included', () => {
    for (const airframe of [B2, D7, LOS]) {
      model(airframe.parts).parts.forEach((p, i) => {
        if (p.kind !== 'nose' && p.kind !== 'gear') {
          return;
        }
        const largest = Math.max(
          ...designConditions(airframe).map((c) => vec3Length(c.roots[i]?.forceN ?? ZERO)),
        );
        const f = partStrengths(airframe)[i]?.forceN ?? ZERO;
        expect(Math.max(f.x, f.y, f.z) / (1.5 * largest)).toBeCloseTo(1, 9);
      });
    }
  });

  it('the share is the worst axis; surfaces, propellers and legs have no weak direction', () => {
    const s = { forceN: { x: 10, y: 100, z: 20 }, momentNm: { x: 5, y: 5, z: 5 } };
    const load = { forceN: { x: 0, y: 30, z: 30 }, momentNm: { x: 0, y: -4, z: 0 } };
    expect(strengthShare(load, s)).toBeCloseTo(1.5, 9);
    for (const airframe of [D7, LOS]) {
      model(airframe.parts).parts.forEach((p, i) => {
        if (!['root', 'nose', 'gear'].includes(p.kind)) {
          const turned = partStrengths(airframe)[i];
          const f = turned?.forceN.x ?? 0;
          expect(turned?.forceN).toEqual({ x: f, y: f, z: f });
          expect(turned?.isotropic).toBe(true);
        }
      });
    }
  });
});

describe('stallSpeedEstimate', () => {
  it('is near the trim solver stall of each aircraft (D.VII 20.6, Łoś 39.3 m/s)', () => {
    expect(stallSpeedEstimate(D7)).toBeGreaterThan(17);
    expect(stallSpeedEstimate(D7)).toBeLessThan(25);
    expect(stallSpeedEstimate(LOS)).toBeGreaterThan(33);
    expect(stallSpeedEstimate(LOS)).toBeLessThan(45);
  });
});

describe('the D.VII wings are sized by the manoeuvre', () => {
  const m = model(D7.parts);
  const strengths = partStrengths(D7);
  const manoeuvre = designConditions(D7).find((c) => c.name === 'manoeuvre');

  it('the manoeuvre condition exists (level trim × n_limit)', () => {
    expect(manoeuvre).toBeDefined();
  });

  it('the upper wing root moment breaks between n_limit and 1.05 × n_ult', () => {
    for (const id of ['Wing_Upper_R', 'Wing_Upper_L']) {
      const i = m.parts.findIndex((p) => p.id === id);
      const r = manoeuvre?.roots[i];
      const mo = Math.abs(r?.momentNm.z ?? 0);
      expect(mo).toBeLessThan(strengths[i]?.momentNm.z ?? 0);
      expect(mo * 1.5 * 1.05).toBeGreaterThan(strengths[i]?.momentNm.z ?? 0);
    }
  });
});
