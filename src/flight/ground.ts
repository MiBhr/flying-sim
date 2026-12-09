// The ground under the aircraft (spec §6.5): height and normal at a world (x, z). Flat today;
// USF terrain replaces it later without touching the flight model.

import type { Vec3 } from '@usf/core';

export type GroundFn = (
  x: number,
  z: number,
) => { readonly heightM: number; readonly normal: Vec3 };

const UP: Vec3 = { x: 0, y: 1, z: 0 };

export function flatGround(heightM: number): GroundFn {
  const result = { heightM, normal: UP };
  return () => result;
}
