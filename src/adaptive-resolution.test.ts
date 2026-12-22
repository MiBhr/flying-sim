import { expect, it } from 'vitest';
import { ResolutionGovernor } from './adaptive-resolution.js';

const run = (g: ResolutionGovernor, ms: number, frames: number) => {
  for (let i = 0; i < frames; i++) {
    g.frame(ms);
  }
  return g.ratio;
};

it('goes down in steps while frames are slow, to one pixel per CSS pixel and no lower', () => {
  const g = new ResolutionGovernor(2);
  expect(run(g, 50, 45)).toBe(1.75);
  expect(run(g, 50, 45 * 20)).toBe(1);
});

it('goes back up when frames are fast, later after each time that was too much', () => {
  const g = new ResolutionGovernor(2);
  run(g, 50, 45);
  expect(run(g, 10, 45 * 3)).toBe(1.75);
  expect(run(g, 10, 45)).toBe(2);
  run(g, 50, 45);
  expect(run(g, 10, 45 * 7)).toBe(1.75);
  expect(run(g, 10, 45)).toBe(2);
});

it('leaves in-between frames, pauses and plain screens alone', () => {
  expect(run(new ResolutionGovernor(2), 22, 500)).toBe(2);
  expect(run(new ResolutionGovernor(2), 1000, 500)).toBe(2);
  expect(run(new ResolutionGovernor(1), 80, 500)).toBe(1);
});
