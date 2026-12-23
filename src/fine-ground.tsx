// Whether the ground near the airfields is as fine as measured (USF ADR 0024) or only as fine as the
// terrain tiles, which is faster. The wheels stand on the same ground, so it is not changed in flight:
// the choice is in the page address (?off=fine) and loads the page again.

import type { ReactNode } from 'react';

const FINE = 'fine';

/** Parts of the scene left out with `?off=a,b`. */
export function switchedOff(search: string): Set<string> {
  const off = new URLSearchParams(search).get('off') ?? '';
  return new Set(off.split(',').filter((part) => part !== ''));
}

/** `search` with the fine ground on or off, everything else kept. */
export function searchWithFineGround(search: string, on: boolean): string {
  const params = new URLSearchParams(search);
  const off = switchedOff(search);
  if (on) {
    off.delete(FINE);
  } else {
    off.add(FINE);
  }
  if (off.size === 0) {
    params.delete('off');
  } else {
    params.set('off', [...off].join(','));
  }
  const text = params.toString();
  return text === '' ? '' : `?${text}`;
}

export function FineGroundPicker(): ReactNode {
  const { search } = window.location;
  return (
    <label className="picker">
      Terrain{' '}
      <select
        value={switchedOff(search).has(FINE) ? 'simple' : 'detailed'}
        onChange={(e) => {
          window.location.search = searchWithFineGround(search, e.target.value === 'detailed');
        }}
      >
        <option value="detailed">Detailed</option>
        <option value="simple">Simple (faster)</option>
      </select>
    </label>
  );
}
