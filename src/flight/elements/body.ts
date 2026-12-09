// Drag of a non-lifting body (fuselage, nacelle, struts, wires, fixed gear; spec §6.3): the axial
// component of the airflow meets the frontal drag area, the cross components the side drag area.

import type { Vec3 } from '@usf/core';
import type { BodyElement } from '../airframe.js';

/** Force (body frame, at `body.point`) for the body moving with `vLocal` through the air. */
export function bodyForce(body: BodyElement, vLocal: Vec3, rho: number): Vec3 {
  const k = 0.5 * rho;
  return {
    x: -k * Math.abs(vLocal.x) * vLocal.x * body.sideCdAM2,
    y: -k * Math.abs(vLocal.y) * vLocal.y * body.sideCdAM2,
    z: -k * Math.abs(vLocal.z) * vLocal.z * body.cdAM2,
  };
}
