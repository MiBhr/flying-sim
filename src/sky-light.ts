// What the sky and the ground send onto a shiny surface: the colours of the reflected surroundings
// (src/sky-environment.tsx draws them into an environment map). Pure numbers, tested in Node.
//
// USF lights the scene with the Sun and one even ambient light, so a metal, which has no diffuse
// colour, had nothing to reflect and came out black, and glass had no sheen. The colours follow the
// sky state as USF's own sky does: day, twilight and night anchors weighted by its factors.

import type { SkyState } from '@usf/environment';

export type LinearRgb = readonly [number, number, number];

/** Linear radiance of the surroundings, in the renderer's working colour space. */
export interface Surroundings {
  readonly zenith: LinearRgb;
  readonly horizon: LinearRgb;
  /** Light the ground throws back up. */
  readonly ground: LinearRgb;
  /** The bright sky round the Sun (the disc itself is the directional light). */
  readonly glow: LinearRgb;
}

type Factors = Pick<SkyState, 'dayFactor' | 'twilightFactor' | 'nightFactor'>;

interface Anchors {
  readonly day: LinearRgb;
  readonly twilight: LinearRgb;
  readonly night: LinearRgb;
}

/** A blue sky half covered by fair-weather cumulus; the horizon is the colour of USF's fog. */
const ZENITH: Anchors = {
  day: [0.26, 0.38, 0.6],
  twilight: [0.05, 0.07, 0.16],
  night: [0.003, 0.005, 0.016],
};
const HORIZON: Anchors = {
  day: [0.62, 0.7, 0.8],
  twilight: [0.24, 0.16, 0.15],
  night: [0.008, 0.01, 0.02],
};
const GROUND: Anchors = {
  day: [0.13, 0.15, 0.08],
  twilight: [0.025, 0.025, 0.02],
  night: [0.001, 0.0015, 0.002],
};
const GLOW: Anchors = {
  day: [1.6, 1.5, 1.3],
  twilight: [1.1, 0.5, 0.2],
  night: [0, 0, 0],
};

function blend(f: Factors, a: Anchors): LinearRgb {
  const at = (c: 0 | 1 | 2): number =>
    f.dayFactor * a.day[c] + f.twilightFactor * a.twilight[c] + f.nightFactor * a.night[c];
  return [at(0), at(1), at(2)];
}

export function surroundings(sky: Factors): Surroundings {
  return {
    zenith: blend(sky, ZENITH),
    horizon: blend(sky, HORIZON),
    ground: blend(sky, GROUND),
    glow: blend(sky, GLOW),
  };
}

/** What an environment map was made for. */
export interface SkyLook extends Factors {
  readonly sun: { readonly x: number; readonly y: number; readonly z: number };
}

/** The Sun may move this far, degrees, before the reflections are made again. */
const SUN_STEP_DEG = 2;
/** The same for the day, twilight and night factors. */
const FACTOR_STEP = 0.03;

/** Whether the map made for `last` no longer fits `next`. */
export function looksDifferent(last: SkyLook | undefined, next: SkyLook): boolean {
  if (last === undefined) {
    return true;
  }
  const cos = last.sun.x * next.sun.x + last.sun.y * next.sun.y + last.sun.z * next.sun.z;
  return (
    cos < Math.cos((SUN_STEP_DEG * Math.PI) / 180) ||
    Math.abs(last.dayFactor - next.dayFactor) > FACTOR_STEP ||
    Math.abs(last.nightFactor - next.nightFactor) > FACTOR_STEP
  );
}
