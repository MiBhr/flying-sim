// Which meshes of an aircraft cast the Sun's shadow, and which take it. All of them take it, so
// that a wing darkens the fuselage under it and a cockpit is dark inside. Glass casts none (it
// would throw the shadow of a solid sheet), nor does anything too small to leave a mark in the
// shadow map: an aircraft has some 200 meshes, most of them cockpit fittings, and each one that
// casts is drawn a second time.

import type { Material, Mesh, Object3D } from 'three';

/** A mesh of a smaller radius casts no shadow, m: about two texels of the shadow map. */
export const MIN_CASTER_RADIUS_M = 0.08;

function isMesh(o: Object3D): o is Mesh {
  return (o as { isMesh?: boolean }).isMesh === true;
}

function seeThrough(material: Material | Material[]): boolean {
  return Array.isArray(material) ? material.every((m) => m.transparent) : material.transparent;
}

/** Sets the shadow flags of every mesh in `root` (metres). */
export function setCraftShadows(root: Object3D): void {
  root.traverse((o) => {
    if (!isMesh(o)) {
      return;
    }
    if (o.geometry.boundingSphere === null) {
      o.geometry.computeBoundingSphere();
    }
    const radiusM = o.geometry.boundingSphere?.radius ?? 0;
    o.castShadow = !seeThrough(o.material) && radiusM >= MIN_CASTER_RADIUS_M;
    o.receiveShadow = true;
  });
}
