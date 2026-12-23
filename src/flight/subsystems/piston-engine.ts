// Piston engine with its propeller (spec §7.3): the state machine off → cranking → running only
// chooses which torque drives the shaft; shaft speed is integrated (`I·dω/dt = Q_engine − Q_prop`),
// so the propeller spins up on start, runs down after a stop and windmills in a dive.

import type { Vec3 } from '@usf/core';
import { type BlowerGear, type PistonEngineData, pistonData } from '../aircraft-data.js';
import type { Airframe, EngineElement } from '../airframe.js';
import { propellerForces } from '../elements/propeller.js';
import { vec3Cross, vec3Dot, vec3Length, vec3Scale } from '../math.js';
import type { Subsystem, SubsystemContext } from './subsystem.js';

export interface PistonEngineState {
  readonly mode: 'off' | 'cranking' | 'running';
  readonly crankTimeS: number;
  readonly shaftRadS: number;
  readonly shaftAngleRad: number;
  /** Current geometric pitch (moved by the governor, or by the lever of a two-position hub). */
  readonly pitchM: number;
  /** Propeller thrust of the last update, N (instruments). */
  readonly thrustN: number;
  /** Fuel burnt since the start, kg; only with fuel data. */
  readonly fuelUsedKg?: number;
  /** Torque the propeller absorbed in the last update, N·m (drives the slipstream swirl). */
  readonly propTorqueNm: number;
}

const RPM_TO_RAD_S = (2 * Math.PI) / 60;
const SEA_LEVEL_DENSITY = 1.225;
const DEFAULT_CATCH_RPM = 250;
const DEFAULT_CRANK_TIMEOUT_S = 6;
/** Friction and compression torque of a stopped-fuel engine, share of the rated torque (assumed). */
const FRICTION_STATIC = 0.04;
const FRICTION_VISCOUS = 0.08;
/** Turning rate of the blades to and from feather, deg/s (assumed). */
const DEFAULT_FEATHER_RATE_DEG_S = 10;
/** Governor: pitch rate per unit relative rpm error, m/s (assumed). */
const GOVERNOR_GAIN_M_S = 4;
/** Propeller normal force: share of the crossflow momentum the disc turns (assumed). */
const NORMAL_FORCE_SHARE = 0.2;

/** Gagg-Ferrar power lapse of an unsupercharged engine with density ratio σ. */
function gaggFerrar(sigma: number): number {
  return Math.max(0, 1.132 * sigma - 0.132);
}

/** Full power at density `rho` over the rated power. */
function altitudeFactor(engine: PistonElement, rho: number): number {
  const law = engine.data.altitudeLaw;
  if (law === 'unsupercharged') {
    return gaggFerrar(rho / SEA_LEVEL_DENSITY);
  }
  if ('blowerGears' in law) {
    return Math.max(...law.blowerGears.map((g) => blowerGearFactor(engine.data, g, rho)));
  }
  return heldTo(law.ratedAltitudeM, rho);
}

/** Power held up to the rated altitude, falling with the density above it. */
function heldTo(ratedAltitudeM: number, rho: number): number {
  const rhoRated = isaDensity(ratedAltitudeM);
  return rho >= rhoRated ? 1 : gaggFerrar(rho / rhoRated);
}

function blowerGearFactor(data: PistonEngineData, gear: BlowerGear, rho: number): number {
  return (gear.powerKw / data.powerKw) * heldTo(gear.ratedAltitudeM, rho);
}

/** The supercharger gear in use at density `rho`, from 0 (low); 0 without a choice of gears. */
export function blowerGearAt(data: PistonEngineData, rho: number): number {
  const law = data.altitudeLaw;
  if (law === 'unsupercharged' || !('blowerGears' in law)) {
    return 0;
  }
  const factors = law.blowerGears.map((g) => blowerGearFactor(data, g, rho));
  return factors.indexOf(Math.max(...factors));
}

function isaDensity(altitudeM: number): number {
  // troposphere only; rated altitudes of the supported engines are below 11 km
  const t = 288.15 - 0.0065 * altitudeM;
  return SEA_LEVEL_DENSITY * (t / 288.15) ** 4.2559;
}

type PistonElement = EngineElement & { readonly data: PistonEngineData };

function engineOf(airframe: Airframe, index: number): PistonElement {
  const e = airframe.engines[index];
  if (e === undefined) {
    throw new Error(`piston engine: no engine ${index + 1}`);
  }
  return { ...e, data: pistonData(e.data) };
}

function shaftInertia(e: PistonElement): number {
  return e.data.rotatingInertiaKgM2 + (e.data.rotary ? (e.data.engineInertiaKgM2 ?? 0) : 0);
}

