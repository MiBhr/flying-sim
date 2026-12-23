import { describe, expect, it } from 'vitest';
import { flightData, loadAirframe, loadFiles } from '../airframes.test-helpers.js';
import { buildAirframe } from '../build.js';
import type { PartModel } from './parts.js';

function partsOf(model: PartModel | undefined): PartModel {
  if (model === undefined) {
    throw new Error('no part model');
  }
  return model;
}

describe('buildParts (D.VII)', async () => {
  const airframe = await loadAirframe('fokker_d7');
  const model = partsOf(airframe.parts);
  const byId = new Map(model.parts.map((p) => [p.id, p]));

  it('has 9 primitive parts, one propeller and one part per leg', () => {
    expect(model.parts).toHaveLength(9 + 1 + airframe.legs.length);
    expect(byId.get('Fuselage')?.kind).toBe('root');
    expect(byId.get('Prop_1')?.kind).toBe('prop');
    expect(byId.get('Leg_0')?.kind).toBe('leg');
  });

  it('splits the whole mass among the parts', () => {
    const sum = model.parts.reduce((s, p) => s + p.massKg, 0);
    expect(Math.abs(sum - airframe.massKg) / airframe.massKg).toBeLessThan(0.005);
    for (const p of model.parts) {
      expect(p.massKg, p.id).toBeGreaterThan(0);
    }
  });

  it('gives each wing panel its own strips', () => {
    airframe.strips.forEach((s, i) => {
      if (s.surface === 'Wing_Upper_L') {
        expect(model.parts[model.stripPart[i] ?? -1]?.id).toBe('Wing_Upper_L');
      }
      if (s.surface.startsWith('Stab_H')) {
        expect(model.parts[model.stripPart[i] ?? -1]?.id).toBe('StabH');
      }
    });
  });

  it('owns every hull point, body element, engine and leg', () => {
    expect(model.hullPart).toHaveLength(airframe.hull.length);
    expect(model.hullPart.every((i) => i >= 0 && i < model.parts.length)).toBe(true);
    expect(model.bodyPart).toHaveLength(airframe.bodies.length);
    expect(model.enginePart.map((i) => model.parts[i]?.id)).toEqual(['Nose']);
    expect(model.legPart.map((i) => model.parts[i]?.kind)).toEqual(airframe.legs.map(() => 'leg'));
  });

  it('hangs the propeller on the nose and the wing panels on the fuselage', () => {
    const prop = byId.get('Prop_1');
    expect(prop?.parent).toBe('Nose');
    expect(prop?.massKg).toBeGreaterThan(14);
    expect(prop?.massKg).toBeLessThan(16);
    expect(byId.get('Wing_Upper_R')?.parent).toBe('Fuselage');
    expect(byId.get('Fuselage')?.parent).toBeUndefined();
  });

  it('attaches a wing panel at its root rib', () => {
    expect(byId.get('Wing_Upper_R')?.attach.x).toBeCloseTo(0, 1);
    expect(byId.get('Wing_Upper_L')?.attach.x).toBeCloseTo(0, 1);
  });

  it('attaches the fin at its root in the tail, not up by its middle', () => {
    // the capsule round the fuselage is as thick at the tail as at the cockpit
    const fin = byId.get('StabV');
    expect((fin?.cg.y ?? 0) - (fin?.attach.y ?? 0)).toBeGreaterThan(0.25);
  });

  it('gives the upper wing panels the upper wing mass, split by area', () => {
    expect(byId.get('Wing_Upper_R')?.massKg).toBeCloseTo(27.5, 0);
    expect(byId.get('Wing_Lower_L')?.massKg).toBeCloseTo(15, 0);
  });
});

describe('buildParts (Łoś)', async () => {
  const airframe = await loadAirframe('pzl_los');
  const model = partsOf(airframe.parts);
  const byId = new Map(model.parts.map((p) => [p.id, p]));

  it('hangs each propeller on a nacelle and each nacelle on its wing', () => {
    expect(byId.get('Prop_1')?.parent).toMatch(/^Nacelle_/);
    expect(byId.get('Prop_2')?.parent).toMatch(/^Nacelle_/);
    expect(byId.get('Nacelle_R')?.parent).toBe('Wing_R');
    expect(byId.get('Nacelle_L')?.parent).toBe('Wing_L');
    // the fins stand on the ends of the tailplane, two metres from the fuselage
    expect(byId.get('StabV_R')?.parent).toBe('StabH');
    expect(byId.get('StabV_L')?.parent).toBe('StabH');
  });

  it('gives each wing half of the wing mass', () => {
    const w = byId.get('Wing_R')?.massKg ?? 0;
    expect(Math.abs(w - 625) / 625).toBeLessThan(0.05);
  });

  it('mounts each engine on its nacelle', () => {
    expect(model.enginePart.map((i) => model.parts[i]?.kind)).toEqual(['nose', 'nose']);
  });
});

describe('buildParts without part primitives', () => {
  it('has no part model', async () => {
    const files = await loadFiles('fokker_d7');
    const airframe = buildAirframe({ ...files, primitives: [] }, flightData('fokker_d7'));
    expect(airframe.parts).toBeUndefined();
  });
});
