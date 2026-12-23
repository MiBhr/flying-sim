// What the pzl_los's instruments show, from the aircraft's state (pure: no rendering), in the
// units of the Polish dials: km/h, metres, metres a second, centimetres of mercury, litres.

import type { Quat } from '@usf/core';
import type { PistonEngineData } from '../../flight/aircraft-data.js';
import { isa } from '../../flight/atmosphere.js';
import { bodyToWorld } from '../../flight/math.js';
import type { AircraftStateData } from '../../flight/state.js';
import type { PistonEngineState } from '../../flight/subsystems/piston-engine.js';
import { FLIGHT_DATA, REDUCTION_GEAR } from './flight.js';

const DEG = Math.PI / 180;
const PA_PER_CMHG = 1333.22;
const GAS_CONSTANT = 287.053;
/** Fuel, kg/l (945 kg in tanks of 1,246 l). */
const FUEL_KG_L = 945 / 1246;
/** Manifold pressure at take-off power and with the throttle closed, cmHg (assumed). */
const MANIFOLD_FULL = 97;
const MANIFOLD_IDLE = 42;
/** The turn needle's mark 1, rad/s: a standard-rate turn, 3° a second. */
const STANDARD_TURN_RAD_S = 3 * DEG;
/** Arc of the ball's glass tube to either side of its middle, deg. */
const BALL_ARC_DEG = 21;

const ENGINE = FLIGHT_DATA.engines[0] as PistonEngineData;

/** Outside air temperature, °C. */
function airTemperatureC(altitudeM: number): number {
  return isa(altitudeM).speedOfSoundMs ** 2 / (1.4 * GAS_CONSTANT) - 273.15;
}

function pressureCmHg(altitudeM: number): number {
  const kelvin = airTemperatureC(altitudeM) + 273.15;
  return (isa(altitudeM).densityKgM3 * GAS_CONSTANT * kelvin) / PA_PER_CMHG;
}

/** Manifold pressure, cmHg: the outside air's with the engine stopped. */
export function manifoldPressureCmHg(
  running: boolean,
  throttle: number,
  altitudeM: number,
): number {
  const outside = pressureCmHg(altitudeM);
  if (!running) {
    return outside;
  }
  // above its rated altitude the blower gives less; the pressure falls with the air's
  const law = ENGINE.altitudeLaw;
  const rated = typeof law === 'object' && 'ratedAltitudeM' in law ? law.ratedAltitudeM : 0;
  const full = MANIFOLD_FULL * Math.min(1, outside / pressureCmHg(rated));
  return MANIFOLD_IDLE + (full - MANIFOLD_IDLE) * throttle;
}

/**
 * Where the ball rests in its tube, −1 (left end) to 1: it hangs along the force that holds the
 * aircraft up, all of its loads but gravity.
 */
export function ballPosition(loads: AircraftStateData['outputs']['loads']): number {
  let right = 0;
  let up = 0;
  for (const l of loads) {
    right += l.forceBodyN.x;
    up += l.forceBodyN.y;
  }
  if (Math.hypot(right, up) < 1) {
    return 0;
  }
  return Math.min(1, Math.max(-1, Math.atan2(-right, Math.abs(up)) / (BALL_ARC_DEG * DEG)));
}

/**
 * The values of the model's instruments, by `quantity` of its `extras.fsim`. `yawRateRadS`: rate
 * of turn about the world's vertical (+ left). Temperatures and pressures of the engines are
 * ordinary working values while they run (assumed: the simulator does not model them).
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
  const engines = [0, 1].map((i) => {
    const s = state.subsystems[`engine_${i + 1}`] as PistonEngineState | undefined;
    return {
      running: s?.mode === 'running',
      rpm: (outputs.rpm[i] ?? 0) / REDUCTION_GEAR,
      fuelKg: (ENGINE.fuel?.kg ?? 0) - (s?.fuelUsedKg ?? 0),
      throttle: cockpit.throttle[i] ?? 0,
    };
  });
  const perEngine = engines.flatMap(
    (e, i) =>
      [
        [
          `manifold_pressure_cmhg_${i + 1}`,
          manifoldPressureCmHg(e.running, e.throttle, outputs.altitudeM),
        ],
        [`engine_rpm_${i + 1}`, e.rpm],
        [`oil_pressure_${i + 1}`, 5.6 * Math.min(1, e.rpm / 1200)],
        [`oil_temperature_${i + 1}`, e.running ? 70 : airC],
        [`fuel_pressure_${i + 1}`, e.running ? 0.25 : 0],
      ] as const,
  );
  return {
    airspeed_kmh: outputs.iasMs * 3.6,
    altitude_m: outputs.altitudeM,
    vertical_speed_ms: outputs.verticalSpeedMs,
    turn_rate_std: -yawRateRadS / STANDARD_TURN_RAD_S,
    sideslip_ball: ballPosition(outputs.loads),
    heading_deg: (Math.atan2(nose.x, -nose.z) / DEG + 360) % 360,
    pitch_deg: Math.asin(Math.min(1, Math.max(-1, nose.y))) / DEG,
    roll_deg: Math.atan2(-right.y, up.y) / DEG,
    clock_hours: (time.getHours() % 12) + minute / 60,
    clock_minutes: minute,
    suction_cmhg: engines.some((e) => e.rpm > 800) ? 10 : 0,
    air_temperature_c: airC,
    fuel_l: engines.reduce((sum, e) => sum + e.fuelKg, 0) / FUEL_KG_L,
    flaps_deg: (outputs.deflectionsRad.Flap_Inner_R ?? 0) / DEG,
    ...Object.fromEntries(perEngine),
  };
}
