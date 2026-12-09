// Loads what the flight model needs from an aircraft's two shipped files: the physics fsim and
// node positions from `<id>.glb`, the `COL_Hull` contact points from `<id>_colliders.glb`.

import type { Vec3 } from '@usf/core';
import { type FsimPhysics, parsePhysicsFsim } from './fsim.js';
import { meshPositions, nodePositions, readGlb } from './glb.js';

export interface LoadedAircraftFiles {
  readonly fsim: FsimPhysics;
  /** Named node origins in the model frame (origin = centre of mass). */
  readonly nodes: ReadonlyMap<string, Vec3>;
  /** Unique `COL_Hull` vertices, model frame. */
  readonly hull: readonly Vec3[];
  /** Every hull point inside `fsim.boundsM` widened by the hull tolerance (spec §6.9). */
  readonly hullValid: boolean;
}

export function parseAircraftFiles(model: Uint8Array, colliders: Uint8Array): LoadedAircraftFiles {
  const visual = readGlb(model);
  const root = visual.json.nodes.find((n) => n.extras?.fsim !== undefined);
  const fsim = parsePhysicsFsim(root?.extras);
  const hull = meshPositions(readGlb(colliders), 'COL_Hull');
  const tol = fsim.colliders.hullToleranceM;
  const { min, max } = fsim.boundsM;
  const hullValid = hull.every(
    (p) =>
      p.x >= min.x - tol &&
      p.x <= max.x + tol &&
      p.y >= min.y - tol &&
      p.y <= max.y + tol &&
      p.z >= min.z - tol &&
      p.z <= max.z + tol,
  );
  return { fsim, nodes: nodePositions(visual.json), hull, hullValid };
}

/** Browser loader: fetches `/models/<id>/<id>.glb` and `_colliders.glb`. */
export async function fetchAircraftFiles(id: string): Promise<LoadedAircraftFiles> {
  const get = async (url: string): Promise<Uint8Array> => {
    const response = await fetch(url);
    if (!response.ok) {
      throw new Error(`${url}: HTTP ${response.status}`);
    }
    return new Uint8Array(await response.arrayBuffer());
  };
  const files = parseAircraftFiles(
    await get(`/models/${id}/${id}.glb`),
    await get(`/models/${id}/${id}_colliders.glb`),
  );
  if (!files.hullValid) {
    console.warn(
      `${id}: COL_Hull reaches outside the airframe bounds; re-export the colliders file (ground contact will be wrong)`,
    );
  }
  return files;
}
