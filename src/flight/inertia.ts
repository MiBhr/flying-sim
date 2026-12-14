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
  vec3Dot,
  vec3Length,
  vec3Scale,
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

/**
 * `α = I_w⁻¹ (τ − ω × (I_w ω + H))` with `I_w = R I Rᵀ`; all vectors in the world frame.
 *
 * With `dtS` (a body integrated with this α over a step) the gyroscopic part `−I⁻¹ ω × I ω` is
 * taken implicitly instead, as Bullet does (`computeGyroscopicImpulseImplicit_Body`), solving
 * `I (ω' − ω) + dt ω' × I ω' = 0` in body axes (Bullet takes one Newton step; here to convergence). Explicit, it adds energy every step, and a
 * thin part tumbling at more than about one radian a step (a broken-off wing panel) spins up
 * without bound; implicit, a tumble keeps or slowly loses its energy.
 */
export function angularAccelerationWorld(
  inertiaBody: Mat3,
  rotation: Quat,
  torqueWorld: Vec3,
  omegaWorld: Vec3,
  rotorMomentumWorld: Vec3,
  dtS?: number,
): Vec3 {
  const r = mat3FromQuat(rotation);
  const inertiaWorld = mat3Mul(mat3Mul(r, inertiaBody), mat3Transpose(r));
  const inverseWorld = mat3Inverse(inertiaWorld);
  if (dtS === undefined) {
    const momentum = vec3Add(mat3MulVec3(inertiaWorld, omegaWorld), rotorMomentumWorld);
    const net = vec3Sub(torqueWorld, vec3Cross(omegaWorld, momentum));
    return mat3MulVec3(inverseWorld, net);
  }
  const net = vec3Sub(torqueWorld, vec3Cross(omegaWorld, rotorMomentumWorld));
  const applied = mat3MulVec3(inverseWorld, net);
  // body axes: Newton on g(ω') = I (ω' − ω) + dt ω' × I ω' = 0, J = I + dt (ω'× I − (I ω')×)
  const w = mat3MulVec3(mat3Transpose(r), omegaWorld);
  let next = w;
  for (let i = 0; i < GYRO_NEWTON_STEPS; i++) {
    const l = mat3MulVec3(inertiaBody, next);
    const g = vec3Add(
      mat3MulVec3(inertiaBody, vec3Sub(next, w)),
      vec3Scale(vec3Cross(next, l), dtS),
    );
    const jacobian = mat3AddScaled(
      mat3AddScaled(inertiaBody, mat3Mul(skew(next), inertiaBody), dtS),
      skew(l),
      -dtS,
    );
    const step = mat3MulVec3(mat3Inverse(jacobian), g);
    next = vec3Sub(next, step);
    if (vec3Length(step) <= 1e-9 * (1 + vec3Length(next))) {
      break;
    }
  }
  // implicit Euler only loses energy (E' − E = −½ Δᵀ I Δ); held to that if Newton stopped short
  const energy = (v: Vec3) => vec3Dot(v, mat3MulVec3(inertiaBody, v));
  const gained = energy(next) / Math.max(energy(w), Number.MIN_VALUE);
  if (gained > 1) {
    next = vec3Scale(next, 1 / Math.sqrt(gained));
  }
  const dw = vec3Sub(next, w);
  return vec3Add(applied, vec3Scale(mat3MulVec3(r, dw), 1 / dtS));
}

/** Newton steps at most for the implicit gyroscopic term (assumed: converges in 3–5). */
const GYRO_NEWTON_STEPS = 8;

/** `skew(v) u = v × u`. */
function skew(v: Vec3): Mat3 {
  return [0, -v.z, v.y, v.z, 0, -v.x, -v.y, v.x, 0];
}

/** `a + k·b`. */
function mat3AddScaled(a: Mat3, b: Mat3, k: number): Mat3 {
  const [a0, a1, a2, a3, a4, a5, a6, a7, a8] = a;
  const [b0, b1, b2, b3, b4, b5, b6, b7, b8] = b;
  return [
    a0 + k * b0,
    a1 + k * b1,
    a2 + k * b2,
    a3 + k * b3,
    a4 + k * b4,
    a5 + k * b5,
    a6 + k * b6,
    a7 + k * b7,
    a8 + k * b8,
  ];
}
