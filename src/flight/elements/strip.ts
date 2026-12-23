// Aerodynamics of one lifting strip (spec §6.1): a section curve over all angles of attack and
// the force of the strip from its local airflow. Pure functions, body frame.

import { VEC3_ZERO, type Vec3 } from '@usf/core';
import type { CompressibilityData } from '../aircraft-data.js';
import type { Strip } from '../airframe.js';
import { vec3Dot } from '../math.js';
import { clMaxShare, flapEffect, liftSlopeRatio, oswaldAt } from './compressibility.js';

export interface SectionParams {
  readonly liftSlope: number;
  readonly alpha0Rad: number;
  readonly clMax: number;
  readonly cd0: number;
  readonly stallWidthRad: number;
  readonly oswald: number;
  readonly aspectRatio: number;
}

/** Sharpness of the attached-flow saturation (x / (1 + |x|^n)^(1/n)): near-linear until close to clMax. */
const SATURATION_N = 12;

/** Wraps an angle to (−π, π]. */
function wrap(a: number): number {
  const w = Math.atan2(Math.sin(a), Math.cos(a));
  return w === -Math.PI ? Math.PI : w;
}

/**
 * Section lift and drag for any angle of attack (relative to the chord). Attached flow: lift
 * linear with slope `liftSlope` from `alpha0Rad`, saturating smoothly at `clMax`, profile drag
 * `cd0` plus induced drag `cl²/(πeA)`. Beyond the stall angle `clMax / liftSlope` (from α0) a
 * logistic blend centred 1.5·`stallWidthRad` past it hands over to the flat plate
 * (`cl = 2 sin α cos α`, `cd = cd0 + 2 sin²α`), which covers spins, tail slides and reversed flow.
 */
export function sectionCoefficients(
  alphaRad: number,
  p: SectionParams,
): { cl: number; cd: number } {
  const alpha = wrap(alphaRad);
  const rel = wrap(alpha - p.alpha0Rad);
  const x = (p.liftSlope * rel) / p.clMax;
  const clAttached = (p.clMax * x) / (1 + Math.abs(x) ** SATURATION_N) ** (1 / SATURATION_N);
  const cdAttached = p.cd0 + (clAttached * clAttached) / (Math.PI * p.oswald * p.aspectRatio);
  const stall = p.clMax / p.liftSlope + 1.5 * p.stallWidthRad;
  const scale = p.stallWidthRad / 4;
  const attached = 1 / (1 + Math.exp((Math.abs(rel) - stall) / scale));
  const clPlate = 2 * Math.sin(alpha) * Math.cos(alpha);
  const cdPlate = p.cd0 + 2 * Math.sin(alpha) ** 2;
  return {
    cl: attached * clAttached + (1 - attached) * clPlate,
    cd: attached * cdAttached + (1 - attached) * cdPlate,
  };
}

/** Angle of attack of `strip` in its local airflow `vLocal` (spanwise flow ignored). */
export function stripAlpha(strip: Strip, vLocal: Vec3): number {
  return Math.atan2(-vec3Dot(vLocal, strip.normal), vec3Dot(vLocal, strip.chordDir));
}

const NO_DEFLECTIONS: ReadonlyMap<string, number> = new Map();

/**
 * Section pitching moment of `strip` (body frame torque): `cm_ac · q · S · c` about the strip's
 * span, nose down for negative `cm_ac`, faded with cos²α so that it vanishes in reversed or
 * broadside flow (assumed). A flap adds its Δcm where the flight data gives one.
 */
export function stripMoment(
  strip: Strip,
  vLocal: Vec3,
  rho: number,
  deflections: ReadonlyMap<string, number> = NO_DEFLECTIONS,
): Vec3 {
  let cm = strip.airfoil.cmAc;
  for (const c of strip.controls) {
    cm += (c.cmPerRad ?? 0) * (deflections.get(c.control) ?? 0) * c.fraction;
  }
  if (cm === 0) {
    return VEC3_ZERO;
  }
  const vc = vec3Dot(vLocal, strip.chordDir);
  const vn = vec3Dot(vLocal, strip.normal);
  const speed2 = vc * vc + vn * vn;
  if (speed2 < 1e-12) {
    return VEC3_ZERO;
  }
  const fade = vc > 0 ? (vc * vc) / speed2 : 0;
  const m = -cm * 0.5 * rho * speed2 * strip.areaM2 * strip.chordM * fade;
  // nose-down rotation axis: normal × chord
  const n = strip.normal;
  const c = strip.chordDir;
  return {
    x: m * (n.y * c.z - n.z * c.y),
    y: m * (n.z * c.x - n.x * c.z),
    z: m * (n.x * c.y - n.y * c.x),
  };
}

/** Deflection beyond which the K′ fit is held, deg (the end of the fitted range). */
const K_PRIME_MAX_DEG = 50;

