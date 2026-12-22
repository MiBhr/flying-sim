// Lift of a slender body or a strake by the leading-edge suction analogy (E. C. Polhamus, NASA
// TN D-3767, 1966): C_N = Kp·sin α·cos α + Kv·sin²α, the attached (potential) part and the part of
// the vortices that roll up over its edges. Both act along the body's normal: no suction.

import type { Vec3 } from '@usf/core';
import type { SlenderBody } from '../airframe.js';

/** Normal force over ½ρ·S for the velocity `along` the body and `across` it. */
function normal(b: SlenderBody, along: number, across: number): number {
  const v2 = along * along + across * across;
  if (v2 < 1e-12) {
    return 0;
  }
  // q·sin·cos = across·along, q·sin² = across² (both over v², times v²); reversed flow: potential
  // part only through |along|
  return b.kp * Math.abs(along) * across + b.kv * Math.abs(across) * across;
}

/** Force (body frame, at `body.point`) for the body moving with `vLocal` through the air. */
export function slenderBodyForce(body: SlenderBody, vLocal: Vec3, rho: number): Vec3 {
  const k = -0.5 * rho * body.areaM2;
  return {
    x: body.sideways ? k * normal(body, vLocal.z, vLocal.x) : 0,
    y: k * normal(body, vLocal.z, vLocal.y),
    z: 0,
  };
}
