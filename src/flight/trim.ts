// Trim and performance solvers (spec §6.8, §7.5, §7.7): steady flight found by Newton iteration
// on `computeLoads` with every subsystem at its steady state and the downwash at its steady value.

import { quatFromAxisAngle, type Vec3 } from '@usf/core';
import { isTurbofan } from './aircraft-data.js';
import type { Airframe } from './airframe.js';
import { isa } from './atmosphere.js';
import type { CockpitControls } from './cockpit.js';
import { flatGround } from './ground.js';
import { type Mat3, mat3Inverse, mat3MulVec3 } from './math.js';
import { computeLoads, initialState, type Kinematics, subsystemsOf } from './model.js';
import type { AircraftStateData } from './state.js';
import type { SubsystemContext } from './subsystems/subsystem.js';

const G0 = 9.80665;
const DEG = Math.PI / 180;
/** Far below the aircraft: no ground contact during trim. */
const NO_GROUND = flatGround(-1e6);
/** No ground to touch, so the step only sizes a contact that never happens. */
const NO_CONTACT_STEP = { dtS: 1 / 60, gravity: { x: 0, y: -G0, z: 0 } };

/** A steady flight condition. Angles in radians; `throttle`, `stickPitch`, `trim` cockpit units. */
interface Condition {
  speedMs: number;
  gammaRad: number;
  pitchRad: number;
  throttle: number;
  stickPitch: number;
  trim: number;
}

type Unknown = keyof Condition;

interface Setup {
  readonly altitudeM: number;
  readonly massKg: number;
  readonly flapsRad: number;
  readonly gearDown: boolean;
  /** Position of the propeller levers; the airborne start's without it. */
  readonly rpmLever?: number;
}

export interface TrimResult {
  readonly speedMs: number;
  readonly pitchRad: number;
  readonly gammaRad: number;
  readonly throttle: number;
  /** Cockpit stick pitch: 0 for a trim with the stick centred. */
  readonly stickPitch: number;
  /** Cockpit trim setting [−1, 1]. */
  readonly trimSetting: number;
  /** Trim tab angle, rad (0 without a tab). */
  readonly trimRad: number;
  readonly rpm: readonly number[];
  readonly alphaRad: number;
  /** Largest unbalanced force, N. */
  readonly residualN: number;
  readonly converged: boolean;
}

const STEP: Readonly<Record<Unknown, number>> = {
  speedMs: 0.01,
  gammaRad: 1e-4,
  pitchRad: 1e-4,
  throttle: 1e-3,
  stickPitch: 1e-3,
  trim: 1e-3,
};
const MAX_MOVE: Readonly<Record<Unknown, number>> = {
  speedMs: 5,
  gammaRad: 0.05,
  pitchRad: 0.05,
  throttle: 0.1,
  stickPitch: 0.1,
  trim: 0.1,
};
const BOUNDS: Readonly<Record<Unknown, readonly [number, number]>> = {
  speedMs: [1, 700],
  gammaRad: [-1, 1],
  pitchRad: [-1, 1],
  throttle: [0, 1],
  stickPitch: [-1, 1],
  trim: [-1, 1],
};

function nearestNotch(airframe: Airframe, flapsRad: number): number {
  const notches = airframe.data.flaps?.notchesDeg ?? [0];
  let best = 0;
  notches.forEach((deg, i) => {
    if (Math.abs(deg * DEG - flapsRad) < Math.abs((notches[best] ?? 0) * DEG - flapsRad)) {
      best = i;
    }
  });
  return best;
}

interface Evaluation {
  readonly residual: Vec3;
  readonly residualN: number;
  readonly state: AircraftStateData;
  readonly kinematics: Kinematics;
  readonly alphaRad: number;
}

function kinematicsOf(c: Condition, altitudeM: number): Kinematics {
  return {
    position: { x: 0, y: altitudeM, z: 0 },
    rotation: quatFromAxisAngle({ x: 1, y: 0, z: 0 }, c.pitchRad),
    velocity: { x: 0, y: c.speedMs * Math.sin(c.gammaRad), z: -c.speedMs * Math.cos(c.gammaRad) },
    angularVelocity: { x: 0, y: 0, z: 0 },
  };
}

/** Steady state of every subsystem and the downwash for condition `c`, and the force balance. */

