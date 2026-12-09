// Flight status (spec §6.9, §7.4): flying ⇄ on_ground → crashed, derived from the contacts after
// each physics step. `crashed` is sticky until reset. It only observes.

import type { AircraftFlightData } from './aircraft-data.js';
import type { Contact } from './model.js';
import type { FlightStatus } from './state.js';
import type { GearMode } from './subsystems/gear.js';

const DEFAULT_AIRFRAME_IMPACT_MS = 2;
const DEFAULT_GEAR_SINK_MS = 3;
const GEAR_OVERLOAD_FACTOR = 2;

export function nextStatus(
  prev: FlightStatus,
  contacts: readonly Contact[],
  gearMode: GearMode,
  data: AircraftFlightData,
): FlightStatus {
  if (prev.mode === 'crashed') {
    return prev;
  }
  const impact = data.crash?.airframeImpactMs ?? DEFAULT_AIRFRAME_IMPACT_MS;
  const sink = data.crash?.gearSinkMs ?? DEFAULT_GEAR_SINK_MS;
  if (contacts.some((c) => c.kind === 'hull' && -c.normalSpeedMs > impact)) {
    return { mode: 'crashed', reason: 'airframe_impact' };
  }
  if (contacts.some((c) => c.kind === 'gear' && -c.normalSpeedMs > sink)) {
    return { mode: 'crashed', reason: 'hard_landing' };
  }
  if (
    contacts.some(
      (c) => c.kind === 'gear' && c.bottomed === true && (c.overload ?? 0) > GEAR_OVERLOAD_FACTOR,
    )
  ) {
    return { mode: 'crashed', reason: 'gear_overload' };
  }
  if (contacts.length > 0 && gearMode !== 'down_locked') {
    return { mode: 'crashed', reason: 'gear_up_landing' };
  }
  return contacts.length > 0 ? { mode: 'on_ground' } : { mode: 'flying' };
}
