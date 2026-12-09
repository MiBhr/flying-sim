import { describe, expect, it } from 'vitest';
import { loadAirframe } from '../airframes.test-helpers.js';
import { isa } from '../atmosphere.js';
import { type CockpitControls, initialCockpit } from '../cockpit.js';
import { createGear, type GearState } from './gear.js';
import type { SubsystemContext } from './subsystem.js';

const D7 = await loadAirframe('fokker_d7');
const LOS = await loadAirframe('pzl_los');
const DT = 1 / 60;

function ctx(cockpit: CockpitControls): SubsystemContext {
  return {
    cockpit,
    kinematics: {
      velocityBody: { x: 0, y: 0, z: -60 },
      omegaBody: { x: 0, y: 0, z: 0 },
      altitudeM: 500,
    },
    air: isa(500),
    airspeedMs: 60,
    outputs: {},
  };
}

describe('gear subsystem', () => {
  it('fixed gear stays down_locked whatever the lever', () => {
    const g = createGear(D7);
    const s = g.update(g.init(D7), ctx({ ...initialCockpit(D7, 'air'), gearLever: 'up' }), DT);
    expect(s).toEqual({ mode: 'down_locked', extension: 1 });
  });

  it('pzl_los: lever up → retracting → up_locked after retractTimeS; down → extending → down_locked', () => {
    const g = createGear(LOS);
    const up = ctx({ ...initialCockpit(LOS, 'air'), gearLever: 'up' });
    let s: GearState = g.init(LOS);
    expect(s.mode).toBe('down_locked');
    s = g.update(s, up, DT);
    expect(s.mode).toBe('retracting');
    const time = LOS.data.gear.retractTimeS ?? 0;
    let steps = 1;
    while (s.mode !== 'up_locked' && steps < 10000) {
      s = g.update(s, up, DT);
      steps++;
    }
    expect(Math.abs(steps * DT - time)).toBeLessThanOrEqual(DT + 1e-9);
    expect(s.extension).toBe(0);
    expect(g.outputs?.(s).gearExtension).toBe(0);
    const down = ctx({ ...initialCockpit(LOS, 'air'), gearLever: 'down' });
    s = g.update(s, down, DT);
    expect(s.mode).toBe('extending');
    for (let i = 0; i < time / DT + 2; i++) {
      s = g.update(s, down, DT);
    }
    expect(s).toEqual({ mode: 'down_locked', extension: 1 });
  });

  it('reversing mid-way keeps the extension continuous', () => {
    const g = createGear(LOS);
    let s = g.init(LOS);
    for (let i = 0; i < 60; i++) {
      s = g.update(s, ctx({ ...initialCockpit(LOS, 'air'), gearLever: 'up' }), DT);
    }
    const mid = s.extension;
    s = g.update(s, ctx({ ...initialCockpit(LOS, 'air'), gearLever: 'down' }), DT);
    expect(s.mode).toBe('extending');
    expect(s.extension).toBeGreaterThan(mid);
    expect(s.extension - mid).toBeLessThan(0.01);
  });
});