function evaluate(airframe: Airframe, c: Condition, setup: Setup): Evaluation {
  const air = isa(setup.altitudeM);
  const base = initialState(airframe, 'air');
  const engines = airframe.engines.length;
  const cockpit: CockpitControls = {
    ...base.cockpit,
    stick: { pitch: c.stickPitch, roll: 0 },
    stickHeld: { pitch: c.stickPitch, roll: 0 },
    throttle: new Array<number>(engines).fill(c.throttle),
    magnetos: new Array<boolean>(engines).fill(true),
    trim: c.trim,
    ...(setup.rpmLever === undefined
      ? {}
      : { rpmLever: new Array<number>(engines).fill(setup.rpmLever) }),
    flapNotch: nearestNotch(airframe, setup.flapsRad),
    gearLever: setup.gearDown ? 'down' : 'up',
  };
  const k = kinematicsOf(c, setup.altitudeM);
  const velocityBody = {
    x: 0,
    y: -c.speedMs * Math.sin(c.pitchRad - c.gammaRad),
    z: -c.speedMs * Math.cos(c.pitchRad - c.gammaRad),
  };
  const subsystems: Record<string, unknown> = {};
  const outputs: Record<string, number> = {};
  for (const sub of subsystemsOf(airframe)) {
    const ctx: SubsystemContext = {
      cockpit,
      kinematics: { velocityBody, omegaBody: { x: 0, y: 0, z: 0 }, altitudeM: setup.altitudeM },
      air,
      airspeedMs: c.speedMs,
      outputs: { ...outputs },
    };
    const init = base.subsystems[sub.id] ?? sub.init(airframe);
    const steady = sub.steady ? sub.steady(init, ctx) : init;
    subsystems[sub.id] = steady;
    if (sub.outputs) {
      Object.assign(outputs, sub.outputs(steady));
    }
  }
  let state: AircraftStateData = { ...base, cockpit, subsystems };
  let loads = computeLoads(airframe, k, state, air, NO_GROUND, NO_CONTACT_STEP);
  const link = airframe.downwash;
  for (let i = 0; link !== undefined && i < 6; i++) {
    const eps = (link.factor * 2 * loads.wingLiftCoefficient) / (Math.PI * link.wingAspectRatio);
    state = { ...state, aero: { downwashRad: eps } };
    loads = computeLoads(airframe, k, state, air, NO_GROUND, NO_CONTACT_STEP);
  }
  const weight = setup.massKg * G0;
  const f = { x: loads.forceWorld.x, y: loads.forceWorld.y - weight, z: loads.forceWorld.z };
  // along the path (+ forward), across it (+ up), pitching moment
  const along = -f.z * Math.cos(c.gammaRad) + f.y * Math.sin(c.gammaRad);
  const across = f.y * Math.cos(c.gammaRad) + f.z * Math.sin(c.gammaRad);
  const mac = airframe.fsim.dimensions.macM;
  return {
    residual: { x: along / weight, y: across / weight, z: loads.torqueWorld.x / (weight * mac) },
    residualN: Math.max(Math.abs(along), Math.abs(across), Math.abs(loads.torqueWorld.x) / mac),
    state,
    kinematics: k,
    alphaRad: c.pitchRad - c.gammaRad,
  };
}

const TOLERANCE = 1e-5;
const MAX_ALPHA_RAD = 25 * DEG;

interface Solved {
  readonly c: Condition;
  readonly e: Evaluation;
  readonly converged: boolean;
}

/** Newton iteration on three unknowns with a finite-difference Jacobian and step limits. */
function solve(
  airframe: Airframe,
  start: Condition,
  unknowns: readonly [Unknown, Unknown, Unknown],
  setup: Setup,
): Solved {
  let c = { ...start };
  let e = evaluate(airframe, c, setup);
  for (let iter = 0; iter < 60; iter++) {
    const r = e.residual;
    if (Math.max(Math.abs(r.x), Math.abs(r.y), Math.abs(r.z)) < TOLERANCE) {
      return { c, e, converged: e.alphaRad < MAX_ALPHA_RAD };
    }
    const columns = unknowns.map((u) => {
      const h = STEP[u];
      const r2 = evaluate(airframe, { ...c, [u]: c[u] + h }, setup).residual;
      return { x: (r2.x - r.x) / h, y: (r2.y - r.y) / h, z: (r2.z - r.z) / h };
    });
    const [a, b, d] = columns as [Vec3, Vec3, Vec3];
    const jacobian: Mat3 = [a.x, b.x, d.x, a.y, b.y, d.y, a.z, b.z, d.z];
    let dx: Vec3;
    try {
      dx = mat3MulVec3(mat3Inverse(jacobian), { x: -r.x, y: -r.y, z: -r.z });
    } catch {
      return { c, e, converged: false };
    }
    const moves = [dx.x, dx.y, dx.z];
    // one common scale keeps the Newton direction while limiting every move
    let scale = 1;
    unknowns.forEach((u, i) => {
      const m = Math.abs(moves[i] ?? 0);
      if (m > MAX_MOVE[u]) {
        scale = Math.min(scale, MAX_MOVE[u] / m);
      }
    });
    const next = { ...c };
    unknowns.forEach((u, i) => {
      const [lo, hi] = BOUNDS[u];
      next[u] = Math.min(hi, Math.max(lo, c[u] + scale * (moves[i] ?? 0)));
    });
    c = next;
    e = evaluate(airframe, c, setup);
  }
  const r = e.residual;
  return {
    c,
    e,
    converged:
      Math.max(Math.abs(r.x), Math.abs(r.y), Math.abs(r.z)) < TOLERANCE &&
      e.alphaRad < MAX_ALPHA_RAD,
  };
}

