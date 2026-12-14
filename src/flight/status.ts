// Flight status (spec §6.9, §7.4): flying ⇄ on_ground → crashed, derived from the contacts after
// each physics step. `crashed` is sticky until reset. It only observes.

import type { AircraftFlightData } from './aircraft-data.js';
import type { Contact } from './model.js';
import type { FlightStatus } from './state.js';
import type { GearMode } from './subsystems/gear.js';

const DEFAULT_AIRFRAME_IMPACT_MS = 2;

/** The fuselage's load this step and what it can take (damage model spec §5). */
export interface FuselageLoad {
  readonly loadN: number;
  readonly ultimateN: number;
}

/**
 * With a damage model (`fuselage` given) the aircraft is crashed only when the fuselage itself
 * fails: its load exceeds n_ult × the weight (damage model spec §5); broken gear, wings or
 * propellers are left to the physics. Without one, the rules of spec §6.9 apply.
 */
export function nextStatus(
  prev: FlightStatus,
  contacts: readonly Contact[],
  gearMode: GearMode,
  data: AircraftFlightData,
  fuselage?: FuselageLoad,
): FlightStatus {
  if (prev.mode === 'crashed') {
    return prev;
  }
  if (fuselage !== undefined) {
    if (fuselage.loadN > fuselage.ultimateN) {
      // damage model §9: against a building or a tree it is a collision
      return {
        mode: 'crashed',
        reason: contacts.some((c) => c.kind === 'obstacle') ? 'collision' : 'airframe_impact',
      };
    }
    return contacts.some((c) => c.kind !== 'obstacle') ? { mode: 'on_ground' } : { mode: 'flying' };
  }
  const impact = data.crash?.airframeImpactMs ?? DEFAULT_AIRFRAME_IMPACT_MS;
  if (contacts.some((c) => c.kind === 'hull' && -c.normalSpeedMs > impact)) {
    return { mode: 'crashed', reason: 'airframe_impact' };
  }
  // a gear leg breaks under a load past its ultimate load, not at a set sink speed: what it can
  // take follows from its spring, damper and travel (amended 2026-12-13)
  if (contacts.some((c) => c.kind === 'gear' && (c.overload ?? 0) >= 1)) {
    return { mode: 'crashed', reason: 'gear_overload' };
  }
  if (contacts.length > 0 && gearMode !== 'down_locked') {
    return { mode: 'crashed', reason: 'gear_up_landing' };
  }
  return contacts.length > 0 ? { mode: 'on_ground' } : { mode: 'flying' };
}
