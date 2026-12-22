// What the fa50's displays show, from the aircraft's state (pure: no rendering), in the units of
// the aircraft: knots, feet, pounds per hour.

import type { Quat, Vec3 } from '@usf/core';
import { bodyToWorld, worldToBody } from '../../flight/math.js';
import type { AircraftStateData } from '../../flight/state.js';
import type { TurbofanState } from '../../flight/subsystems/turbofan.js';
import { FLIGHT_DATA } from './flight.js';

const KNOT_MS = 0.514444;
const FOOT_M = 0.3048;
const POUND_KG = 0.45359237;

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
  readonly engineMode: string;
  readonly rpmPercent: number;
  readonly nozzlePercent: number;
  readonly afterburnerPercent: number;
  readonly fuelFlowLbH: number;
  readonly fuelLb: number;
  readonly thrustKn: number;
  readonly gear: 'UP' | 'DOWN' | 'MOVING';
  readonly airbrake: boolean;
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
  const engine = state.subsystems.engine_1 as TurbofanState | undefined;
  const data = FLIGHT_DATA.engines[0];
  const fuelKg = data !== undefined && 'fuelKg' in data ? data.fuelKg : 0;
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
    engineMode: (engine?.mode ?? 'off').toUpperCase(),
    rpmPercent: (engine?.speed ?? 0) * 100,
    nozzlePercent: (outputs.nozzle[0] ?? 0) * 100,
    afterburnerPercent: (engine?.afterburner ?? 0) * 100,
    fuelFlowLbH: ((engine?.fuelFlowKgS ?? 0) / POUND_KG) * 3600,
    fuelLb: (fuelKg - (engine?.fuelUsedKg ?? 0)) / POUND_KG,
    thrustKn: (engine?.thrustN ?? 0) / 1000,
    gear: outputs.gearExtension >= 1 ? 'DOWN' : outputs.gearExtension <= 0 ? 'UP' : 'MOVING',
    airbrake: (cockpit.airbrake ?? 0) > 0,
  };
}
