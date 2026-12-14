// What the HUD says about the damage (damage model spec §8).

import { describe, expect, it } from 'vitest';
import { loadAirframe } from '../flight/airframes.test-helpers.js';
import { NO_DAMAGE } from '../flight/state.js';
import { damageView, partLabel } from './damage-view.js';

describe('partLabel', () => {
  it('fokker_d7: plain names for the parts', async () => {
    const parts = (await loadAirframe('fokker_d7')).parts?.parts ?? [];
    const label = (id: string) => partLabel(id, parts);
    expect(label('Wing_Upper_L')).toBe('upper wing L');
    expect(label('Wing_Lower_R')).toBe('lower wing R');
    expect(label('StabH')).toBe('tailplane');
    expect(label('StabV')).toBe('fin');
    expect(label('Prop_1')).toBe('propeller 1');
    expect(label('Nose')).toBe('engine mount');
    expect(label('Gear')).toBe('undercarriage');
    expect(label('Leg_0')).toBe('gear L');
    expect(label('Leg_1')).toBe('gear R');
    expect(label('Leg_2')).toBe('tail gear');
  });

  it('pzl_los: sides on wings, nacelles, fins and undercarriages', async () => {
    const parts = (await loadAirframe('pzl_los')).parts?.parts ?? [];
    const label = (id: string) => partLabel(id, parts);
    expect(label('Wing_L')).toBe('wing L');
    expect(label('Nacelle_R')).toBe('nacelle R');
    expect(label('StabV_L')).toBe('fin L');
    expect(label('Gear_R')).toBe('undercarriage R');
    expect(label('Prop_2')).toBe('propeller 2');
  });
});

describe('damageView', () => {
  it('nothing lost, nothing loaded: empty', async () => {
    const parts = (await loadAirframe('fokker_d7')).parts?.parts ?? [];
    expect(damageView(NO_DAMAGE, parts)).toEqual({ lost: '', nearest: [] });
  });

  it('lists the lost parts in the order they broke and the most loaded ones in percent', async () => {
    const parts = (await loadAirframe('fokker_d7')).parts?.parts ?? [];
    const view = damageView(
      {
        ...NO_DAMAGE,
        broken: ['Wing_Upper_L', 'Nose', 'Prop_1'],
        loadShare: [
          { id: 'Wing_Upper_R', share: 0.874 },
          { id: 'StabH', share: 0.42 },
        ],
      },
      parts,
    );
    expect(view.lost).toBe('upper wing L, engine mount, propeller 1');
    expect(view.nearest).toEqual([
      { label: 'upper wing R', percent: 87 },
      { label: 'tailplane', percent: 42 },
    ]);
  });
});
