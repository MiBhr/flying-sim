// Starts for the damage model scenarios: headless flights through the flight system.

import { type Quat, quatFromAxisAngle, quatRotateVec3, type Vec3 } from '@usf/core';
import type { Airframe } from '../airframe.js';
import { flatGround } from '../ground.js';
import type { HeadlessFlight } from '../harness.test-helpers.js';
import { GEAR_DOWN, GEAR_UP } from '../subsystems/gear.js';
import { airStart, groundStart, type StartSpec } from '../system.js';

const DEG = Math.PI / 180;
export const G = 9.80665;
export const idle = () => ({ axes: { throttle: -1 } });

function lowestHullY(airframe: Airframe, rotation: Quat, hull = airframe.hull): number {
  return Math.min(...hull.map((p) => quatRotateVec3(rotation, p).y));
}

function lowestWheelY(airframe: Airframe, rotation: Quat): number {
  return Math.min(...airframe.legs.map((l) => quatRotateVec3(rotation, l.contact).y));
}

/** Gear up at the trim attitude and speed, the lowest hull point just touching, sinking. */
export function bellyTouchdown(sinkMs: number): (airframe: Airframe) => StartSpec {
  return (airframe) => {
    const s = airStart(airframe, flatGround(0));
    const k = s.kinematics;
    return {
      ...s,
      kinematics: {
        ...k,
        position: {
          ...k.position,
          y: -lowestHullY(airframe, k.rotation, airframe.hullGearUp?.points) + 0.005,
        },
        velocity: { ...k.velocity, y: -sinkMs },
      },
      state: {
        ...s.state,
        cockpit: { ...s.state.cockpit, gearLever: 'up' },
        subsystems: { ...s.state.subsystems, gear: GEAR_UP },
      },
    };
  };
}

/** Level flight at the trim speed, the lowest wheel just touching, sinking at `sinkMs`. */
export function touchdown(sinkMs: number): (airframe: Airframe) => StartSpec {
  return (airframe) => {
    const s = airStart(airframe, flatGround(0));
    const k = s.kinematics;
    return {
      ...s,
      kinematics: {
        ...k,
        position: { ...k.position, y: -lowestWheelY(airframe, k.rotation) + 0.005 },
        velocity: { ...k.velocity, y: -sinkMs },
      },
      state: {
        ...s.state,
        cockpit: { ...s.state.cockpit, gearLever: 'down' },
        subsystems: { ...s.state.subsystems, gear: GEAR_DOWN },
      },
    };
  };
}

/** Three-point attitude at `speedMs`, wheels just touching, sinking at `sinkMs`, engine idling. */
export function threePoint(speedMs: number, sinkMs: number): (airframe: Airframe) => StartSpec {
  return (airframe) => {
    const air = airStart(airframe, flatGround(0));
    const g = groundStart(airframe, flatGround(0));
    const r = g.kinematics.rotation;
    return {
      kind: 'air',
      kinematics: {
        ...g.kinematics,
        position: { x: 0, y: -lowestWheelY(airframe, r) + 0.01, z: 0 },
        velocity: { x: 0, y: -sinkMs, z: -speedMs },
      },
      state: {
        ...air.state,
        cockpit: {
          ...air.state.cockpit,
          throttle: airframe.engines.map(() => 0),
          gearLever: 'down',
        },
        subsystems: { ...air.state.subsystems, gear: GEAR_DOWN },
      },
    };
  };
}

/**
 * Wings banked `bankDeg` (left wing down), level pitch, the lowest hull point just above the
 * ground, sinking at `sinkMs`.
 */
export function bankedStrike(
  speedMs: number,
  bankDeg: number,
  sinkMs: number,
): (airframe: Airframe) => StartSpec {
  return (airframe) => {
    const air = airStart(airframe, flatGround(0));
    const rotation = quatFromAxisAngle({ x: 0, y: 0, z: 1 }, bankDeg * DEG);
    return {
      kind: 'air',
      kinematics: {
        position: { x: 0, y: -lowestHullY(airframe, rotation) + 0.02, z: 0 },
        rotation,
        velocity: { x: 0, y: -sinkMs, z: -speedMs },
        angularVelocity: { x: 0, y: 0, z: 0 },
      },
      state: {
        ...air.state,
        cockpit: { ...air.state.cockpit, throttle: airframe.engines.map(() => 0) },
      },
    };
  };
}

