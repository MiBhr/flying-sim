import { describe, expect, it } from 'vitest';
import { searchWithFineGround, switchedOff } from './fine-ground.js';

describe('fine ground in the page address', () => {
  it('is on without ?off=fine', () => {
    expect(switchedOff('').has('fine')).toBe(false);
    expect(switchedOff('?off=clouds').has('fine')).toBe(false);
    expect(switchedOff('?off=clouds,fine').has('fine')).toBe(true);
  });

  it('is switched off and on again, everything else in the address kept', () => {
    const search = '?aircraft=fokker_d7&off=clouds';
    const off = searchWithFineGround(search, false);
    expect([...switchedOff(off)]).toEqual(['clouds', 'fine']);
    expect(new URLSearchParams(off).get('aircraft')).toBe('fokker_d7');
    expect(searchWithFineGround(off, false)).toBe(off);
    expect(searchWithFineGround(off, true)).toBe(search);
  });

  it('leaves no empty ?off= behind', () => {
    expect(searchWithFineGround('?off=fine', true)).toBe('');
    expect(searchWithFineGround('', false)).toBe('?off=fine');
  });
});
