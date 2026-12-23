// What the ground is drawn with where the tileset has aerial photographs (USF ADR 0022): the
// photographs or the plain textures, chosen on screen and changed while flying.

import { type ReactNode, useSyncExternalStore } from 'react';

/**
 * Aerial photographs are pale from the air they were taken through: that light is taken off and the
 * colours are strengthened (USF ADR 0022 §14). Chosen by eye round Jelenia Góra, Bogatynia and Liberec.
 */
export const PHOTOGRAPH_COLOUR = { haze: 0.02, saturation: 1.3 };

/** How the ground is drawn: photographs with grass and soil close by, photographs alone, or textures. */
export type GroundView = 'detailed' | 'photographs' | 'textures';

let view: GroundView = 'detailed';
const listeners = new Set<() => void>();

export function showGround(next: GroundView): void {
  view = next;
  for (const listener of listeners) {
    listener();
  }
}

export function useGroundView(): GroundView {
  return useSyncExternalStore(
    (listener) => {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    () => view,
    () => view,
  );
}

export function GroundPicker(): ReactNode {
  return (
    <label className="picker">
      Ground{' '}
      <select value={useGroundView()} onChange={(e) => showGround(e.target.value as GroundView)}>
        <option value="detailed">Photographs + grass</option>
        <option value="photographs">Photographs (faster)</option>
        <option value="textures">Textures</option>
      </select>
    </label>
  );
}
