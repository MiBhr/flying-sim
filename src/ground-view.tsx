// What the ground is drawn with where the tileset has aerial photographs (USF ADR 0022): the
// photographs or the plain textures, chosen on screen and changed while flying.

import { type ReactNode, useSyncExternalStore } from 'react';

/**
 * Aerial photographs are pale from the air they were taken through: that light is taken off and the
 * colours are strengthened (USF ADR 0022 §14). Chosen by eye round Jelenia Góra, Bogatynia and Liberec.
 */
export const PHOTOGRAPH_COLOUR = { haze: 0.02, saturation: 1.3 };

let photographs = true;
const listeners = new Set<() => void>();

export function showPhotographs(on: boolean): void {
  photographs = on;
  for (const listener of listeners) {
    listener();
  }
}

/** True while photographs are chosen. */
export function usePhotographs(): boolean {
  return useSyncExternalStore(
    (listener) => {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    () => photographs,
    () => photographs,
  );
}

export function GroundPicker(): ReactNode {
  const on = usePhotographs();
  return (
    <label className="picker">
      Ground{' '}
      <select
        value={on ? 'photographs' : 'textures'}
        onChange={(e) => showPhotographs(e.target.value === 'photographs')}
      >
        <option value="photographs">Photographs</option>
        <option value="textures">Textures</option>
      </select>
    </label>
  );
}
