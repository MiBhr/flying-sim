// Low-bypass turbofan with an afterburner. The state machine off → cranking → running chooses what
// drives the spools; their speed follows its target at the engine's acceleration, and thrust
// follows the speed. Thrust lapse with height and Mach number: J. D. Mattingly, W. H. Heiser and
// D. T. Pratt, "Aircraft Engine Design" (2nd ed.), eq. 2.54, for a low-bypass mixed turbofan.

import type { Vec3 } from '@usf/core';
import { isTurbofan, type TurbofanData } from '../aircraft-data.js';
import type { Airframe } from '../airframe.js';
import { type Air, isa } from '../atmosphere.js';
import { interpolate } from '../elements/compressibility.js';
import { vec3Dot, vec3Scale } from '../math.js';
import type { Subsystem, SubsystemContext } from './subsystem.js';

export interface TurbofanState {
  readonly mode: 'off' | 'cranking' | 'running';
  readonly crankTimeS: number;
  /** Spool speed, share of 100 %. */
  readonly speed: number;
  readonly shaftRadS: number;
  readonly shaftAngleRad: number;
  /** Afterburner, [0, 1]: 0 off, 1 full. */
  readonly afterburner: number;
  readonly thrustN: number;
  readonly fuelFlowKgS: number;
  /** Fuel burnt since the start, kg. */
  readonly fuelUsedKg: number;
}

const T0 = 288.15;
const P0 = 101_325;
/** Fall of the thrust with θ0 above the throttle ratio, dry and with afterburner (Mattingly). */
const DRY_LAPSE = 3.8;
const MAX_LAPSE = 3.5;
/** Smallest afterburner stage, share of its full thrust gain (assumed). */
const MIN_AFTERBURNER = 0.1;
/** Spool speed from which the afterburner lights (assumed). */
const AFTERBURNER_SPEED = 0.95;
/** Light-up and cut-off rates of the afterburner, per second (assumed). */
const AFTERBURNER_UP_PER_S = 0.8;
const AFTERBURNER_DOWN_PER_S = 2;
/** Time constant of a spool running down, s (assumed). */
const RUN_DOWN_S = 6;
/** Exponent of thrust over spool speed between idle and full (assumed; typical 2 to 3). */
const THRUST_EXPONENT = 2.5;
/** Ram drag of the idle airflow: loss of idle thrust per Mach number, share of full dry thrust. */
const IDLE_RAM_DRAG = 0.08;
/** Spool speed of a stopped engine per Mach number, and its drag over q·capture area (assumed). */
const WINDMILL_SPEED = 0.35;
const WINDMILL_CD = 0.3;
/** Fuel flow at idle over that at full dry thrust (assumed). */
const IDLE_FUEL = 0.09;

const clamp = (v: number, lo: number, hi: number): number => Math.min(hi, Math.max(lo, v));

/** Total-pressure recovery of a fixed pitot intake: the normal shock's, from Mach 1 up. */
export function intakeRecovery(mach: number): number {
  if (mach <= 1) {
    return 1;
  }
  const m2 = mach * mach;
  return ((6 * m2) / (m2 + 5)) ** 3.5 * (6 / (7 * m2 - 1)) ** 2.5;
}

/** Thrust over the sea-level static one: `slope` 3.8 dry, 3.5 with the afterburner. */
function lapse(air: Air, mach: number, throttleRatio: number, slope: number): number {
  const ram = 1 + 0.2 * mach * mach;
  const theta0 = (air.temperatureK / T0) * ram;
  const delta0 = (air.pressurePa / P0) * ram ** 3.5;
  const hot = Math.max(0, (theta0 - throttleRatio) / theta0);
  return delta0 * intakeRecovery(mach) * Math.max(0, 1 - slope * hot);
}

