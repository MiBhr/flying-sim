// What the engine panel shows, per engine, from the aircraft's state (pure: no rendering).

import type { Airframe } from '../flight/airframe.js';
import type { CockpitControls } from '../flight/cockpit.js';
import { damagedAirframe } from '../flight/damage/damaged-airframe.js';
import type { AircraftStateData, FlightOutputs } from '../flight/state.js';
import { GEAR_DOWN, type GearState } from '../flight/subsystems/gear.js';
import type { PistonEngineState } from '../flight/subsystems/piston-engine.js';

export interface EngineRow {
  readonly label: string;
  /** BROKEN: its propeller or its mount broke off (damage model). */
  readonly mode: 'OFF' | 'CRANKING' | 'RUNNING' | 'BROKEN';
  readonly rpm: string;
  readonly throttle: string;
  readonly magnetos: 'ON' | 'OFF';
  readonly starter: boolean;
  readonly thrust: string;
  /** Constant-speed propellers only. */
  readonly propPitch: string | undefined;
}

const RAD_S_TO_RPM = 60 / (2 * Math.PI);

export function engineReadout(airframe: Airframe, state: AircraftStateData): EngineRow[] {
  const damaged = damagedAirframe(airframe, new Set(state.damage.broken)).airframe;
  return airframe.engines.map((e, i) => {
    const s = state.subsystems[`engine_${i + 1}`] as PistonEngineState | undefined;
    const constantSpeed = e.data.prop.pitch === 'constant_speed';
    return {
      label: `Engine ${i + 1}`,
      mode:
        damaged.engines[i]?.broken === true
          ? 'BROKEN'
          : s === undefined
            ? 'OFF'
            : (s.mode.toUpperCase() as EngineRow['mode']),
      rpm: Math.round((s?.shaftRadS ?? 0) * RAD_S_TO_RPM).toString(),
      throttle: `${Math.round((state.cockpit.throttle[i] ?? 0) * 100)} %`,
      magnetos: state.cockpit.magnetos[i] === true ? 'ON' : 'OFF',
      starter: state.cockpit.starter[i] === true,
      thrust: `${Math.round(s?.thrustN ?? 0)} N`,
      propPitch: constantSpeed ? `${(s?.pitchM ?? 0).toFixed(2)} m` : undefined,
    };
  });
}

/** Indicated airspeed, km/h. */
export function speedReadout(outputs: FlightOutputs): string {
  return `${Math.round(outputs.iasMs * 3.6)} km/h`;
}

/** Altitude of the centre of mass above sea level, m. */
export function altitudeReadout(outputs: FlightOutputs): string {
  return `${Math.round(outputs.altitudeM)} m`;
}

/**
 * The wheel brakes: the parking brake (set on a ground start, released by the brake key), held or
 * off; undefined for aircraft without brakes.
 */
export function brakesReadout(airframe: Airframe, cockpit: CockpitControls): string | undefined {
  if (!airframe.data.gear.brakes) {
    return undefined;
  }
  if (cockpit.parkingBrake) {
    return 'PARKING — press B';
  }
  return cockpit.brakes > 0 ? 'ON' : 'off';
}

/** The retractable gear: up (with the key that lowers it), down, or moving; undefined if fixed. */
export function gearReadout(airframe: Airframe, state: AircraftStateData): string | undefined {
  if (!airframe.fsim.gear.retractable) {
    return undefined;
  }
  const gear = (state.subsystems.gear as GearState | undefined) ?? GEAR_DOWN;
  switch (gear.mode) {
    case 'up_locked':
      return 'UP — press G';
    case 'down_locked':
      return 'DOWN';
    default:
      return `${gear.mode} ${Math.round(gear.extension * 100)} %`;
  }
}
