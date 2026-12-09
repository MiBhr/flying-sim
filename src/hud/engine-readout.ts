// What the engine panel shows, per engine, from the aircraft's state (pure: no rendering).

import type { Airframe } from '../flight/airframe.js';
import type { AircraftStateData, FlightOutputs } from '../flight/state.js';
import type { PistonEngineState } from '../flight/subsystems/piston-engine.js';

export interface EngineRow {
  readonly label: string;
  readonly mode: 'OFF' | 'CRANKING' | 'RUNNING';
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
  return airframe.engines.map((e, i) => {
    const s = state.subsystems[`engine_${i + 1}`] as PistonEngineState | undefined;
    const constantSpeed = e.data.prop.pitch === 'constant_speed';
    return {
      label: `Engine ${i + 1}`,
      mode: s === undefined ? 'OFF' : (s.mode.toUpperCase() as EngineRow['mode']),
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