/** On the wheels in the ground attitude, rolling at `speedMs`, engine running at full throttle. */
export function rolling(speedMs: number): (airframe: Airframe) => StartSpec {
  return (airframe) => {
    const air = airStart(airframe, flatGround(0));
    const g = groundStart(airframe, flatGround(0));
    return {
      kind: 'ground',
      kinematics: { ...g.kinematics, velocity: { x: 0, y: 0, z: -speedMs } },
      state: {
        ...air.state,
        status: { mode: 'on_ground' },
        cockpit: {
          ...air.state.cockpit,
          throttle: airframe.engines.map(() => 1),
          // the propellers set for take-off: a two-position one is in coarse pitch in the air
          rpmLever: g.state.cockpit.rpmLever,
          gearLever: 'down',
        },
        subsystems: { ...air.state.subsystems, gear: GEAR_DOWN },
      },
    };
  };
}

/** Steps `seconds`, returning the highest load factor (specific force over g) seen. */
export function run(f: HeadlessFlight, seconds: number): number {
  let peak = 0;
  let v = f.kinematics().velocity;
  for (let i = 0; i < Math.round(seconds * 60); i++) {
    f.step(1 / 60);
    const nv = f.kinematics().velocity;
    const a: Vec3 = { x: (nv.x - v.x) * 60, y: (nv.y - v.y) * 60 + G, z: (nv.z - v.z) * 60 };
    peak = Math.max(peak, Math.hypot(a.x, a.y, a.z) / G);
    v = nv;
  }
  return peak;
}

/** A start at the trim attitude and state but `kmh` of airspeed. */
export function fastAirStart(kmh: number): (airframe: Airframe) => StartSpec {
  return (airframe) => {
    const s = airStart(airframe, flatGround(0));
    const v = s.kinematics.velocity;
    const k = kmh / 3.6 / Math.hypot(v.x, v.y, v.z);
    return {
      ...s,
      kinematics: { ...s.kinematics, velocity: { x: v.x * k, y: v.y * k, z: v.z * k } },
    };
  };
}

/** Horizontal speed of a flight, m/s. */
export function groundSpeed(f: HeadlessFlight): number {
  const v = f.kinematics().velocity;
  return Math.hypot(v.x, v.z);
}

/** Bank, rad, + right wing down. */
export function bankRad(f: HeadlessFlight): number {
  const right = quatRotateVec3(f.kinematics().rotation, { x: 1, y: 0, z: 0 });
  return Math.asin(-right.y);
}

/** Nose heading left of the start heading (−z), rad. */
export function headingLeftRad(f: HeadlessFlight): number {
  const nose = quatRotateVec3(f.kinematics().rotation, { x: 0, y: 0, z: -1 });
  return Math.atan2(-nose.x, -nose.z);
}

/** Nose attitude above the horizon, rad. */
export function pitchRad(f: HeadlessFlight): number {
  const nose = quatRotateVec3(f.kinematics().rotation, { x: 0, y: 0, z: -1 });
  return Math.asin(nose.y);
}

/**
 * A takeoff pilot: stick a little forward to raise the tail, from `rotateKmh` the attitude held
 * at `climbDeg`, wings level and the heading held with the rudder throughout.
 */
export function takeoffPilot(
  f: () => HeadlessFlight | undefined,
  rotateKmh: number,
  climbDeg: number,
): () => { axes: Record<string, number> } {
  return () => {
    const flight = f();
    if (flight === undefined) {
      return { axes: { throttle: 1 } };
    }
    const clamp = (x: number) => Math.max(-1, Math.min(1, x));
    const w = flight.kinematics().angularVelocity;
    const rotate = flight.state().status.mode === 'flying' || groundSpeed(flight) > rotateKmh / 3.6;
    const pitch = rotate
      ? clamp(3 * (climbDeg * DEG - pitchRad(flight)))
      : groundSpeed(flight) < 60 / 3.6
        ? -0.15
        : 0;
    return {
      axes: {
        throttle: 1,
        pitch,
        roll: clamp(-3 * bankRad(flight) - Math.hypot(w.x, w.z) * Math.sign(bankRad(flight))),
        // rudder holds the heading (+ yaw: nose right; + headingLeftRad and + w.y: nose left)
        yaw: clamp(4 * headingLeftRad(flight) + 2 * w.y),
      },
    };
  };
}
