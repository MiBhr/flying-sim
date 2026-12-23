import { describe, expect, it } from 'vitest';
import { FIELDS } from './home.js';
import { runwayDrawn } from './runway-drawn.js';

describe('runwayDrawn', () => {
  it('grass: only without photographs, which show the runway itself', () => {
    expect(runwayDrawn(FIELDS.jelenia_gora, true)).toBe(false);
    expect(runwayDrawn(FIELDS.liberec, true)).toBe(false);
    expect(runwayDrawn(FIELDS.jelenia_gora, false)).toBe(true);
  });
  it('concrete always; a field without a runway never', () => {
    expect(runwayDrawn(FIELDS.malbork, true)).toBe(true);
    expect(runwayDrawn(FIELDS.malbork, false)).toBe(true);
    expect(runwayDrawn(FIELDS.bogatynia, false)).toBe(false);
  });
});
