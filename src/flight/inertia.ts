// Inertia adapter (spec §5.4). USF `RigidBody.inertia` is a scalar and its contract is
// `angularAcceleration = torque / inertia` (ADR 0004 §2.2). The aircraft's body has inertia 1, and
// the flight system writes the true angular acceleration as its torque, computed here from the
// full tensor, the gyroscopic term and the angular momentum of spinning rotors.

import { type Quat, type Vec3, vec3Add } from '@usf/core';
import {
  type Mat3,
  mat3FromQuat,
  mat3Inverse,
  mat3Mul,
  mat3MulVec3,
  mat3Transpose,
  vec3Cross,
  vec3Sub,
} from './math.js';

export interface InertiaProducts {
  readonly Ixx: number;
  readonly Iyy: number;
  readonly Izz: number;
  readonly Ixy: number;
  readonly Ixz: number;
  readonly Iyz: number;
}

/** Tensor about the centre of mass in body axes; fsim products are `Σ m·x·y`, so the off-diagonals are negated. */
export function inertiaTensor(i: InertiaProducts): Mat3 {
  return [i.Ixx, -i.Ixy, -i.Ixz, -i.Ixy, i.Iyy, -i.Iyz, -i.Ixz, -i.Iyz, i.Izz];
}

/** `α = I_w⁻¹ (τ − ω × (I_w ω + H))` with `I_w = R I Rᵀ`; all vectors in the world frame. */
export function angularAccelerationWorld(
  inertiaBody: Mat3,
  rotation: Quat,
  torqueWorld: Vec3,
  omegaWorld: Vec3,
  rotorMomentumWorld: Vec3,
): Vec3 {
  const r = mat3FromQuat(rotation);
  const inertiaWorld = mat3Mul(mat3Mul(r, inertiaBody), mat3Transpose(r));
  const momentum = vec3Add(mat3MulVec3(inertiaWorld, omegaWorld), rotorMomentumWorld);
  const net = vec3Sub(torqueWorld, vec3Cross(omegaWorld, momentum));
  return mat3MulVec3(mat3Inverse(inertiaWorld), net);
}
