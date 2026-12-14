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

  it('a fast touchdown the gear takes (below its ultimate load): on_ground, no crash', () => {
    expect(nextStatus(flying, [gear(-4, { overload: 0.9 })], 'down_locked', DATA)).toEqual({
      mode: 'on_ground',
    });
  });

  it('hull contact at 2.5 m/s: airframe impact', () => {
    expect(nextStatus(flying, [hull(-2.5)], 'down_locked', DATA)).toEqual({
      mode: 'crashed',
      reason: 'airframe_impact',
    });
  });

  it('a leg loaded past its ultimate load: gear overload', () => {
    expect(nextStatus(flying, [gear(-1, { overload: 1.05 })], 'down_locked', DATA)).toEqual({
      mode: 'crashed',
      reason: 'gear_overload',
    });
  });

  it('ground contact with the gear not down and locked: gear-up landing', () => {
    expect(nextStatus(flying, [hull(-0.5)], 'up_locked', DATA)).toEqual({
      mode: 'crashed',
      reason: 'gear_up_landing',
    });
  });

  it('crashed is sticky', () => {
    const crashed = { mode: 'crashed', reason: 'gear_overload' } as const;
    expect(nextStatus(crashed, [], 'down_locked', DATA)).toBe(crashed);
    expect(nextStatus(crashed, [gear(-0.1)], 'down_locked', DATA)).toBe(crashed);
  });

  it('the airframe impact threshold comes from the flight data when given', () => {
    const soft = { ...DATA, crash: { airframeImpactMs: 1 } };
    expect(nextStatus(flying, [hull(-1.5)], 'down_locked', soft).mode).toBe('crashed');
  });
});

describe('nextStatus with a damage model (damage spec §5)', () => {
  const flying = { mode: 'flying' } as const;
  const fuselage = (loadN: number) => ({ loadN, ultimateN: 1000 });

  it('a fast hull contact, an overloaded leg or gear-up contact alone is no crash', () => {
    expect(nextStatus(flying, [hull(-5)], 'down_locked', DATA, fuselage(10))).toEqual({
      mode: 'on_ground',
    });
    expect(
      nextStatus(flying, [gear(-1, { overload: 1.5 })], 'down_locked', DATA, fuselage(10)),
    ).toEqual({ mode: 'on_ground' });
    expect(nextStatus(flying, [hull(-1)], 'up_locked', DATA, fuselage(10))).toEqual({
      mode: 'on_ground',
    });
  });

  it('the fuselage loaded past its ultimate load: airframe impact', () => {
    expect(nextStatus(flying, [hull(-1)], 'down_locked', DATA, fuselage(1001))).toEqual({
      mode: 'crashed',
      reason: 'airframe_impact',
    });
  });

  it('no contact: flying', () => {
    expect(nextStatus({ mode: 'on_ground' }, [], 'down_locked', DATA, fuselage(0))).toEqual({
      mode: 'flying',
    });
  });

  const obstacle = { kind: 'obstacle' as const, index: 0, normalSpeedMs: -10 };

  it('touching a tree or a building is not being on the ground', () => {
    expect(nextStatus(flying, [obstacle], 'down_locked', DATA, fuselage(10))).toEqual({
      mode: 'flying',
    });
  });

  it('the fuselage overloaded while it meets an obstacle: collision', () => {
    expect(nextStatus(flying, [obstacle], 'down_locked', DATA, fuselage(1001))).toEqual({
      mode: 'crashed',
      reason: 'collision',
    });
  });
});
