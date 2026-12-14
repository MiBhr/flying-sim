import { describe, expect, it } from 'vitest';
import { loadAirframe } from '../airframes.test-helpers.js';
import type { Part, PartModel } from './parts.js';
import { designConditions, partStrengths, rootLoads, stallSpeedEstimate } from './strength.js';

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
        expect(s?.forceN).toBe(Number.POSITIVE_INFINITY);
        return;
      }
      expect(s?.forceN, p.id).toBeGreaterThan(0);
      expect(s?.momentNm, p.id).toBeGreaterThan(0);
      expect(Number.isFinite(s?.forceN), p.id).toBe(true);
      // a leg is checked on its force alone
      expect(Number.isFinite(s?.momentNm), p.id).toBe(p.kind !== 'leg');
    });
  });

  it('every part holds 1.5 × each design condition', () => {
    for (const c of designConditions(airframe)) {
      c.roots.forEach((r, i) => {
        const s = strengths[i];
        const f = Math.hypot(r.forceN.x, r.forceN.y, r.forceN.z);
        const mo = Math.hypot(r.momentNm.x, r.momentNm.y, r.momentNm.z);
        expect(f * 1.5, `${c.name} ${m.parts[i]?.id}`).toBeLessThanOrEqual(
          (s?.forceN ?? 0) * 1.000001,
        );
        expect(mo * 1.5, `${c.name} ${m.parts[i]?.id}`).toBeLessThanOrEqual(
          (s?.momentNm ?? 0) * 1.000001,
        );
      });
    }
  });

  it('the propeller holds its own weight at the limit load factor', () => {
    const n = airframe.data.structure?.limitLoadFactor ?? 0;
    m.parts.forEach((p, i) => {
      if (p.kind === 'prop') {
        expect(strengths[i]?.forceN).toBeGreaterThan(p.massKg * G * n);
      }
    });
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
      const mo = r === undefined ? 0 : Math.hypot(r.momentNm.x, r.momentNm.y, r.momentNm.z);
      expect(mo).toBeLessThan(strengths[i]?.momentNm ?? 0);
      expect(mo * 1.5 * 1.05).toBeGreaterThan(strengths[i]?.momentNm ?? 0);
    }
  });
});
