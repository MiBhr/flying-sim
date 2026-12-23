// Which aircraft the simulator flies: chosen with `?aircraft=<id>` in the page address, so the
// world, loop and renderer registry are built once per page load for exactly one model.

export const AIRCRAFT = [
  { id: 'fokker_ev_stec', label: 'Fokker E.V' },
  { id: 'albatros_b2', label: 'Albatros B.IIa "Ada"' },
  { id: 'fokker_d7', label: 'Fokker D.VII 22.04' },
  { id: 'bristol_f2b', label: 'Bristol F.2B Fighter' },
  { id: 'pzl_los', label: 'PZL.37B Łoś' },
  { id: 'fa50', label: 'KAI FA-50GF' },
  { id: 'f35', label: 'Lockheed Martin F-35A "Husarz"' },
  { id: 'mig29', label: 'MiG-29A' },
  { id: 'cessna172', label: 'Cessna 172S Skyhawk SP' },
  { id: 'b25', label: 'B-25J Mitchell "Maid in the Shade"' },
] as const;

export type AircraftId = (typeof AIRCRAFT)[number]['id'];

export const DEFAULT_AIRCRAFT: AircraftId = 'fokker_d7';

/**
 * Where the aircraft starts: on its wheels at its field (src/home.ts) with ?start=ground, in level
 * flight above it with ?start=air; without either, as is usual for the aircraft (`usual`).
 */
export function startFromSearch(
  search: string,
  usual: 'air' | 'ground' = 'ground',
): 'air' | 'ground' {
  const asked = new URLSearchParams(search).get('start');
  return asked === 'air' || asked === 'ground' ? asked : usual;
}

const QUERY_KEY = 'aircraft';

function isAircraftId(value: string): value is AircraftId {
  return AIRCRAFT.some((a) => a.id === value);
}

/** The aircraft named by `?aircraft=` in `search`; the default when missing or unknown. */
export function aircraftFromSearch(search: string): AircraftId {
  const value = new URLSearchParams(search).get(QUERY_KEY);
  return value !== null && isAircraftId(value) ? value : DEFAULT_AIRCRAFT;
}

/** `search` with `?aircraft=` set to `id`, other parameters kept. */
export function searchWithAircraft(search: string, id: AircraftId): string {
  const params = new URLSearchParams(search);
  params.set(QUERY_KEY, id);
  return `?${params.toString()}`;
}
