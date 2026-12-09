// One landing-gear leg on the ground (spec §6.5): a spring-damper along the ground normal with a
// hard stop at full travel, and tyre or skid friction in the ground plane. World frame.

import type { Quat, Vec3 } from '@usf/core';
import type { GearLegElement } from '../airframe.js';
import type { GroundFn } from '../ground.js';
import { bodyToWorld, FORWARD, vec3Cross, vec3Dot, vec3Normalize } from '../math.js';

export interface GearLegResult {
  readonly forceWorld: Vec3;
  readonly compressionM: number;
  /** Contact velocity along the ground normal, m/s (negative: sinking). */
  readonly normalSpeedMs: number;
  /** Compressed beyond the strut travel (on the hard stop). */
  readonly bottomed: boolean;
}

const ROLLING_MU = 0.02;
const LATERAL_MU = 0.8;
const SKID_MU = 0.4;
/** A tail skid's shoe cutting sideways into the turf (assumed). */
const SKID_LATERAL_MU = 1.0;
const BRAKE_MU = 0.5;
/** Slip angle at which a tyre reaches its friction limit, rad (assumed). */
const SLIP_SATURATION_RAD = 0.15;
const HARD_STOP_FACTOR = 10;

const NONE: GearLegResult = {
  forceWorld: { x: 0, y: 0, z: 0 },
  compressionM: 0,
  normalSpeedMs: 0,
  bottomed: false,
};

function clamp(v: number, lo: number, hi: number): number {
  return Math.min(hi, Math.max(lo, v));
}

/**
 * Force on the aircraft at the contact point `posWorld` (where the uncompressed tyre touches),
 * moving with `velWorldAtContact`. `brake` [0, 1] acts only on legs with brakes; `steerRad`
 * turns a steerable wheel about the ground normal.
 */
export function gearLegForce(
  leg: GearLegElement,
  posWorld: Vec3,
  rotation: Quat,
  velWorldAtContact: Vec3,
  ground: GroundFn,
  brake: number,
  steerRad: number,
): GearLegResult {
  const g = ground(posWorld.x, posWorld.z);
  const n = g.normal;
  const depth = (g.heightM - posWorld.y) * n.y;
  if (depth <= 0) {
    return NONE;
  }
  const travel = leg.fsim.strutTravelM;
  const vn = vec3Dot(velWorldAtContact, n);
  const spring =
    leg.stiffnessNm * Math.min(depth, travel) +
    HARD_STOP_FACTOR * leg.stiffnessNm * Math.max(0, depth - travel);
  const normalForce = Math.max(0, spring - leg.dampingNsm * vn);
  // tangential velocity in the ground plane
  const vt = {
    x: velWorldAtContact.x - vn * n.x,
    y: velWorldAtContact.y - vn * n.y,
    z: velWorldAtContact.z - vn * n.z,
  };
  let tangential: Vec3;
  if (leg.fsim.castering) {
    const speed = Math.hypot(vt.x, vt.y, vt.z);
    const mu = ROLLING_MU;
    const magnitude = Math.min(mu * normalForce, leg.frictionDampingNsm * speed);
    const k = speed > 0 ? -magnitude / speed : 0;
    tangential = { x: k * vt.x, y: k * vt.y, z: k * vt.z };
  } else {
    const forwardWorld = bodyToWorld(rotation, FORWARD);
    const along = vec3Dot(forwardWorld, n);
    let roll = vec3Normalize({
      x: forwardWorld.x - along * n.x,
      y: forwardWorld.y - along * n.y,
      z: forwardWorld.z - along * n.z,
    });
    if (leg.steering && steerRad !== 0) {
      const side = vec3Cross(roll, n);
      roll = {
        x: Math.cos(steerRad) * roll.x + Math.sin(steerRad) * side.x,
        y: Math.cos(steerRad) * roll.y + Math.sin(steerRad) * side.y,
        z: Math.cos(steerRad) * roll.z + Math.sin(steerRad) * side.z,
      };
    }
    const lateral = vec3Cross(n, roll);
    const vRoll = vec3Dot(vt, roll);
    const vLat = vec3Dot(vt, lateral);
    const skid = leg.fsim.kind === 'skid';
    const mu = skid ? SKID_MU : ROLLING_MU + (leg.brakes ? BRAKE_MU * clamp(brake, 0, 1) : 0);
    const rollLimit = leg.frictionDampingNsm * Math.abs(vRoll);
    const fRoll = clamp(-mu * normalForce * Math.sign(vRoll), -rollLimit, rollLimit);
    const latLimit = leg.frictionDampingNsm * Math.abs(vLat);
    // a tyre builds side force with its slip angle; a skid's shoe ploughs sideways (Coulomb)
    const latShare = skid
      ? -Math.sign(vLat)
      : -clamp(vLat / Math.max(Math.abs(vRoll), 1) / SLIP_SATURATION_RAD, -1, 1);
    const latMu = skid ? SKID_LATERAL_MU : LATERAL_MU;
    const fLat = clamp(latMu * normalForce * latShare, -latLimit, latLimit);
    // the friction circle; for the skid an ellipse with semi-axes μ·N and μ_lat·N
    const use = skid
      ? Math.hypot(fRoll / mu, fLat / latMu) / normalForce
      : Math.hypot(fRoll, fLat) / (LATERAL_MU * normalForce);
    const scale = use > 1 ? 1 / use : 1;
    tangential = {
      x: scale * (fRoll * roll.x + fLat * lateral.x),
      y: scale * (fRoll * roll.y + fLat * lateral.y),
      z: scale * (fRoll * roll.z + fLat * lateral.z),
    };
  }
  return {
    forceWorld: {
      x: normalForce * n.x + tangential.x,
      y: normalForce * n.y + tangential.y,
      z: normalForce * n.z + tangential.z,
    },
    compressionM: depth,
    normalSpeedMs: vn,
    bottomed: depth > travel,
  };
}