function hasTrimTab(airframe: Airframe): boolean {
  return airframe.controls.some((c) => c.kind === 'trim_tab');
}

function trimTabRad(airframe: Airframe, e: Evaluation): number {
  const tab = airframe.controls.find((c) => c.kind === 'trim_tab');
  return tab === undefined
    ? 0
    : (e.state.outputs.deflectionsRad[tab.node] ?? deflection(e, tab.node));
}

function deflection(e: Evaluation, node: string): number {
  for (const s of Object.values(e.state.subsystems)) {
    const d = (s as { deflectionsRad?: Record<string, number> }).deflectionsRad?.[node];
    if (d !== undefined) {
      return d;
    }
  }
  return 0;
}

function result(airframe: Airframe, s: Solved): TrimResult {
  const rpm = airframe.engines.map((en) => {
    const st = s.e.state.subsystems[`engine_${en.index + 1}`] as { shaftRadS?: number } | undefined;
    return ((st?.shaftRadS ?? 0) * 60) / (2 * Math.PI);
  });
  return {
    speedMs: s.c.speedMs,
    pitchRad: s.c.pitchRad,
    gammaRad: s.c.gammaRad,
    throttle: s.c.throttle,
    stickPitch: s.c.stickPitch,
    trimSetting: s.c.trim,
    trimRad: trimTabRad(airframe, s.e),
    rpm,
    alphaRad: s.e.alphaRad,
    residualN: s.e.residualN,
    converged: s.converged,
  };
}

function guess(airframe: Airframe, speedMs?: number): Condition {
  return {
    speedMs: speedMs ?? airframe.data.cruiseKmh / 3.6,
    gammaRad: 0,
    pitchRad: 2 * DEG,
    throttle: 0.7,
    stickPitch: 0,
    trim: 0,
  };
}

/**
 * Level flight with the stick centred (spec §7.7). With a trim tab the speed is given (default
 * `cruiseKmh`) and the tab is solved; without one the speed is the hands-off speed.
 */
export function solveLevelFlight(
  airframe: Airframe,
  o: {
    readonly altitudeM: number;
    readonly massKg: number;
    readonly speedMs?: number;
    readonly config: { readonly flapsRad: number; readonly gearDown: boolean };
  },
): TrimResult {
  const setup = { altitudeM: o.altitudeM, massKg: o.massKg, ...o.config };
  // fly-by-wire: the speed is given too, and the elevator (the stick, moved directly) is solved
  const unknowns: [Unknown, Unknown, Unknown] = hasTrimTab(airframe)
    ? ['pitchRad', 'throttle', 'trim']
    : airframe.data.flyByWire !== undefined
      ? ['pitchRad', 'throttle', 'stickPitch']
      : ['pitchRad', 'speedMs', 'throttle'];
  return result(airframe, solve(airframe, guess(airframe, o.speedMs), unknowns, setup));
}

/**
 * Steady climb at `throttle` (default full) and `speedMs`, stick free to hold the speed; with two-position
 * propellers in the pitch that climbs better.
 */
export function solveClimb(
  airframe: Airframe,
  o: {
    readonly altitudeM: number;
    readonly massKg: number;
    readonly speedMs: number;
    readonly throttle?: number;
  },
  gearDown = !airframe.fsim.gear.retractable,
): { rocMs: number; converged: boolean } {
  const setup = { altitudeM: o.altitudeM, massKg: o.massKg, flapsRad: 0, gearDown };
  const start = {
    ...guess(airframe, o.speedMs),
    throttle: o.throttle ?? 1,
    gammaRad: 0.05,
    pitchRad: 0.1,
  };
  const climb = (at: Setup) => {
    const s = solve(airframe, start, ['pitchRad', 'gammaRad', 'stickPitch'], at);
    return { rocMs: s.c.speedMs * Math.sin(s.c.gammaRad), converged: s.converged };
  };
  if (!airframe.data.engines.some((e) => !isTurbofan(e) && e.prop.pitch === 'two_position')) {
    return climb(setup);
  }
  const fine = climb({ ...setup, rpmLever: 1 });
  const coarse = climb({ ...setup, rpmLever: 0 });
  return coarse.converged && (!fine.converged || coarse.rocMs > fine.rocMs) ? coarse : fine;
}