/** Thrust of the installed engine at full lever, N, from its charts (`installed`). */
export function installedThrust(
  rows: NonNullable<TurbofanData['installed']>,
  setting: 'dry' | 'max',
  air: Air,
  mach: number,
): number {
  // over the air pressure: the charts' curves for different heights then nearly fall together
  const points = rows.map(
    (r) =>
      [
        -isa(r.altitudeM).pressurePa,
        interpolate(r[setting], mach) / isa(r.altitudeM).pressurePa,
      ] as const,
  );
  return air.pressurePa * interpolate(points, -air.pressurePa);
}

/** Lever → spool speed and afterburner asked for. */
export function leverTargets(
  d: TurbofanData,
  lever: number,
): { readonly speed: number; readonly afterburner: number } {
  const mil = d.militaryLever;
  if (lever <= mil + 1e-9) {
    return { speed: d.idleSpeed + (1 - d.idleSpeed) * (lever / mil), afterburner: 0 };
  }
  const x = (lever - mil) / (1 - mil);
  return { speed: 1, afterburner: MIN_AFTERBURNER + (1 - MIN_AFTERBURNER) * x };
}

export function createTurbofan(airframe: Airframe, index: number): Subsystem<TurbofanState> {
  const e = airframe.engines[index];
  if (e === undefined || !isTurbofan(e.data)) {
    throw new Error(`turbofan: no turbofan data for engine ${index + 1}`);
  }
  const d = e.data;
  const n = index + 1;
  const power = airframe.data.calibration.power;
  const ratedRadS = (d.rpmRated * 2 * Math.PI) / 60;

  const machOf = (ctx: SubsystemContext) =>
    Math.max(0, vec3Dot(ctx.kinematics.velocityBody, e.thrustDir)) / ctx.air.speedOfSoundMs;

  const evaluate = (
    s: Pick<TurbofanState, 'mode' | 'speed' | 'afterburner'>,
    ctx: SubsystemContext,
  ): { thrustN: number; fuelFlowKgS: number } => {
    const mach = machOf(ctx);
    if (s.mode !== 'running') {
      const v = mach * ctx.air.speedOfSoundMs;
      const q = 0.5 * ctx.air.densityKgM3 * v * v;
      return { thrustN: -WINDMILL_CD * d.captureAreaM2 * q, fuelFlowKgS: 0 };
    }
    const full = (setting: 'dry' | 'max', staticN: number, slope: number) =>
      d.installed === undefined
        ? staticN * lapse(ctx.air, mach, d.throttleRatio, slope)
        : installedThrust(d.installed, setting, ctx.air, mach);
    const dry = power * full('dry', d.dryThrustN, DRY_LAPSE);
    const max = power * full('max', d.maxThrustN, MAX_LAPSE);
    const x = clamp((s.speed - d.idleSpeed) / (1 - d.idleSpeed), 0, 1) ** THRUST_EXPONENT;
    // below idle (a start) the thrust grows with the speed
    const idle = (d.idleThrust - IDLE_RAM_DRAG * mach) * Math.min(1, s.speed / d.idleSpeed);
    const dryNow = dry * (idle + (1 - idle) * x);
    const boost = (max - dry) * s.afterburner;
    const dryFuel = d.dryTsfc * dry;
    return {
      thrustN: dryNow + boost,
      fuelFlowKgS:
        dryFuel * (IDLE_FUEL + (1 - IDLE_FUEL) * x) + (d.maxTsfc * max - dryFuel) * s.afterburner,
    };
  };

  return {
    id: `engine_${n}`,
    init: () => ({
      mode: 'off',
      crankTimeS: 0,
      speed: 0,
      shaftRadS: 0,
      shaftAngleRad: 0,
      afterburner: 0,
      thrustN: 0,
      fuelFlowKgS: 0,
      fuelUsedKg: 0,
    }),
    update: (s, ctx, dt) => {
      if (e.broken === true) {
        return {
          ...s,
          mode: 'off',
          crankTimeS: 0,
          speed: 0,
          shaftRadS: 0,
          afterburner: 0,
          thrustN: 0,
          fuelFlowKgS: 0,
        };
      }
      const master = ctx.cockpit.magnetos[index] ?? false;
      const starter = ctx.cockpit.starter[index] ?? false;
      const fuel = s.fuelUsedKg < d.fuelKg;
      let mode = s.mode;
      let crankTimeS = 0;
      if (s.mode === 'running') {
        mode = master && fuel ? 'running' : 'off';
      } else if (s.mode === 'cranking') {
        // the starter holds itself in until the engine lights or its time is up
        crankTimeS = s.crankTimeS + dt;
        mode = !master || crankTimeS > d.start.timeoutS ? 'off' : 'cranking';
        if (mode === 'cranking' && fuel && s.speed >= d.start.lightSpeed) {
          mode = 'running';
        }
      } else if (master && (starter || (fuel && s.speed >= d.start.lightSpeed))) {
        // turning fast enough in the airflow, it lights without the starter
        mode = fuel && s.speed >= d.start.lightSpeed ? 'running' : 'cranking';
      }
      const target = leverTargets(d, ctx.cockpit.throttle[index] ?? 0);
      const upPerS = (1 - d.idleSpeed) / d.spoolUpS;
      let speed = s.speed;
      if (mode === 'running') {
        // slower to accelerate below idle, during a start
        const up = s.speed < d.idleSpeed ? 0.35 * upPerS : upPerS;
        speed += clamp(target.speed - speed, -1.3 * upPerS * dt, up * dt);
      } else {
        const wind = WINDMILL_SPEED * machOf(ctx);
        const goal = mode === 'cranking' ? Math.max(wind, d.start.starterSpeed) : wind;
        speed +=
          goal > speed
            ? Math.min(goal - speed, (d.start.starterSpeed / 8) * dt)
            : (goal - speed) * Math.min(1, dt / RUN_DOWN_S);
      }
      const lit = mode === 'running' && speed >= AFTERBURNER_SPEED ? target.afterburner : 0;
      const afterburner =
        s.afterburner +
        clamp(lit - s.afterburner, -AFTERBURNER_DOWN_PER_S * dt, AFTERBURNER_UP_PER_S * dt);
      const now = evaluate({ mode, speed, afterburner }, ctx);
      const shaftRadS = speed * ratedRadS;
      return {
        mode,
        crankTimeS: mode === 'cranking' ? crankTimeS : 0,
        speed,
        shaftRadS,
        shaftAngleRad: (s.shaftAngleRad + shaftRadS * dt) % (2 * Math.PI),
        afterburner,
        ...now,
        fuelUsedKg: Math.min(d.fuelKg, s.fuelUsedKg + now.fuelFlowKgS * dt),
      };
    },
    loads: (s, ctx) => [
      { force: vec3Scale(e.thrustDir, evaluate(s, ctx).thrustN), point: e.thrustPoint },
    ],
    outputs: (s) => ({
      [`rpm:${n}`]: (s.shaftRadS * 60) / (2 * Math.PI),
      [`shaftAngle:${n}`]: s.shaftAngleRad,
      [`thrustN:${n}`]: s.thrustN,
      [`afterburner:${n}`]: s.afterburner,
      // the nozzle: open at idle, closing towards military power, opening with the afterburner
      [`nozzle:${n}`]:
        s.mode === 'running'
          ? Math.max(1 - clamp((s.speed - d.idleSpeed) / (1 - d.idleSpeed), 0, 1), s.afterburner)
          : 1,
    }),
    rotorMomentumBody: (s): Vec3 =>
      vec3Scale(e.spinAxis, d.rotatingInertiaKgM2 * s.shaftRadS * e.fsim.spinSign),
    steady: (s, ctx) => {
      const target = leverTargets(d, ctx.cockpit.throttle[index] ?? 0);
      const at = { mode: 'running' as const, ...target };
      return { ...s, ...at, crankTimeS: 0, shaftRadS: at.speed * ratedRadS, ...evaluate(at, ctx) };
    },
  };
}
