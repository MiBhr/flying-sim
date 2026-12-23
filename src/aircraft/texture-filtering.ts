// Texture filtering of an aircraft's skin. The loader gives none for slanted views, and wings are
// nearly always seen at a slant: without it their ribs and markings blur, and the thin strokes of a
// serial number fall below the alpha cut-off and vanish.

import type { Mesh, MeshStandardMaterial, Object3D, Texture } from 'three';

/** Samples along the slant, as for the ground's textures. */
export const ANISOTROPY = 8;

/** Sets the filtering of every texture on the meshes in `root`. */
export function setCraftFiltering(root: Object3D): void {
  root.traverse((o) => {
    const material = (o as Partial<Mesh>).material;
    for (const m of Array.isArray(material) ? material : [material]) {
      const { map, normalMap, roughnessMap, metalnessMap } = (m ?? {}) as MeshStandardMaterial;
      for (const texture of [map, normalMap, roughnessMap, metalnessMap]) {
        filter(texture);
      }
    }
  });
}

function filter(texture: Texture | null | undefined): void {
  if (texture && texture.anisotropy !== ANISOTROPY) {
    texture.anisotropy = ANISOTROPY;
    texture.needsUpdate = true;
  }
}
