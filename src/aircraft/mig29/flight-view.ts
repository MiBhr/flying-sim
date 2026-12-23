// What the mig29's instruments and displays show, from the aircraft's state (pure: no rendering), in the units
// of the Polish aircraft after their refit: knots and feet; fuel in kilograms.

import type { Quat, Vec3 } from '@usf/core';
import { bodyToWorld, worldToBody } from '../../flight/math.js';
import type { AircraftStateData } from '../../flight/state.js';
import type { BrakeChuteState } from '../../flight/subsystems/brake-chute.js';
import type { TurbofanState } from '../../flight/subsystems/turbofan.js';
import { FLIGHT_DATA } from './flight.js';

const KNOT_MS = 0.514444;
const FOOT_M = 0.3048;
/** Turbine gas temperature at idle and at full dry power, °C (assumed: typical of the class). */
const EGT_IDLE_C = 420;
const EGT_FULL_C = 780;

export interface FlightView {
  readonly speedKt: number;
  readonly altitudeFt: number;
  readonly verticalFtMin: number;
  readonly mach: number;
  readonly loadFactor: number;
  readonly alphaDeg: number;
  /** Degrees clockwise from true north, [0, 360). */
  readonly headingDeg: number;
  readonly pitchDeg: number;
  /** Right wing down positive. */
  readonly rollDeg: number;
  /** Direction of flight in body axes, a unit vector; ahead when standing still. */
  readonly flightPathBody: Vec3;
  /** Height above the ground below, ft. */
  readonly radioFt: number;
  /** Per engine, left first. */
  readonly rpmPercent: readonly number[];
  readonly egtC: readonly number[];
  readonly afterburnerPercent: readonly number[];
  readonly fuelKg: number;
  readonly gear: 'UP' | 'DOWN' | 'MOVING';
  readonly airbrake: boolean;
  readonly chute: boolean;
}

/** Elevation and azimuth (clockwise from north, −z) of a world direction, rad. */
export function elevationAzimuth(d: Vec3): {
  readonly elevation: number;
  readonly azimuth: number;
} {
  return { elevation: Math.atan2(d.y, Math.hypot(d.x, d.z)), azimuth: Math.atan2(d.x, -d.z) };
}

/** The body-frame direction that lies at an elevation and azimuth of the world, rad. */
export function skyDirectionBody(rotation: Quat, elevation: number, azimuth: number): Vec3 {
  const c = Math.cos(elevation);
  return worldToBody(rotation, {
    x: c * Math.sin(azimuth),
    y: Math.sin(elevation),
    z: -c * Math.cos(azimuth),
  });
}

export function flightView(state: AircraftStateData, rotation: Quat): FlightView {
  const { outputs, cockpit } = state;
  const engines = FLIGHT_DATA.engines.map((data, i) => {
    const s = state.subsystems[`engine_${i + 1}`] as TurbofanState | undefined;
    return {
      speed: s?.speed ?? 0,
      afterburner: s?.afterburner ?? 0,
      running: s?.mode === 'running',
      fuelKg: ('fuelKg' in data ? data.fuelKg : 0) - (s?.fuelUsedKg ?? 0),
      idle: 'idleSpeed' in data ? data.idleSpeed : 0,
    };
  });
  const chute = state.subsystems.brake_chute as BrakeChuteState | undefined;
  const nose = elevationAzimuth(bodyToWorld(rotation, { x: 0, y: 0, z: -1 }));
  const right = bodyToWorld(rotation, { x: 1, y: 0, z: 0 });
  const up = bodyToWorld(rotation, { x: 0, y: 1, z: 0 });
  const { alphaRad: a, betaRad: b } = outputs;
  const moving = outputs.tasMs > 15;
  return {
    speedKt: outputs.iasMs / KNOT_MS,
    altitudeFt: outputs.altitudeM / FOOT_M,
    verticalFtMin: (outputs.verticalSpeedMs / FOOT_M) * 60,
    mach: outputs.mach,
    loadFactor: outputs.loadFactor,
    alphaDeg: moving ? (a * 180) / Math.PI : 0,
    headingDeg: ((nose.azimuth * 180) / Math.PI + 360) % 360,
    pitchDeg: (nose.elevation * 180) / Math.PI,
    rollDeg: (Math.atan2(-right.y, up.y) * 180) / Math.PI,
    flightPathBody: moving
      ? { x: Math.sin(b), y: -Math.sin(a) * Math.cos(b), z: -Math.cos(a) * Math.cos(b) }
      : { x: 0, y: 0, z: -1 },
    radioFt: Math.max(0, (outputs.heightAboveGroundM ?? 0) / FOOT_M),
    rpmPercent: engines.map((e) => e.speed * 100),
    egtC: engines.map((e) =>
      e.running
        ? EGT_IDLE_C +
          (EGT_FULL_C - EGT_IDLE_C) * Math.max(0, (e.speed - e.idle) / Math.max(1e-6, 1 - e.idle))
        : 0,
    ),
    afterburnerPercent: engines.map((e) => e.afterburner * 100),
    fuelKg: engines.reduce((sum, e) => sum + e.fuelKg, 0),
    gear: outputs.gearExtension >= 1 ? 'DOWN' : outputs.gearExtension <= 0 ? 'UP' : 'MOVING',
    airbrake: (cockpit.airbrake ?? 0) > 0,
    chute: chute?.mode === 'open',
  };
}

/** The values of the model's instruments, by `quantity` of its `extras.fsim`. */
export function instrumentReadings(v: FlightView, time: Date): Readonly<Record<string, number>> {
  const minute = time.getMinutes() + time.getSeconds() / 60;
  return {
    pitch_deg: v.pitchDeg,
    roll_deg: v.rollDeg,
    heading_deg: v.headingDeg,
    airspeed_kt: v.speedKt,
    mach: v.mach,
    alpha_deg: v.alphaDeg,
    load_factor: v.loadFactor,
    altitude_ft: v.altitudeFt,
    radio_altitude_ft: v.radioFt,
    vertical_speed_fpm: v.verticalFtMin,
    rpm_1_percent: v.rpmPercent[0] ?? 0,
    rpm_2_percent: v.rpmPercent[1] ?? 0,
    egt_1_c: v.egtC[0] ?? 0,
    egt_2_c: v.egtC[1] ?? 0,
    fuel_kg: v.fuelKg,
    hour: (time.getHours() % 12) + minute / 60,
    minute,
  };
}