/**
 * Empirical correction K′ for a plain flap's lift at large deflections (Roskam, Airplane Design
 * Part VI, Fig. 10.7, curve for cf/c = 0.3): the boundary layer de-cambers and the flow separates
 * on a deflected flap, so it adds less lift than the linear (thin-airfoil) theory. Polynomial fit
 * to that curve from Grasmeyer, "Stability and Control Derivative Estimation and Engine-Out
 * Analysis", VPI-AOE-254 (Virginia Tech, 1998). 1 up to ~14.6° (where the fit reaches 1), held
 * past 50° (the fitted range). One curve for all chord ratios (assumed).
 */
export function largeDeflectionFactor(deltaRad: number): number {
  const x = Math.min(Math.abs(deltaRad) * (180 / Math.PI), K_PRIME_MAX_DEG);
  const fit = (((4e-7 * x - 7e-5) * x + 0.0047) * x - 0.1453) * x + 2.3167;
  return Math.min(1, fit);
}

/**
 * Force on `strip` (body frame, at `strip.point`) moving with `vLocal` (its velocity relative to
 * the air, body frame, rotation and induced flows included). `deflections` maps control nodes to
 * radians (positive = more lift along the strip normal); `slatOpen` in [0, 1]. `flow`: the Mach
 * number of the aircraft, for one with compressibility data.
 */
export function stripForce(
  strip: Strip,
  vLocal: Vec3,
  rho: number,
  deflections: ReadonlyMap<string, number>,
  slatOpen: number,
  flow?: { readonly mach: number; readonly data: CompressibilityData },
): Vec3 {
  // airflow in the strip plane: the spanwise component makes no lift (simple sweep theory)
  const span = vec3Dot(vLocal, strip.spanDir);
  const v = {
    x: vLocal.x - span * strip.spanDir.x,
    y: vLocal.y - span * strip.spanDir.y,
    z: vLocal.z - span * strip.spanDir.z,
  };
  const vc = vec3Dot(v, strip.chordDir);
  const vn = vec3Dot(v, strip.normal);
  const speed2 = vc * vc + vn * vn;
  if (speed2 < 1e-12) {
    return VEC3_ZERO;
  }
  const alpha = Math.atan2(-vn, vc);
  let alpha0 = strip.airfoil.alpha0Rad;
  let clMax = strip.airfoil.clMax + slatOpen * strip.slatClMaxIncrement;
  let cdExtra = 0;
  for (const c of strip.controls) {
    const delta = deflections.get(c.control) ?? 0;
    if (delta !== 0) {
      if (c.kind === 'leading_edge_flap') {
        // keeps the flow attached to a higher angle; aligned with it, so no plate drag (assumed)
        clMax += c.clMaxPerRad * Math.max(0, delta) * c.fraction;
        continue;
      }
      const tau = flow === undefined ? c.tau : flapEffect(flow.mach, c.tau, c.chordRatio);
      // an all-moving surface has no hinge line for the flow to separate from
      const large = c.chordRatio >= 1 ? 1 : largeDeflectionFactor(delta);
      alpha0 -= tau * large * delta * c.fraction;
      clMax += c.clMaxPerRad * Math.abs(delta) * c.fraction;
      if (c.chordRatio >= 1) {
        continue;
      }
      // deflected surface acts partly as a flat plate (assumed: 1.2·cf·sin²δ)
      cdExtra += 1.2 * c.chordRatio * Math.sin(delta) ** 2 * c.fraction;
    }
  }
  if (flow !== undefined) {
    clMax *= clMaxShare(flow.mach, flow.data);
  }
  const { cl, cd } = sectionCoefficients(alpha, {
    liftSlope:
      flow === undefined
        ? strip.liftSlope
        : strip.liftSlope * liftSlopeRatio(flow.mach, strip.aspectRatio, strip.tanSweepHalf),
    alpha0Rad: alpha0,
    clMax,
    cd0: strip.airfoil.cd0,
    stallWidthRad: strip.airfoil.stallWidthRad,
    oswald:
      flow === undefined
        ? strip.oswald
        : oswaldAt(
            flow.mach,
            strip.oswald,
            strip.aspectRatio,
            Math.cos((flow.data.sweepLeDeg * Math.PI) / 180),
          ),
    aspectRatio: strip.aspectRatio,
  });
  const qa = 0.5 * rho * speed2 * strip.areaM2;
  const speed = Math.sqrt(speed2);
  const cosA = vc / speed;
  const sinA = -vn / speed;
  // lift ⟂ wind in the strip plane, towards the normal side; drag along the wind (−v)
  const lift = {
    x: strip.normal.x * cosA + strip.chordDir.x * sinA,
    y: strip.normal.y * cosA + strip.chordDir.y * sinA,
    z: strip.normal.z * cosA + strip.chordDir.z * sinA,
  };
  const dragCoeff = (cd + cdExtra) / speed;
  return {
    x: qa * (cl * lift.x - dragCoeff * v.x),
    y: qa * (cl * lift.y - dragCoeff * v.y),
    z: qa * (cl * lift.z - dragCoeff * v.z),
  };
}