/** Level flight at full throttle on the high-speed branch, m/s; NaN when no trim converges. */
export function maxLevelSpeed(airframe: Airframe, altitudeM: number, massKg: number): number {
  const gearDown = !airframe.fsim.gear.retractable;
  const setup = { altitudeM, massKg, flapsRad: 0, gearDown };
  // from the published maximum on a supersonic aircraft, whose drag rises and falls again
  const published = airframe.data.published.find((p) => p.kind === 'vmax');
  const from =
    airframe.data.compressibility !== undefined && published?.kind === 'vmax'
      ? published.kmh
      : 1.3 * airframe.data.cruiseKmh;
  const start = {
    ...guess(airframe, from / 3.6),
    throttle: 1,
    pitchRad: 0,
  };
  const s = solve(airframe, start, ['pitchRad', 'speedMs', 'stickPitch'], setup);
  return s.converged ? s.c.speedMs : Number.NaN;
}

/**
 * Lowest speed with a converged steady glide at idle power (stick within its travel), m/s: scanned
 * down from the cruise speed with warm starts, then refined by bisection.
 */
export function stallSpeed(airframe: Airframe, massKg: number, flapsRad: number): number {
  const setup = { altitudeM: 0, massKg, flapsRad, gearDown: true };
  const unknowns: [Unknown, Unknown, Unknown] = ['pitchRad', 'gammaRad', 'stickPitch'];
  let ok = { ...guess(airframe), throttle: 0, gammaRad: -0.1, pitchRad: -0.05 };
  let first = solve(airframe, ok, unknowns, setup);
  if (!first.converged) {
    return Number.NaN;
  }
  ok = first.c;
  let step = 0.1 * ok.speedMs;
  while (step > 0.05) {
    const tryC = { ...ok, speedMs: ok.speedMs - step };
    const s = solve(airframe, tryC, unknowns, setup);
    if (s.converged && s.c.speedMs > 1) {
      ok = s.c;
      first = s;
    } else {
      step /= 2;
    }
  }
  return ok.speedMs;
}

/** Time to climb from sea level to `altitudeM` at the best rate of climb in 100 m bands, s. */
export function timeToAltitude(airframe: Airframe, altitudeM: number, massKg: number): number {
  const vs = stallSpeed(airframe, massKg, 0);
  const vmax = maxLevelSpeed(airframe, 0, massKg);
  let seconds = 0;
  const band = 100;
  for (let h = 0; h < altitudeM; h += band) {
    const mid = h + band / 2;
    let best = 0;
    for (let i = 0; i <= 6; i++) {
      const v = 1.2 * vs + ((0.9 * vmax - 1.2 * vs) * i) / 6;
      const c = solveClimb(airframe, { altitudeM: mid, massKg, speedMs: v });
      if (c.converged) {
        best = Math.max(best, c.rocMs);
      }
    }
    if (best <= 0) {
      return Number.POSITIVE_INFINITY;
    }
    seconds += Math.min(band, altitudeM - h) / best;
  }
  return seconds;
}

/** Kinematics and state of an airborne start at a trimmed condition. */
export function stateFromTrim(
  airframe: Airframe,
  trim: TrimResult,
  altitudeM: number,
): { kinematics: Kinematics; state: AircraftStateData } {
  const c: Condition = {
    speedMs: trim.speedMs,
    gammaRad: trim.gammaRad,
    pitchRad: trim.pitchRad,
    throttle: trim.throttle,
    stickPitch: trim.stickPitch,
    trim: trim.trimSetting,
  };
  const gearDown = !airframe.fsim.gear.retractable;
  const e = evaluate(airframe, c, { altitudeM, massKg: airframe.massKg, flapsRad: 0, gearDown });
  // fly-by-wire: the elevator angle found is the computer's; the pilot's stick is centred
  const cockpit =
    airframe.data.flyByWire === undefined
      ? e.state.cockpit
      : { ...e.state.cockpit, stick: { pitch: 0, roll: 0 }, stickHeld: { pitch: 0, roll: 0 } };
  return { kinematics: e.kinematics, state: { ...e.state, cockpit, status: { mode: 'flying' } } };
}
