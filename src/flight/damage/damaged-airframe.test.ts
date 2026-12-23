import { describe, expect, it } from 'vitest';
import { loadAirframe } from '../airframes.test-helpers.js';
import { hullSkipSet } from '../elements/hull-contact.js';
import { breaksThisStep, descendants } from './break.js';
import { damagedAirframe } from './damaged-airframe.js';
import type { PartModel } from './parts.js';

const D7 = await loadAirframe('fokker_d7');
const ZERO = { x: 0, y: 0, z: 0 };

function model(m: PartModel | undefined): PartModel {
  if (m === undefined) {
    throw new Error('no part model');
  }
  return m;
}

describe('descendants', () => {
  it('the nose carries the propeller; the gear its main legs', () => {
    const m = model(D7.parts);
    expect(descendants(m, 'Nose')).toEqual(['Prop_1']);
    expect([...descendants(m, 'Gear')].sort()).toEqual(['Leg_0', 'Leg_1']);
    expect(descendants(m, 'Wing_Upper_L')).toEqual([]);
  });
});

describe('breaksThisStep', () => {
  const m = model(D7.parts);
  const each = { x: 100, y: 100, z: 100 };
  const strengths = m.parts.map(() => ({ forceN: each, momentNm: each }));
  const at = (ids: readonly string[]) =>
    m.parts.map((p) => ({
      forceN: ids.includes(p.id) ? { x: 0, y: 200, z: 0 } : ZERO,
      momentNm: ZERO,
    }));

  it('a part over its strength breaks', () => {
    expect(breaksThisStep(m, strengths, at(['Wing_Upper_L']), new Set())).toEqual(['Wing_Upper_L']);
  });

  it('breaking a parent takes its children once, parents first', () => {
    expect(breaksThisStep(m, strengths, at(['Nose', 'Prop_1']), new Set())).toEqual([
      'Nose',
      'Prop_1',
    ]);
    expect(breaksThisStep(m, strengths, at(['Nose']), new Set())).toEqual(['Nose', 'Prop_1']);
  });

  it('only the part furthest past its strength breaks in a step', () => {
    const roots = m.parts.map((p) => ({
      forceN: { x: 0, y: p.id === 'Gear' ? 300 : p.id === 'Nose' ? 150 : 0, z: 0 },
      momentNm: ZERO,
    }));
    expect(breaksThisStep(m, strengths, roots, new Set())).toEqual(['Gear', 'Leg_0', 'Leg_1']);
  });

  it('a broken part does not break again', () => {
    expect(breaksThisStep(m, strengths, at(['Wing_Upper_L']), new Set(['Wing_Upper_L']))).toEqual(
      [],
    );
  });

  it('a moment over the strength breaks too; the root never does', () => {
    const roots = m.parts.map((p) => ({
      forceN: ZERO,
      momentNm: p.id === 'StabV' || p.id === 'Fuselage' ? { x: 1e9, y: 0, z: 0 } : ZERO,
    }));
    const inf = Number.POSITIVE_INFINITY;
    const never = { x: inf, y: inf, z: inf };
    const s = m.parts.map((p) =>
      p.kind === 'root' ? { forceN: never, momentNm: never } : { forceN: each, momentNm: each },
    );
    expect(breaksThisStep(m, s, roots, new Set())).toEqual(['StabV']);
  });
});

describe('damagedAirframe', () => {
  const m = model(D7.parts);
  const wing = m.parts.find((p) => p.id === 'Wing_Upper_L');
  const d = damagedAirframe(D7, new Set(['Wing_Upper_L']));

  it('loses the part mass and its strips', () => {
    expect(d.airframe.massKg).toBeCloseTo(D7.massKg - (wing?.massKg ?? 0), 6);
    expect(d.airframe.strips.some((s) => s.surface === 'Wing_Upper_L')).toBe(false);
    expect(d.airframe.strips.length).toBe(D7.strips.length - 4);
    expect(d.airframe.parts?.broken.has('Wing_Upper_L')).toBe(true);
  });

  it('moves the centre of mass to the right and shifts every point by it', () => {
    expect(d.cgShiftBody.x).toBeGreaterThan(0);
    const before = D7.strips.find((s) => s.surface === 'Wing_Upper_R');
    const after = d.airframe.strips.find((s) => s.surface === 'Wing_Upper_R');
    expect(after?.point.x).toBeCloseTo((before?.point.x ?? 0) - d.cgShiftBody.x, 9);
    expect(after?.point.y).toBeCloseTo((before?.point.y ?? 0) - d.cgShiftBody.y, 9);
    const eye = D7.nodes.get('Pt_Eye');
    expect(d.airframe.nodes.get('Pt_Eye')?.x).toBeCloseTo((eye?.x ?? 0) - d.cgShiftBody.x, 9);
  });

  it('keeps a positive inertia and indexes its ownership afresh', () => {
    const I = d.airframe.inertiaBody;
    expect(I[0]).toBeGreaterThan(0);
    expect(I[4]).toBeGreaterThan(0);
    expect(I[8]).toBeGreaterThan(0);
    const dm = model(d.airframe.parts);
    expect(dm.stripPart).toHaveLength(d.airframe.strips.length);
    expect(dm.hullPart).toHaveLength(d.airframe.hull.length);
    expect(dm.hullPart.every((i) => m.parts[i]?.id !== 'Wing_Upper_L')).toBe(true);
  });

  it('breaking the nose takes the propeller and stops engine 1', () => {
    const n = damagedAirframe(D7, new Set(['Nose', 'Prop_1']));
    expect(n.airframe.engines[0]?.broken).toBe(true);
    expect(n.airframe.massKg).toBeLessThan(D7.massKg - 300);
  });

  it('a broken leg stays in place, marked, and its wheel hull points are no longer skipped', () => {
    const g = damagedAirframe(D7, new Set(['Leg_0']));
    expect(g.airframe.legs[0]?.broken).toBe(true);
    expect(g.airframe.legs).toHaveLength(D7.legs.length);
    expect(hullSkipSet(g.airframe).size).toBeLessThan(hullSkipSet(D7).size);
  });

  it('memoises per set of broken parts', () => {
    expect(damagedAirframe(D7, new Set(['Wing_Upper_L']))).toBe(d);
    expect(damagedAirframe(D7, new Set())).toEqual({ airframe: D7, cgShiftBody: ZERO });
  });
});