/** Angular momentum of the shaft (propeller, and a rotary engine's cylinders), body frame. */
/** Largest P-factor shift of the thrust centre, as a share of the propeller radius (assumed). */
const P_FACTOR_MAX_RADIUS_SHARE = 0.25;

/**
 * Shift of the thrust centre in the disc plane, body frame, m. `crossflow` is the body's velocity
 * relative to the air across the shaft; the air meets the disc with the opposite velocity.
 */
export function pFactorOffset(e: EngineElement, crossflow: Vec3, shaftRadS: number): Vec3 {
  if (shaftRadS < 1) {
    return { x: 0, y: 0, z: 0 };
  }
  const spin = vec3Scale(e.spinAxis, e.fsim.spinSign);
  const d = vec3Scale(vec3Cross(spin, vec3Scale(crossflow, -1)), 1 / shaftRadS);
  const limit = P_FACTOR_MAX_RADIUS_SHARE * (e.diameterM / 2);
  const len = vec3Length(d);
  return len > limit ? vec3Scale(d, limit / len) : d;
}

export function rotorMomentumBody(airframe: Airframe, index: number, s: PistonEngineState): Vec3 {
  const e = engineOf(airframe, index);
  const h = shaftInertia(e) * s.shaftRadS * e.fsim.spinSign;
  return { x: h * e.spinAxis.x, y: h * e.spinAxis.y, z: h * e.spinAxis.z };
}

/** Root of a function falling through zero on [lo, hi]; the nearer end when it has no sign change. */
function bisect(f: (x: number) => number, lo: number, hi: number): number {
  let a = lo;
  let b = hi;
  if (f(a) <= 0) {
    return a;
  }
  if (f(b) >= 0) {
    return b;
  }
  for (let i = 0; i < 50; i++) {
    const mid = 0.5 * (a + b);
    if (f(mid) > 0) {
      a = mid;
    } else {
      b = mid;
    }
  }
  return 0.5 * (a + b);
}

