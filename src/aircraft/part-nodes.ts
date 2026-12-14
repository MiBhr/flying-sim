// The model's node objects of each part (damage model spec §7), for hiding a broken part on the
// aircraft and showing it on its debris. Node positions come from the loaded model's meshes.

import type { ModelHandle } from '@usf/render';
import { Box3, Matrix4, type Object3D, Vector3 } from 'three';
import { nodesByPart, PART_NODE_GROUPS } from '../flight/damage/part-meshes.js';
import type { Part } from '../flight/damage/parts.js';

const box = new Box3();
const centre = new Vector3();

/** For each part id, the children of the model's part groups that belong to it. */
export function partNodes(
  model: ModelHandle,
  parts: readonly Part[],
): ReadonlyMap<string, Object3D[]> {
  model.scene.updateMatrixWorld(true);
  const toScene = new Matrix4().copy(model.scene.matrixWorld).invert();
  const objects = new Map<string, Object3D>();
  const centres: { name: string; centre: { x: number; y: number; z: number } }[] = [];
  for (const group of PART_NODE_GROUPS) {
    for (const child of model.node(group)?.children ?? []) {
      box.setFromObject(child).applyMatrix4(toScene);
      if (box.isEmpty()) {
        continue;
      }
      box.getCenter(centre);
      objects.set(child.name, child);
      centres.push({ name: child.name, centre: { x: centre.x, y: centre.y, z: centre.z } });
    }
  }
  const out = new Map<string, Object3D[]>();
  for (const [id, names] of nodesByPart(centres, parts)) {
    out.set(
      id,
      names.flatMap((n) => {
        const o = objects.get(n);
        return o === undefined ? [] : [o];
      }),
    );
  }
  return out;
}
