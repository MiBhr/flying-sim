// The cover shown until the terrain layer has drawn the ground round the aircraft at its finest
// level. `waitForGuard` (src/terrain.ts) waits for the tile data only; the layer then builds the
// chunk meshes and map strips over many frames, and says when it is done (`TerrainLayer` `onReady`,
// USF ADR 0021 §8).

import { type ReactNode, useEffect, useSyncExternalStore } from 'react';

/** The cover never stays longer than this, ms (a tile that fails to load must not hide the world). */
const GIVE_UP_MS = 20_000;

let covered = true;
const listeners = new Set<() => void>();
export function uncover(): void {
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

export function TerrainCover(): ReactNode {
  const shown = useSyncExternalStore(
    subscribe,
    () => covered,
    () => covered,
  );
  useEffect(() => {
    const timer = setTimeout(uncover, GIVE_UP_MS);
    return () => clearTimeout(timer);
  }, []);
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