export function createPistonEngine(
  airframe: Airframe,
  index: number,
): Subsystem<PistonEngineState> {
  const e = engineOf(airframe, index);
  const n = index + 1;
  const ratedRadS = e.data.rpmRated * RPM_TO_RAD_S;
  const ratedTorque = (e.data.powerKw * 1000) / ratedRadS;
  const catchRadS = (e.data.start?.catchRpm ?? DEFAULT_CATCH_RPM) * RPM_TO_RAD_S;
  const crankTimeout = e.data.start?.crankTimeoutS ?? DEFAULT_CRANK_TIMEOUT_S;
  const starterTorque = e.data.start?.starterTorqueNm ?? 0.5 * ratedTorque;
  const inertia = shaftInertia(e);
  const prop = e.data.prop;

  const axialSpeed = (ctx: SubsystemContext): number =>
    vec3Dot(ctx.kinematics.velocityBody, e.thrustDir);
  const propeller = (s: PistonEngineState, ctx: SubsystemContext) =>
    propellerForces(
      axialSpeed(ctx),
      s.shaftRadS,
      ctx.air.densityKgM3,
      e.diameterM,
      s.pitchM,
      e.fsim.blades,
    );

  /** Combustion torque: constant torque below rated rpm falling to zero at twice rated (assumed). */
  const combustionTorque = (s: PistonEngineState, ctx: SubsystemContext): number => {
    const throttle = ctx.cockpit.throttle[index] ?? 0;
    const setting = e.data.idleFraction + (1 - e.data.idleFraction) * throttle;
    const lapse = altitudeFactor(e, ctx.air.densityKgM3);
    const speed = Math.max(0, s.shaftRadS) / ratedRadS;
    return ratedTorque * setting * lapse * Math.max(0, 2 - speed) * airframe.data.calibration.power;
  };

  const fuelLeft = (s: PistonEngineState): boolean =>
    e.data.fuel === undefined || (s.fuelUsedKg ?? 0) < e.data.fuel.kg;

  /** Fuel flow at the power the engine gives, kg/s. */
  const fuelFlow = (torqueNm: number, shaftRadS: number): number => {
    if (e.data.fuel === undefined) {
      return 0;
    }
    const kw = (Math.max(0, torqueNm) * shaftRadS) / 1000;
    const [cruise, full] = e.data.fuel.sfcKgKwh;
    const share = Math.min(1, Math.max(0, (kw / e.data.powerKw - 0.6) / 0.4));
    return ((cruise + (full - cruise) * share) * kw) / 3600;
  };

  /** Circumference at 0.75 R: a blade angle β there is a geometric pitch `station · tan β`. */
  const station = 2 * Math.PI * 0.375 * e.diameterM;
  /** The pitch after `dt` with the blades turning towards `target` at a steady rate. */
  const turnBlades = (pitchM: number, target: number, rateDegS: number, dt: number): number => {
    const step = (rateDegS * Math.PI * dt) / 180;
    const now = Math.atan(pitchM / station);
    const to = Math.atan(target / station);
    const next = now + Math.min(step, Math.max(-step, to - now));
    return Math.abs(to - next) < 1e-9 ? target : station * Math.tan(next);
  };
  /** The pitch on its way to feather or, let out of it, back into the governor's range. */
  const featherMove = (pitchM: number, feathered: boolean, dt: number): number | undefined => {
    if (prop.pitch !== 'constant_speed' || prop.featherPitchM === undefined) {
      return undefined;
    }
    const target = feathered ? prop.featherPitchM : prop.pitchRangeM[1];
    if (!feathered && pitchM <= target) {
      return undefined;
    }
    return turnBlades(pitchM, target, prop.featherRateDegS ?? DEFAULT_FEATHER_RATE_DEG_S, dt);
  };

  /** Pitch the lever of a two-position propeller asks for: fine in its upper half, else coarse. */
  const settingOf = (ctx: SubsystemContext, fineM: number, coarseM: number): number =>
    (ctx.cockpit.rpmLever[index] ?? 1) >= 0.5 ? fineM : coarseM;

  const friction = (s: PistonEngineState): number =>
    s.shaftRadS > 0
      ? ratedTorque * (FRICTION_STATIC + (FRICTION_VISCOUS * s.shaftRadS) / ratedRadS)
      : 0;

  const nextMode = (s: PistonEngineState, ctx: SubsystemContext, dt: number) => {
    const magnetos = ctx.cockpit.magnetos[index] ?? false;
    const starter = ctx.cockpit.starter[index] ?? false;
    switch (s.mode) {
      case 'off':
        // crankTimeS < 0: a crank timed out; the starter must be released before the next try
        if (!starter) {
          return { mode: 'off' as const, crankTimeS: 0 };
        }
        return magnetos && s.crankTimeS >= 0 ? { mode: 'cranking' as const, crankTimeS: 0 } : s;
      case 'cranking':
        if (!magnetos || !starter) {
          return { mode: 'off' as const, crankTimeS: 0 };
        }
        if (s.crankTimeS + dt > crankTimeout) {
          return { mode: 'off' as const, crankTimeS: -1 };
        }
        return s.shaftRadS >= catchRadS && fuelLeft(s)
          ? { mode: 'running' as const, crankTimeS: 0 }
          : { mode: 'cranking' as const, crankTimeS: s.crankTimeS + dt };
      case 'running':
        return magnetos && fuelLeft(s) ? s : { mode: 'off' as const, crankTimeS: 0 };
    }
  };

  return {
    id: `engine_${n}`,
    init: () => ({
      mode: 'off',
      crankTimeS: 0,
      shaftRadS: 0,
      shaftAngleRad: 0,
      pitchM: prop.pitchM,
      thrustN: 0,
      propTorqueNm: 0,
    }),
    update: (s, ctx, dt) => {
      if (e.broken === true) {
        // damage model spec §4: the propeller or mount broke off; the engine is wrecked
        return { ...s, mode: 'off', crankTimeS: 0, shaftRadS: 0, thrustN: 0, propTorqueNm: 0 };
      }
      const { mode, crankTimeS } = nextMode(s, ctx, dt);
      const drive =
        mode === 'running'
          ? combustionTorque(s, ctx)
          : mode === 'cranking'
            ? starterTorque - friction(s)
            : -friction(s);
      const p = propeller(s, ctx);
      const shaftRadS = Math.max(0, s.shaftRadS + ((drive - p.torqueNm) / inertia) * dt);
      let pitchM = s.pitchM;
      const feathering = featherMove(pitchM, ctx.cockpit.feathered?.[index] === true, dt);
      if (feathering !== undefined) {
        pitchM = feathering;
      } else if (prop.pitch === 'constant_speed') {
        const lever = ctx.cockpit.rpmLever[index] ?? 1;
        const target =
          (prop.rpmRange[0] + lever * (prop.rpmRange[1] - prop.rpmRange[0])) * RPM_TO_RAD_S;
        const error = (shaftRadS - target) / target;
        pitchM = Math.min(
          prop.pitchRangeM[1],
          Math.max(prop.pitchRangeM[0], pitchM + GOVERNOR_GAIN_M_S * error * dt),
        );
      } else if (prop.pitch === 'two_position') {
        const target = settingOf(ctx, prop.pitchM, prop.coarsePitchM);
        pitchM = turnBlades(pitchM, target, prop.pitchRateDegS, dt);
      }
      return {
        mode,
        crankTimeS,
        shaftRadS,
        shaftAngleRad: (s.shaftAngleRad + shaftRadS * dt) % (2 * Math.PI),
        pitchM,
        thrustN: p.thrustN,
        propTorqueNm: p.torqueNm,
        ...(e.data.fuel === undefined
          ? {}
          : {
              fuelUsedKg: Math.min(
                e.data.fuel.kg,
                (s.fuelUsedKg ?? 0) + (mode === 'running' ? fuelFlow(drive, s.shaftRadS) * dt : 0),
              ),
            }),
      };
    },
    loads: (s, ctx) => {
      const p = propeller(s, ctx);
      const axial = axialSpeed(ctx);
      const v = ctx.kinematics.velocityBody;
      const cross = {
        x: v.x - axial * e.thrustDir.x,
        y: v.y - axial * e.thrustDir.y,
        z: v.z - axial * e.thrustDir.z,
      };
      const area = (Math.PI * e.diameterM * e.diameterM) / 4;
      const massFlow = ctx.air.densityKgM3 * area * Math.max(0, axial + p.inducedMs);
      const k = -NORMAL_FORCE_SHARE * massFlow;
      const engineTorque =
        s.mode === 'running' ? combustionTorque(s, ctx) : s.mode === 'cranking' ? starterTorque : 0;
      // the airframe takes the reaction of the torque that drives the shaft
      const reaction = -engineTorque * e.fsim.spinSign;
      // P-factor: a blade meeting the crossflow sees (Ωr + u)², the other (Ωr − u)², so the
      // thrust centre moves u/Ω towards the side where the blades move against the crossflow
      const offset = pFactorOffset(e, cross, s.shaftRadS);
      const pTorque = vec3Cross(offset, vec3Scale(e.thrustDir, p.thrustN));
      return [
        {
          force: {
            x: p.thrustN * e.thrustDir.x + k * cross.x,
            y: p.thrustN * e.thrustDir.y + k * cross.y,
            z: p.thrustN * e.thrustDir.z + k * cross.z,
          },
          point: e.thrustPoint,
          torque: {
            x: reaction * e.spinAxis.x + pTorque.x,
            y: reaction * e.spinAxis.y + pTorque.y,
            z: reaction * e.spinAxis.z + pTorque.z,
          },
        },
      ];
    },
    outputs: (s) => ({
      [`rpm:${n}`]: s.shaftRadS / RPM_TO_RAD_S,
      [`shaftAngle:${n}`]: s.shaftAngleRad,
      [`pitchM:${n}`]: s.pitchM,
      [`thrustN:${n}`]: s.thrustN,
      [`propTorqueNm:${n}`]: s.propTorqueNm,
    }),
    rotorMomentumBody: (s) => rotorMomentumBody(airframe, index, s),
    steady: (s, ctx) => {
      // running at the shaft equilibrium Q_engine = Q_prop, solved by bisection (no time stepping)
      const running = { ...s, mode: 'running' as const, crankTimeS: 0 };
      const net = (omega: number, pitchM: number) => {
        const at = { ...running, shaftRadS: omega, pitchM };
        return combustionTorque(at, ctx) - propeller(at, ctx).torqueNm;
      };
      const rootOmega = (pitchM: number): number => bisect((w) => net(w, pitchM), 1, 3 * ratedRadS);
      let pitchM = s.pitchM;
      let omega: number;
      if (prop.pitch === 'constant_speed') {
        const lever = ctx.cockpit.rpmLever[index] ?? 1;
        const target =
          (prop.rpmRange[0] + lever * (prop.rpmRange[1] - prop.rpmRange[0])) * RPM_TO_RAD_S;
        const [lo, hi] = prop.pitchRangeM;
        if (net(target, hi) > 0) {
          pitchM = hi;
          omega = rootOmega(hi);
        } else if (net(target, lo) < 0) {
          pitchM = lo;
          omega = rootOmega(lo);
        } else {
          // the absorbed torque grows with pitch: net falls with pitch
          pitchM = bisect((p) => net(target, p), lo, hi);
          omega = target;
        }
      } else {
        if (prop.pitch === 'two_position') {
          pitchM = settingOf(ctx, prop.pitchM, prop.coarsePitchM);
        }
        omega = rootOmega(pitchM);
      }
      const at = { ...running, shaftRadS: omega, pitchM };
      const p = propeller(at, ctx);
      return { ...at, thrustN: p.thrustN, propTorqueNm: p.torqueNm };
    },
  };
}
