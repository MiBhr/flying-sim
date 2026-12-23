// What the b25's instruments show, from the aircraft's state (pure: no rendering), in the units of
// the American dials: miles per hour, feet, inches of mercury, US gallons.

import type { Quat } from '@usf/core';
import type { PistonEngineData } from '../../flight/aircraft-data.js';
import { isa } from '../../flight/atmosphere.js';
import { bodyToWorld } from '../../flight/math.js';
import type { AircraftStateData } from '../../flight/state.js';
import { blowerGearAt, type PistonEngineState } from '../../flight/subsystems/piston-engine.js';
import { FLIGHT_DATA, REDUCTION_GEAR } from './flight.js';

const DEG = Math.PI / 180;
const MPH_MS = 0.44704;
const FOOT_M = 0.3048;
const PA_PER_INHG = 3386.39;
const GALLON_L = 3.785411784;
/** Aviation gasoline, kg/l (6.0 lb per US gallon, as the weight table has it). */
const FUEL_KG_L = 0.719;
/** Manifold pressure at take-off power [training manual] and with the throttle closed (assumed), inHg. */
const MAP_TAKEOFF = 44.3;
const MAP_IDLE = 13;
/** Turn of the needle's full mark, rad/s: a standard-rate turn, 3° a second. */
const STANDARD_TURN_RAD_S = 3 * DEG;

const ENGINE = FLIGHT_DATA.engines[0] as PistonEngineData;

/** Supercharger gear in use at this altitude: 0 low, 1 high. */
export function blowerGear(altitudeM: number): number {
  return blowerGearAt(ENGINE, isa(altitudeM).densityKgM3);
}

/** Manifold pressure, inHg: the outside air's with the engine stopped. */
export function manifoldPressureInHg(
  running: boolean,
  throttle: number,
  altitudeM: number,
): number {
  const outside = pressureInHg(altitudeM);
  if (!running) {
    return outside;
  }
  // above its critical altitude the blower gives less; the pressure falls with the air's
  const law = ENGINE.altitudeLaw;
  const gears = typeof law === 'object' && 'blowerGears' in law ? law.blowerGears : [];
  const critical = gears[blowerGear(altitudeM)]?.ratedAltitudeM ?? 0;
  const share = Math.min(1, outside / pressureInHg(critical));
  return MAP_IDLE + (MAP_TAKEOFF * share - MAP_IDLE) * throttle;
}

function pressureInHg(altitudeM: number): number {
  const air = isa(altitudeM);
  return (air.densityKgM3 * 287.053 * (air.speedOfSoundMs ** 2 / (1.4 * 287.053))) / PA_PER_INHG;
}

/** Outside air temperature, °C. */
function airTemperatureC(altitudeM: number): number {
  return isa(altitudeM).speedOfSoundMs ** 2 / (1.4 * 287.053) - 273.15;
}

/**
 * The values of the model's instruments, by `quantity` of its `extras.fsim`. `yawRateRadS`: rate
 * of turn about the world's vertical (+ left). Temperatures and pressures of the engines are the
 * middle of the green arcs while they run (assumed: the simulator does not model them).
 */
export function instrumentReadings(
  state: AircraftStateData,
  rotation: Quat,
  yawRateRadS: number,
  time: Date,
): Readonly<Record<string, number>> {
  const { outputs, cockpit } = state;
  const nose = bodyToWorld(rotation, { x: 0, y: 0, z: -1 });
  const right = bodyToWorld(rotation, { x: 1, y: 0, z: 0 });
  const up = bodyToWorld(rotation, { x: 0, y: 1, z: 0 });
  const airC = airTemperatureC(outputs.altitudeM);
  const minute = time.getMinutes() + time.getSeconds() / 60;
  const flap = Object.entries(outputs.deflectionsRad).find(([k]) => k.startsWith('Flap_'));
  const engines = [0, 1].map((i) => {
    const s = state.subsystems[`engine_${i + 1}`] as PistonEngineState | undefined;
    return {
      running: s?.mode === 'running',
      rpm: (outputs.rpm[i] ?? 0) / REDUCTION_GEAR,
      fuelKg: (ENGINE.fuel?.kg ?? 0) - (s?.fuelUsedKg ?? 0),
      throttle: cockpit.throttle[i] ?? 0,
    };
  });
  const turning = engines.some((e) => e.rpm > 400);
  const perEngine = engines.flatMap((e, i) => {
    const warm = (running: number) => (e.running ? running : airC);
    return [
      [
        `manifold_pressure_inhg_${i + 1}`,
        manifoldPressureInHg(e.running, e.throttle, outputs.altitudeM),
      ],
      [`engine_rpm_${i + 1}`, e.rpm],
      [`oil_pressure_psi_${i + 1}`, 85 * Math.min(1, e.rpm / 1200)],
      [`oil_temperature_c_${i + 1}`, warm(75)],
      [`cylinder_temperature_c_${i + 1}`, warm(170 + 50 * e.throttle)],
      [`fuel_pressure_psi_${i + 1}`, e.running ? 6.5 : 0],
      [`carburettor_temperature_c_${i + 1}`, airC],
      [`fuel_main_gal_${i + 1}`, e.fuelKg / FUEL_KG_L / GALLON_L],
      [`fuel_aux_gal_${i + 1}`, 0],
    ] as const;
  });
  return {
    airspeed_mph: outputs.iasMs / MPH_MS,
    altitude_ft: outputs.altitudeM / FOOT_M,
    vertical_speed_fpm: (outputs.verticalSpeedMs / FOOT_M) * 60,
    turn_rate_std: -yawRateRadS / STANDARD_TURN_RAD_S,
    heading_deg: (Math.atan2(nose.x, -nose.z) / DEG + 360) % 360,
    pitch_deg: Math.asin(Math.min(1, Math.max(-1, nose.y))) / DEG,
    roll_deg: Math.atan2(-right.y, up.y) / DEG,
    clock_hours: (time.getHours() % 12) + minute / 60,
    clock_minutes: minute,
    suction_inhg: turning ? 4 : 0,
    hydraulic_pressure_psi: turning ? 1050 : 0,
    air_temperature_c: airC,
    flaps_deg: (flap?.[1] ?? 0) / DEG,
    ...Object.fromEntries(perEngine),
  };
}
