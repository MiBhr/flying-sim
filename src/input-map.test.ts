import { describe, expect, it } from 'vitest';
import { INPUT_MAP } from './input-map.js';

describe('INPUT_MAP', () => {
  it('no control is bound to two actions', () => {
    const controls = Object.values(INPUT_MAP.actions).flatMap((a) =>
      a.bindings.flatMap((b) =>
        'control' in b ? [b.control] : [b.negative, b.positive].filter((c) => c !== undefined),
      ),
    );
    expect(controls.length).toBe(new Set(controls).size);
  });

  it('V toggles the force and moment vectors; H looks straight ahead', () => {
    expect(INPUT_MAP.actions.vectors?.bindings).toEqual([{ control: 'keyboard/KeyV' }]);
    expect(INPUT_MAP.actions.lookCenter?.bindings).toEqual([{ control: 'keyboard/KeyH' }]);
  });

  it('W/S and A/D move the stick by rate; Space centres it; the gamepad sticks stay direct', () => {
    expect(INPUT_MAP.actions.pitchKeys?.bindings).toEqual([
      { negative: 'keyboard/KeyW', positive: 'keyboard/KeyS' },
    ]);
    expect(INPUT_MAP.actions.rollKeys?.bindings).toEqual([
      { negative: 'keyboard/KeyA', positive: 'keyboard/KeyD' },
    ]);
    expect(INPUT_MAP.actions.stickCenter?.bindings).toEqual([{ control: 'keyboard/Space' }]);
    expect(INPUT_MAP.actions.pitch?.bindings).toEqual([
      { control: 'gamepad0/axis1', deadzone: 0.1 },
    ]);
    expect(INPUT_MAP.actions.roll?.bindings).toEqual([
      { control: 'gamepad0/axis0', deadzone: 0.1 },
    ]);
  });
});
