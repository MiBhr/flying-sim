// The cover shown until the terrain layer has drawn the ground round the aircraft at its finest
// level. `waitForGuard` (src/terrain.ts) waits for the tile data only; the layer then builds the
// chunk meshes and map strips over many frames (a few a frame, a level at a time), and until it
// has, the first frames show sky and no ground.

import { useFrame } from '@react-three/fiber';
import { type ReactNode, useSyncExternalStore } from 'react';
import type { Object3D } from 'three';

/** Frames the finest level must stay drawn, so that a chunk waiting for its roads is not taken for done. */
const STABLE_FRAMES = 8;
/** The cover never stays longer than this, ms (a failure to reach the level must not hide the world). */
const GIVE_UP_MS = 20_000;

let covered = true;
const listeners = new Set<() => void>();
function uncover(): void {
  if (!covered) {
    return;
  }
  covered = false;
  for (const listener of listeners) {
    listener();
  }
}
function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** Number of drawn chunks at `level` or finer under the terrain layer's group. */
export function finestDrawn(root: Object3D, level: number): number {
  const group = root.getObjectByName('usf-terrain');
  if (group === undefined) {
    return 0;
  }
  let n = 0;
  for (const child of group.children) {
    const chunk = child.userData.chunk as { level: number } | undefined;
    if (child.visible && chunk !== undefined && chunk.level >= level) {
      n++;
    }
  }
  return n;
}

/** Inside the `SimulationView`: uncovers the page once the ground is drawn at `level`. */
export function TerrainReadyProbe({ level }: { readonly level: number }): ReactNode {
  let stable = 0;
  const since = performance.now();
  useFrame(({ scene }) => {
    if (!covered) {
      return;
    }
    stable = finestDrawn(scene, level) > 0 ? stable + 1 : 0;
    if (stable >= STABLE_FRAMES || performance.now() - since > GIVE_UP_MS) {
      uncover();
    }
  });
  return null;
}

export function TerrainCover(): ReactNode {
  const shown = useSyncExternalStore(
    subscribe,
    () => covered,
    () => covered,
  );
  return (
    <div
      aria-hidden={!shown}
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 10,
        display: 'grid',
        placeItems: 'center',
        background: '#87a6c4',
        color: '#fff',
        font: '16px system-ui, sans-serif',
        opacity: shown ? 1 : 0,
        pointerEvents: shown ? 'auto' : 'none',
        transition: 'opacity 0.4s',
      }}
    >
      Loading terrain…
    </div>
  );
}
