// Propeller (spec §6.4): one blade-element station at 0.75 R coupled to momentum theory for the
// induced inflow. Generic: geometric pitch, diameter and blade count are all it needs. The blade
// section reuses the strip section curve, so a stopped or windmilling propeller is covered too.
// Source: the 0.75 R single-station method (e.g. McCormick, "Aerodynamics, Aeronautics and Flight
// Mechanics", ch. 6) with a combined induced/tip-loss drag term instead of a Prandtl tip factor.

import type { Vec3 } from '@usf/core';
import { vec3Cross, vec3Dot, vec3Length, vec3Scale, vec3Sub } from '../math.js';
import { type SectionParams, sectionCoefficients } from './strip.js';

const STATION = 0.75;

/** Blade section at the 0.75 R station (assumed: thin cambered blade, Re ~ 10⁶). */
const BLADE: SectionParams = {
  liftSlope: 5.0,
  alpha0Rad: -0.035,
  clMax: 1.2,
  cd0: 0.012,
  stallWidthRad: 0.1,
  // induced and tip losses folded into the section polar (assumed: equivalent A = 10, e = 0.8; tuned to peak efficiencies 0.76–0.88 for P/D 0.6–1.3, as NACA TR 640 wooden propellers)
  oswald: 0.8,
  aspectRatio: 10,
};

/** Blade area per blade over D² (assumed: activity-factor ~ 100 wooden and metal blades). */
const SOLIDITY_PER_BLADE = 0.015;

const INFLOW_ITERATIONS = 16;

export interface PropellerForces {
  /** Along the thrust direction, N. */
  readonly thrustN: number;
  /** Aerodynamic torque resisting the rotation, N·m (negative: the air drives the shaft). */
  readonly torqueNm: number;
  /** Induced velocity at the disc, m/s. */
  readonly inducedMs: number;
}

/**
 * Thrust and torque of a propeller moving at `axialMs` along its axis and turning at `omegaRadS`
 * (≥ 0). Finite for every input; zero at rest.
 */
export function propellerForces(
  axialMs: number,
  omegaRadS: number,
  rho: number,
  diameterM: number,
  pitchM: number,
  blades: number,
): PropellerForces {
  const r = (STATION * diameterM) / 2;
  const tangential = Math.max(0, omegaRadS) * r;
  const beta = Math.atan(pitchM / (2 * Math.PI * r));
  const k = 0.5 * rho * SOLIDITY_PER_BLADE * blades * diameterM * diameterM;
  const discArea = (Math.PI * diameterM * diameterM) / 4;
  let induced = 0;
  let thrust = 0;
  let torque = 0;
  for (let i = 0; i < INFLOW_ITERATIONS; i++) {
    const va = axialMs + induced;
    const w2 = va * va + tangential * tangential;
    if (w2 < 1e-12) {
      return { thrustN: 0, torqueNm: 0, inducedMs: 0 };
    }
    const phi = Math.atan2(va, tangential);
    const { cl, cd } = sectionCoefficients(beta - phi, BLADE);
    const cos = Math.cos(phi);
    const sin = Math.sin(phi);
    thrust = k * w2 * (cl * cos - cd * sin);
    torque = k * w2 * (cl * sin + cd * cos) * r;
    // momentum theory: T = 2ρA·v·|V + v| (sign of T), solved for v and relaxed
    const disc = axialMs * axialMs + (2 * Math.abs(thrust)) / (rho * discArea);
    const target = Math.sign(thrust) * Math.max(0, (Math.sqrt(disc) - Math.abs(axialMs)) / 2);
    induced = 0.5 * induced + 0.5 * target;
  }
  return { thrustN: thrust, torqueNm: torque, inducedMs: induced };
}

/** Thrust and power coefficients `T/(ρn²D⁴)`, `P/(ρn³D⁵)` at advance ratio `J = V/(nD)`. */
export function propellerCoefficients(
  advanceRatio: number,
  pitchToDiameter: number,
  blades = 2,
): { ct: number; cp: number } {
  // n = 1 rev/s, D = 1 m, ρ = 1 make the forces the coefficients
  const f = propellerForces(advanceRatio, 2 * Math.PI, 1, 1, pitchToDiameter, blades);
  return { ct: f.thrustN, cp: 2 * Math.PI * f.torqueNm };
}

/** Fully developed slipstream velocity increment, `√(V² + 2T/(ρA)) − V`; 0 without thrust. */
export function slipstreamVelocity(
  thrustN: number,
  rho: number,
  discAreaM2: number,
  airspeedMs: number,
): number {
  if (thrustN <= 0) {
    return 0;
  }
  const v = Math.max(0, airspeedMs);
  return Math.sqrt(v * v + (2 * thrustN) / (rho * discAreaM2)) - v;
}

/** Whether `point` lies behind the disc at `thrustPoint` (thrust along `dir`) within `radiusM`. */
export function inSlipstream(point: Vec3, thrustPoint: Vec3, dir: Vec3, radiusM: number): boolean {
  const d = vec3Sub(point, thrustPoint);
  const along = vec3Dot(d, dir);
  if (along >= 0) {
    return false;
  }
  const radial = vec3Length({
    x: d.x - along * dir.x,
    y: d.y - along * dir.y,
    z: d.z - along * dir.z,
  });
  return radial <= radiusM;
}

/**
 * Share of the swirl the propeller leaves in its slipstream that reaches the airframe behind it
 * (assumed: the wing and fuselage straighten part of it before the tail).
 */
export const SWIRL_FACTOR = 0.5;

/**
 * Air velocity of the slipstream's swirl at `point`, body frame, m/s. The shaft torque leaves the
 * slipstream turning with the propeller; with solid-body rotation the angular momentum flux
 * ṁ·Ω·R²/2 equals the torque, so Ω = 2Q/(ṁR²).
 */
export function swirlVelocity(
  thrustPoint: Vec3,
  spinAxis: Vec3,
  spinSign: 1 | -1,
  diameterM: number,
  torqueNm: number,
  massFlowKgS: number,
  point: Vec3,
): Vec3 {
  if (torqueNm <= 0 || massFlowKgS <= 0) {
    return { x: 0, y: 0, z: 0 };
  }
  const radius = diameterM / 2;
  const omega = (2 * torqueNm) / (massFlowKgS * radius * radius);
  const spin = vec3Scale(spinAxis, spinSign);
  const d = vec3Sub(point, thrustPoint);
  const along = vec3Dot(d, spin);
  const radial = vec3Sub(d, vec3Scale(spin, along));
  return vec3Scale(vec3Cross(spin, radial), SWIRL_FACTOR * omega);
}
