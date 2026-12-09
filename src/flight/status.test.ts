import { describe, expect, it } from 'vitest';
import { flightData } from './airframes.test-helpers.js';
import type { Contact } from './model.js';
import { nextStatus } from './status.js';

const DATA = flightData('fokker_d7');
const gear = (normalSpeedMs: number, extra: Partial<Contact> = {}): Contact => ({
  kind: 'gear',
  index: 0,
  normalSpeedMs,
  ...extra,
});
const hull = (normalSpeedMs: number): Contact => ({ kind: 'hull', index: 7, normalSpeedMs });

describe('nextStatus', () => {
  const flying = { mode: 'flying' } as const;

  it('no contact: flying', () => {
    expect(nextStatus({ mode: 'on_ground' }, [], 'down_locked', DATA)).toEqual({ mode: 'flying' });
  });

  it('gear touchdown at 1.5 m/s: on_ground', () => {
    expect(nextStatus(flying, [gear(-1.5)], 'down_locked', DATA)).toEqual({ mode: 'on_ground' });
  });

  it('gear touchdown at 4 m/s: hard landing', () => {
    expect(nextStatus(flying, [gear(-4)], 'down_locked', DATA)).toEqual({
      mode: 'crashed',
      reason: 'hard_landing',
    });
  });

  it('hull contact at 2.5 m/s: airframe impact', () => {
    expect(nextStatus(flying, [hull(-2.5)], 'down_locked', DATA)).toEqual({
      mode: 'crashed',
      reason: 'airframe_impact',
    });
  });

  it('bottomed at more than twice the static load: gear overload', () => {
    expect(
      nextStatus(flying, [gear(-1, { bottomed: true, overload: 2.5 })], 'down_locked', DATA),
    ).toEqual({ mode: 'crashed', reason: 'gear_overload' });
  });

  it('ground contact with the gear not down and locked: gear-up landing', () => {
    expect(nextStatus(flying, [hull(-0.5)], 'up_locked', DATA)).toEqual({
      mode: 'crashed',
      reason: 'gear_up_landing',
    });
  });

  it('crashed is sticky', () => {
    const crashed = { mode: 'crashed', reason: 'hard_landing' } as const;
    expect(nextStatus(crashed, [], 'down_locked', DATA)).toBe(crashed);
    expect(nextStatus(crashed, [gear(-0.1)], 'down_locked', DATA)).toBe(crashed);
  });

  it('thresholds come from the flight data when given', () => {
    const soft = { ...DATA, crash: { gearSinkMs: 1 } };
    expect(nextStatus(flying, [gear(-1.5)], 'down_locked', soft).mode).toBe('crashed');
  });
});
