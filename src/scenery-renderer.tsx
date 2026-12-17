// Draws the scenery (src/scenery.ts): the buildings of every airfield as one mesh, the trees instanced, one mesh per
// 2 km tile and kind so tiles off screen (and outside the Sun's shadow box) are culled. All cast and
// receive the Sun's shadow. Drawn after the grass strip decal (render order 0).

import type { RendererProps } from '@usf/render';
import { type ReactNode, useEffect, useMemo } from 'react';
import { Color, InstancedMesh, Matrix4, MeshStandardMaterial, Quaternion, Vector3 } from 'three';
import { AIRFIELDS } from './airfields.js';
import { mapTrees, type TreeKind, treeTiles } from './scenery.js';
import { buildingsGeometry, unitTreeGeometry } from './scenery-geometry.js';

const TILE_M = 2000;

function treeMeshes(material: MeshStandardMaterial): InstancedMesh[] {
  const trees = mapTrees();
  const geometries: Record<TreeKind, ReturnType<typeof unitTreeGeometry>> = {
    broadleaf: unitTreeGeometry('broadleaf'),
    conifer: unitTreeGeometry('conifer'),
  };
  const meshes: InstancedMesh[] = [];
  const m = new Matrix4();
  const q = new Quaternion();
  const up = new Vector3(0, 1, 0);
  const c = new Color();
  for (const tile of treeTiles(trees, TILE_M)) {
    for (const kind of ['broadleaf', 'conifer'] as const) {
      const ofKind = tile.filter((t) => t.kind === kind);
      if (ofKind.length === 0) {
        continue;
      }
      const mesh = new InstancedMesh(geometries[kind], material, ofKind.length);
      ofKind.forEach((t, i) => {
        q.setFromAxisAngle(up, t.yawRad);
        m.compose(new Vector3(t.x, t.y, t.z), q, new Vector3(t.crownM, t.heightM, t.crownM));
        mesh.setMatrixAt(i, m);
        const s = 0.8 + 0.35 * t.shade;
        mesh.setColorAt(i, c.setRGB(s * 0.97, s, s * 0.92));
      });
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      mesh.computeBoundingSphere();
      meshes.push(mesh);
    }
  }
  return meshes;
}

export function SceneryRenderer(_props: RendererProps): ReactNode {
  const scenery = useMemo(() => {
    const material = new MeshStandardMaterial({ vertexColors: true, roughness: 1 });
    return { material, buildings: buildingsGeometry(AIRFIELDS), trees: treeMeshes(material) };
  }, []);
  useEffect(
    () => () => {
      scenery.buildings.dispose();
      for (const t of scenery.trees) {
        t.dispose();
      }
      scenery.material.dispose();
    },
    [scenery],
  );
  return (
    <group>
      <mesh geometry={scenery.buildings} material={scenery.material} castShadow receiveShadow />
      {scenery.trees.map((t) => (
        <primitive key={t.uuid} object={t} />
      ))}
    </group>
  );
}
