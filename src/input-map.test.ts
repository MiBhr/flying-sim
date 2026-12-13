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
});
