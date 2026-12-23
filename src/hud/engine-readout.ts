// What the engine panel shows, per engine, from the aircraft's state (pure: no rendering).

import { isTurbofan, type PistonEngineData } from '../flight/aircraft-data.js';
import type { Airframe } from '../flight/airframe.js';
import type { CockpitControls } from '../flight/cockpit.js';
import { damagedAirframe } from '../flight/damage/damaged-airframe.js';
import type { AircraftStateData, FlightOutputs } from '../flight/state.js';
import type { BrakeChuteState } from '../flight/subsystems/brake-chute.js';
import { GEAR_DOWN, type GearState } from '../flight/subsystems/gear.js';
import type { PistonEngineState } from '../flight/subsystems/piston-engine.js';
import type { TurbofanState } from '../flight/subsystems/turbofan.js';

export interface EngineRow {
  readonly label: string;
  /** BROKEN: its propeller or its mount broke off (damage model). */
  readonly mode: 'OFF' | 'CRANKING' | 'RUNNING' | 'BROKEN';
  readonly starter: boolean;
  /** Label and value, in the order they are shown. */
  readonly rows: readonly (readonly [label: string, value: string])[];
}

/** What the throttle lever asks of a jet: a share of dry thrust, or a stage of afterburner. */
export function jetThrottleText(lever: number, militaryLever: number): string {
  if (lever > militaryLever + 1e-6) {
    return `AB ${Math.round(((lever - militaryLever) / (1 - militaryLever)) * 100)} %`;
  }
  return lever > militaryLever - 1e-6 ? 'MIL' : `${Math.round((lever / militaryLever) * 100)} %`;
}

/** How the propeller's blades stand, for the propellers the pilot can set. */
function pitchRow(
  data: PistonEngineData,
  piston: PistonEngineState | undefined,
  feathered: boolean,
): EngineRow['rows'] {
  const pitchM = piston?.pitchM ?? 0;
  switch (data.prop.pitch) {
    case 'fixed':
      return [];
    case 'constant_speed':
      return [['Prop pitch', feathered ? 'feathered' : `${pitchM.toFixed(2)} m`]];
    case 'two_position':
      return [
        [
          'Prop pitch',
          pitchM <= data.prop.pitchM
            ? 'fine'
            : pitchM >= data.prop.coarsePitchM
              ? 'coarse'
              : 'changing',
        ],
      ];
  }
}

const RAD_S_TO_RPM = 60 / (2 * Math.PI);

export function engineReadout(airframe: Airframe, state: AircraftStateData): EngineRow[] {
  const damaged = damagedAirframe(airframe, new Set(state.damage.broken)).airframe;
  return airframe.engines.map((e, i) => {
    const s = state.subsystems[`engine_${i + 1}`] as PistonEngineState | TurbofanState | undefined;
    const lever = state.cockpit.throttle[i] ?? 0;
    const master = state.cockpit.magnetos[i] === true ? 'ON' : 'OFF';
    const thrust = Math.round(s?.thrustN ?? 0);
    let rows: EngineRow['rows'];
    if (isTurbofan(e.data)) {
      const jet = s as TurbofanState | undefined;
      const burning = jet?.afterburner ?? 0;
      rows = [
        ['RPM', `${Math.round((jet?.speed ?? 0) * 100)} %`],
        ['Throttle', jetThrottleText(lever, e.data.militaryLever)],
        ['Afterburner', burning > 0 ? `${Math.round(burning * 100)} %` : 'off'],
        ['Master', master],
        ['Thrust', `${(thrust / 1000).toFixed(1)} kN`],
        ['Fuel', `${Math.round(e.data.fuelKg - (jet?.fuelUsedKg ?? 0))} kg`],
        ['Fuel flow', `${Math.round((jet?.fuelFlowKgS ?? 0) * 60)} kg/min`],
      ];
    } else {
      const piston = s as PistonEngineState | undefined;
      rows = [
        [
          'RPM',
          Math.round(
            ((piston?.shaftRadS ?? 0) * RAD_S_TO_RPM) / (e.data.reductionGear ?? 1),
          ).toString(),
        ],
        ['Throttle', `${Math.round(lever * 100)} %`],
        ['Magnetos', master],
        ['Thrust', `${thrust} N`],
        ...pitchRow(e.data, piston, state.cockpit.feathered?.[i] === true),
        ...(e.data.fuel === undefined
          ? []
          : [['Fuel', `${Math.round(e.data.fuel.kg - (piston?.fuelUsedKg ?? 0))} kg`] as const]),
      ];
    }
    return {
      label: `Engine ${i + 1}`,
      mode:
        damaged.engines[i]?.broken === true
          ? 'BROKEN'
          : s === undefined
            ? 'OFF'
            : (s.mode.toUpperCase() as EngineRow['mode']),
      starter: state.cockpit.starter[i] === true || (isTurbofan(e.data) && s?.mode === 'cranking'),
      rows,
    };
  });
}

/** Mach number and load factor, shown where the airframe flies in compressible flow. */
export function machReadout(airframe: Airframe, outputs: FlightOutputs): string | undefined {
  return airframe.data.compressibility === undefined
    ? undefined
    : `M ${outputs.mach.toFixed(2)} · ${outputs.loadFactor.toFixed(1)} g`;
}

/** The airbrakes: out (with the key that shuts them) or in; undefined without them. */
export function airbrakeReadout(cockpit: CockpitControls): string | undefined {
  return cockpit.airbrake === undefined ? undefined : cockpit.airbrake > 0 ? 'OUT — T' : 'in';
}

/** The brake parachute; undefined without one. */
export function chuteReadout(state: AircraftStateData): string | undefined {
  const chute = state.subsystems.brake_chute as BrakeChuteState | undefined;
  if (state.cockpit.brakeChute === undefined || chute === undefined) {
    return undefined;
  }
  return chute.mode === 'stowed'
    ? 'stowed — P'
    : chute.mode === 'open'
      ? 'OPEN — P drops it'
      : state.cockpit.brakeChute === 'dropped'
        ? 'dropped'
        : 'TORN OFF';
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
