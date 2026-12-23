import type { InputReader } from '@usf/core';
import { describe, expect, it } from 'vitest';
import { INPUT_MAP } from '../input-map.js';
import { applyFilters, type CommandFilter, readCommands } from './commands.js';

function reader(
  axes: Readonly<Record<string, number>>,
  down: readonly string[] = [],
  pressed: readonly string[] = [],
): InputReader {
  return {
    isDown: (a) => down.includes(a),
    pressed: (a) => pressed.includes(a),
    released: () => false,
    axis: (a) => axes[a] ?? 0,
  };
}

describe('readCommands', () => {
  it('no input: everything zero or false', () => {
    const c = readCommands(reader({}));
    expect(c).toEqual({
      pitch: 0,
      roll: 0,
      pitchKeys: 0,
      rollKeys: 0,
      stickCenter: false,
      yaw: 0,
      yawKeys: 0,
      pedalsCenter: false,
      throttle: 0,
      throttleAbsolute: false,
      rpm: 0,
      engineStart: false,
      engineStop: false,
      magnetosToggle: false,
      flaps: 0,
      trim: 0,
      trimRoll: 0,
      trimYaw: 0,
      feather: [false, false],
      brakes: 0,
      gearToggle: false,
      airbrakeToggle: false,
      brakeChute: false,
      reset: false,
    });
  });

  it('maps the roll and yaw trims and one feathering button to each engine', () => {
    const c = readCommands(reader({ trimRoll: -1, trimYaw: 1 }, [], ['featherRight']));
    expect([c.trimRoll, c.trimYaw]).toEqual([-1, 1]);
    expect(c.feather).toEqual([false, true]);
  });

  it('maps axes and buttons', () => {
    const c = readCommands(
      reader(
        { pitch: 0.5, roll: -1, yaw: 0.25, throttle: 1, rpm: -1, trim: 1 },
        ['engineStart', 'brakes'],
        ['engineStop', 'magnetos', 'flapsDown', 'gear', 'reset'],
      ),
    );
    expect(c).toMatchObject({
      pitch: 0.5,
      roll: -1,
      yaw: 0.25,
      throttle: 1,
      rpm: -1,
      trim: 1,
      engineStart: true,
      brakes: 1,
      engineStop: true,
      magnetosToggle: true,
      flaps: 1,
      gearToggle: true,
      reset: true,
    });
    expect(readCommands(reader({}, [], ['flapsUp'])).flaps).toBe(-1);
  });

  it('the stick keys are a rate of their own, apart from the stick axes', () => {
    const c = readCommands(reader({ pitchKeys: -1, rollKeys: 1 }, [], ['stickCenter']));
    expect(c).toMatchObject({ pitch: 0, roll: 0, pitchKeys: -1, rollKeys: 1, stickCenter: true });
  });

  it('the pedal keys are a rate of their own, apart from the pedal axis', () => {
    const c = readCommands(reader({ yawKeys: 1, yaw: -0.5 }, [], ['pedalsCenter']));
    expect(c).toMatchObject({ yaw: -0.5, yawKeys: 1, pedalsCenter: true });
  });

  it('clamps axes to [−1, 1]', () => {
    expect(readCommands(reader({ pitch: 3 })).pitch).toBe(1);
  });
});

describe('applyFilters', () => {
  it('runs filters in order', () => {
    const half: CommandFilter = (c) => ({ ...c, roll: c.roll / 2 });
    const plus: CommandFilter = (c) => ({ ...c, roll: c.roll + 0.1 });
    const c = readCommands(reader({ roll: 1 }));
    expect(applyFilters(c, [half, plus], { status: { mode: 'flying' } }).roll).toBeCloseTo(0.6, 12);
  });
});

describe('INPUT_MAP', () => {
  it('binds no control to two actions', () => {
    const seen = new Map<string, string>();
    for (const [action, config] of Object.entries(INPUT_MAP.actions)) {
      for (const b of config.bindings) {
        const controls = 'control' in b ? [b.control] : [b.negative, b.positive];
        for (const control of controls) {
          expect(seen.get(control), `${control} in ${action}`).toBeUndefined();
          seen.set(control, action);
        }
      }
    }
  });

  it('has the flight actions and no placeholder movement', () => {
    for (const a of ['pitch', 'roll', 'yaw', 'throttle', 'rpm', 'engineStart', 'engineStop']) {
      expect(INPUT_MAP.actions[a]).toBeDefined();
    }
    for (const a of ['magnetos', 'flapsUp', 'flapsDown', 'trim', 'brakes', 'gear', 'reset']) {
      expect(INPUT_MAP.actions[a]).toBeDefined();
    }
    expect(INPUT_MAP.actions.moveX).toBeUndefined();
    expect(INPUT_MAP.actions.reset?.bindings).toEqual([{ control: 'keyboard/KeyR' }]);
  });
});
