// The flight model (spec §5.2, §7.5): `computeLoads` turns the aircraft's state and motion into
// forces (pure), `advance` moves the commands, cockpit, subsystems and element memory one step
// (pure). Body frame inside, world frame at the boundary.

import { type Quat, VEC3_ZERO, type Vec3, vec3Add } from '@usf/core';
import type { Airframe, Strip } from './airframe.js';
import type { Air } from './atmosphere.js';
import { initialCockpit, updateCockpit } from './cockpit.js';
import type { PilotCommands } from './commands.js';
import { bodyForce } from './elements/body.js';
import { gearLegForce } from './elements/gear-leg.js';
import { hullContactForce, hullSkipSet } from './elements/hull-contact.js';
import { inSlipstream, slipstreamVelocity, swirlVelocity } from './elements/propeller.js';
import { stripAlpha, stripForce, stripMoment } from './elements/strip.js';
import type { GroundFn } from './ground.js';
import { angularAccelerationWorld } from './inertia.js';
import {
  bodyToWorld,
  vec3Cross,
  vec3Dot,
  vec3Length,
  vec3Scale,
  vec3Sub,
  worldToBody,
} from './math.js';
import { type AircraftStateData, EMPTY_OUTPUTS, type FlightOutputs, NO_COMMANDS } from './state.js';
import { GEAR_DOWN, GEAR_UP, type GearState } from './subsystems/gear.js';
import type { PistonEngineState } from './subsystems/piston-engine.js';
import { createSubsystems } from './subsystems/registry.js';
import type { Subsystem, SubsystemContext } from './subsystems/subsystem.js';

/** World-frame motion of the centre of mass (the model origin). */
export interface Kinematics {
  readonly position: Vec3;
  readonly rotation: Quat;
  readonly velocity: Vec3;
  readonly angularVelocity: Vec3;
}

export interface Contact {
  readonly kind: 'gear' | 'hull';
  readonly index: number;
  /** Velocity along the ground normal, m/s (negative: sinking). */
  readonly normalSpeedMs: number;
  /** Gear leg: its normal force over its ultimate load (1 or more: it breaks). */
  readonly overload?: number;
}

/** The physics step the loads are applied over: the hull contact is solved for it (spec §6.9). */
export interface LoadStep {
  readonly dtS: number;
  readonly gravity: Vec3;
}

export interface Loads {
  readonly forceWorld: Vec3;
  readonly torqueWorld: Vec3;
  readonly rotorMomentumWorld: Vec3;
  readonly contacts: readonly Contact[];
  readonly outputs: FlightOutputs;
  /** Total wing lift over q·S_wing (drives the downwash lag). */
  readonly wingLiftCoefficient: number;
}

const SEA_LEVEL_DENSITY = 1.225;
/** Below this airspeed the wing's lift coefficient (for the downwash) is referred to it, m/s. */
const DOWNWASH_MIN_SPEED_MS = 10;
/** Steering angle of a steerable or steering tail wheel at full pedal, rad (assumed). */
const MAX_STEER_RAD = 0.5;

const subsystemCache = new WeakMap<Airframe, readonly Subsystem<unknown>[]>();

export function subsystemsOf(airframe: Airframe): readonly Subsystem<unknown>[] {
  let list = subsystemCache.get(airframe);
  if (list === undefined) {
    list = createSubsystems(airframe);
    subsystemCache.set(airframe, list);
  }
  return list;
}

function gearState(s: AircraftStateData): GearState {
  return (s.subsystems.gear as GearState | undefined) ?? GEAR_DOWN;
}

interface BodyMotion {
  readonly velocityBody: Vec3;
  readonly omegaBody: Vec3;
  readonly speed: number;
}

function bodyMotion(k: Kinematics): BodyMotion {
  // calm air (spec §6.6): the velocity relative to the air is the ground velocity
  const velocityBody = worldToBody(k.rotation, k.velocity);
  return {
    velocityBody,
    omegaBody: worldToBody(k.rotation, k.angularVelocity),
    speed: vec3Length(velocityBody),
  };
}

function subsystemContext(
  s: AircraftStateData,
  m: BodyMotion,
  k: Kinematics,
  air: Air,
  outputs: Readonly<Record<string, number>>,
): SubsystemContext {
  return {
    cockpit: s.cockpit,
    kinematics: { velocityBody: m.velocityBody, omegaBody: m.omegaBody, altitudeM: k.position.y },
    air,
    airspeedMs: m.speed,
    outputs,
  };
}

/** Outputs of every subsystem in registry order, merged. */
function subsystemOutputs(airframe: Airframe, s: AircraftStateData): Record<string, number> {
  const out: Record<string, number> = {};
  for (const sub of subsystemsOf(airframe)) {
    const state = s.subsystems[sub.id];
    if (state !== undefined && sub.outputs) {
      Object.assign(out, sub.outputs(state));
    }
  }
  return out;
}

function deflectionsFrom(outputs: Readonly<Record<string, number>>): Map<string, number> {
  const map = new Map<string, number>();
  for (const [key, value] of Object.entries(outputs)) {
    if (key.startsWith('deflection:')) {
      map.set(key.slice('deflection:'.length), value);
    }
  }
  return map;
}

function slatOpening(airframe: Airframe, strip: Strip, vLocal: Vec3): number {
  const slats = airframe.data.slats;
  if (!strip.slatted || slats === undefined) {
    return 0;
  }
  const alphaDeg = (stripAlpha(strip, vLocal) * 180) / Math.PI;
  const [open0, open1] = slats.openAlphaDeg;
  return Math.min(1, Math.max(0, (alphaDeg - open0) / (open1 - open0)));
}

export function computeLoads(
  airframe: Airframe,
  k: Kinematics,
  s: AircraftStateData,
  air: Air,
  ground: GroundFn,
  step: LoadStep,
): Loads {
  const m = bodyMotion(k);
  const rho = air.densityKgM3;
  const outputs = subsystemOutputs(airframe, s);
  const deflections = deflectionsFrom(outputs);
  const gear = gearState(s);

  let force: Vec3 = VEC3_ZERO;
  let torque: Vec3 = VEC3_ZERO;
  // the same loads by source, body frame (HUD telemetry)
  const sources = new Map<string, { force: Vec3; torque: Vec3 }>();
  const credit = (id: string, f: Vec3, t: Vec3) => {
    const c = sources.get(id) ?? { force: VEC3_ZERO, torque: VEC3_ZERO };
    sources.set(id, { force: vec3Add(c.force, f), torque: vec3Add(c.torque, t) });
  };
  const add = (id: string, f: Vec3, at: Vec3) => {
    const t = vec3Cross(at, f);
    force = vec3Add(force, f);
    torque = vec3Add(torque, t);
    credit(id, f, t);
  };
  const addTorque = (id: string, t: Vec3) => {
    torque = vec3Add(torque, t);
    credit(id, VEC3_ZERO, t);
  };

  // slipstream increment of each engine (far wake), from the thrust of the last step
  const slip = airframe.engines.map((e) => {
    const thrust = outputs[`thrustN:${e.index + 1}`] ?? 0;
    const axial = vec3Dot(m.velocityBody, e.thrustDir);
    const area = (Math.PI * e.diameterM * e.diameterM) / 4;
    const dv = slipstreamVelocity(thrust, rho, area, axial);
    // mass flow through the disc, which the flow crosses at the airspeed plus half the increment
    const massFlow = rho * area * Math.max(0, axial + dv / 2);
    const torqueNm = outputs[`propTorqueNm:${e.index + 1}`] ?? 0;
    return { e, dv, massFlow, torqueNm };
  });
  const downwashMs = s.aero.downwashRad * m.speed;

  let wingLift = 0;
  const liftDir = (() => {
    // unit vector ⟂ to the airflow in the body symmetry plane, towards body up
    if (m.speed < 1e-6) {
      return { x: 0, y: 1, z: 0 };
    }
    const v = vec3Scale(m.velocityBody, 1 / m.speed);
    const up = { x: 0, y: 1, z: 0 };
    const along = vec3Dot(up, v);
    const d = vec3Sub(up, vec3Scale(v, along));
    const len = vec3Length(d);
    return len < 1e-9 ? up : vec3Scale(d, 1 / len);
  })();

  for (const strip of airframe.strips) {
    let v = vec3Add(m.velocityBody, vec3Cross(m.omegaBody, strip.point));
    if (strip.kind === 'stab_h' && downwashMs !== 0) {
      // the wing's downwash: air moving down past the tail
      v = { x: v.x, y: v.y + downwashMs, z: v.z };
    }
    for (const { e, dv, massFlow, torqueNm } of slip) {
      if (dv > 0 && inSlipstream(strip.point, e.thrustPoint, e.thrustDir, e.diameterM / 2)) {
        v = vec3Add(v, vec3Scale(e.thrustDir, dv));
        // the swirl: air turning with the propeller moves past the tail sideways. Not on the wing:
        // strips would credit it with far more roll than the torque the swirl carries (spec §6.5)
        const swirl =
          strip.kind === 'wing'
            ? VEC3_ZERO
            : swirlVelocity(
                e.thrustPoint,
                e.spinAxis,
                e.fsim.spinSign,
                e.diameterM,
                torqueNm,
                massFlow,
                strip.point,
              );
        v = vec3Sub(v, swirl);
      }
    }
    const f = stripForce(strip, v, rho, deflections, slatOpening(airframe, strip, v));
    add(strip.kind, f, strip.point);
    addTorque(strip.kind, stripMoment(strip, v, rho));
    if (strip.kind === 'wing') {
      wingLift += vec3Dot(f, liftDir);
    }
  }

  for (const body of airframe.bodies) {
    const v = vec3Add(m.velocityBody, vec3Cross(m.omegaBody, body.point));
    const f = bodyForce(body, v, rho);
    add('body', body.gearTag ? vec3Scale(f, gear.extension) : f, body.point);
  }

  const ctx = subsystemContext(s, m, k, air, outputs);
  let rotor: Vec3 = VEC3_ZERO;
  for (const sub of subsystemsOf(airframe)) {
    const state = s.subsystems[sub.id];
    if (state === undefined) {
      continue;
    }
    for (const load of sub.loads?.(state, ctx) ?? []) {
      add(sub.id, load.force, load.point);
      if (load.torque) {
        addTorque(sub.id, load.torque);
      }
    }
    if (sub.rotorMomentumBody) {
      rotor = vec3Add(rotor, sub.rotorMomentumBody(state));
    }
  }

  let forceWorld = bodyToWorld(k.rotation, force);
  let torqueWorld = bodyToWorld(k.rotation, torque);

  const contacts: Contact[] = [];
  const compression = airframe.legs.map(() => 0);
  if (gear.mode === 'down_locked') {
    for (const leg of airframe.legs) {
      const arm = bodyToWorld(k.rotation, leg.contact);
      const pos = vec3Add(k.position, arm);
      const vel = vec3Add(k.velocity, vec3Cross(k.angularVelocity, arm));
      const steer = leg.steering ? s.cockpit.pedals * MAX_STEER_RAD : 0;
      const r = gearLegForce(leg, pos, k.rotation, vel, ground, s.cockpit.brakes, steer);
      if (r.compressionM > 0) {
        const legTorque = vec3Cross(arm, r.forceWorld);
        forceWorld = vec3Add(forceWorld, r.forceWorld);
        torqueWorld = vec3Add(torqueWorld, legTorque);
        credit('gear', worldToBody(k.rotation, r.forceWorld), worldToBody(k.rotation, legTorque));
        compression[leg.index] = r.compressionM;
        contacts.push({
          kind: 'gear',
          index: leg.index,
          normalSpeedMs: r.normalSpeedMs,
          overload: r.normalForceN / leg.ultimateLoadN,
        });
      }
    }
  }

  // hull points: only from a valid colliders file (spec §6.9: the current exports are not). Solved
  // last, against the step's velocities under every other load, so the contact sees them all.
  if (airframe.hullValid) {
    const dt = step.dtS;
    const accel = angularAccelerationWorld(
      airframe.inertiaBody,
      k.rotation,
      torqueWorld,
      k.angularVelocity,
      bodyToWorld(k.rotation, rotor),
    );
    const hull = hullContactForce(
      airframe.hull,
      k,
      ground,
      gear.mode === 'down_locked' ? hullSkipSet(airframe) : new Set(),
      {
        dtS: dt,
        massKg: airframe.massKg,
        inertiaBody: airframe.inertiaBody,
        velocity: vec3Add(
          k.velocity,
          vec3Scale(vec3Add(step.gravity, vec3Scale(forceWorld, 1 / airframe.massKg)), dt),
        ),
        angularVelocity: vec3Add(k.angularVelocity, vec3Scale(accel, dt)),
      },
    );
    forceWorld = vec3Add(forceWorld, hull.forceWorld);
    torqueWorld = vec3Add(torqueWorld, hull.torqueWorld);
    if (hull.contacts.length > 0) {
      credit(
        'hull',
        worldToBody(k.rotation, hull.forceWorld),
        worldToBody(k.rotation, hull.torqueWorld),
      );
    }
    contacts.push(...hull.contacts);
  }

  const v = m.velocityBody;
  const flightOutputs: FlightOutputs = {
    iasMs: m.speed * Math.sqrt(rho / SEA_LEVEL_DENSITY),
    tasMs: m.speed,
    altitudeM: k.position.y,
    verticalSpeedMs: k.velocity.y,
    alphaRad: m.speed < 1e-6 ? 0 : Math.atan2(-v.y, -v.z),
    betaRad: m.speed < 1e-6 ? 0 : Math.asin(Math.max(-1, Math.min(1, v.x / m.speed))),
    mach: m.speed / air.speedOfSoundMs,
    rpm: airframe.engines.map((e) => outputs[`rpm:${e.index + 1}`] ?? 0),
    shaftAngleRad: airframe.engines.map((e) => outputs[`shaftAngle:${e.index + 1}`] ?? 0),
    deflectionsRad: Object.fromEntries(deflections),
    gearExtension: gear.extension,
    gearCompressionM: compression,
    loads: [...sources].map(([id, c]) => ({ id, forceBodyN: c.force, torqueBodyNm: c.torque })),
  };

  // referred to at least DOWNWASH_MIN_SPEED_MS: near a standstill the propwash alone lifts the wing
  // and L/(q·S) would grow without bound
  const qRef = 0.5 * rho * Math.max(m.speed, DOWNWASH_MIN_SPEED_MS) ** 2;
  const wingArea = airframe.downwash?.wingAreaM2 ?? airframe.fsim.dimensions.wingAreaM2;
  return {
    forceWorld,
    torqueWorld,
    rotorMomentumWorld: bodyToWorld(k.rotation, rotor),
    contacts,
    outputs: flightOutputs,
    wingLiftCoefficient: wingLift / (qRef * wingArea),
  };
}

/** Layers 1–3 and element memory, one step. Pure. */
export function advance(
  airframe: Airframe,
  s: AircraftStateData,
  commands: PilotCommands,
  k: Kinematics,
  loads: Loads,
  air: Air,
  dt: number,
): AircraftStateData {
  const cockpit = updateCockpit(s.cockpit, commands, airframe, dt);
  const m = bodyMotion(k);
  const outputs: Record<string, number> = {};
  const subsystems: Record<string, unknown> = {};
  const withCockpit = { ...s, cockpit };
  for (const sub of subsystemsOf(airframe)) {
    const before = s.subsystems[sub.id] ?? sub.init(airframe);
    const after = sub.update(before, subsystemContext(withCockpit, m, k, air, { ...outputs }), dt);
    subsystems[sub.id] = after;
    if (sub.outputs) {
      Object.assign(outputs, sub.outputs(after));
    }
  }
  let downwashRad = s.aero.downwashRad;
  const link = airframe.downwash;
  if (link !== undefined) {
    const target = (link.factor * 2 * loads.wingLiftCoefficient) / (Math.PI * link.wingAspectRatio);
    const lag = link.tailArmM / Math.max(m.speed, 1);
    downwashRad += (target - downwashRad) * Math.min(1, dt / lag);
  }
  return {
    commands,
    cockpit,
    subsystems,
    aero: { downwashRad },
    status: s.status,
    outputs: loads.outputs,
  };
}

/**
 * Start state: on the ground with engines off, gear down and brakes on; or in the air with engines
 * running at rated rpm and retractable gear up (the trim solver then sets speed, attitude, throttle).
 */
export function initialState(airframe: Airframe, start: 'air' | 'ground'): AircraftStateData {
  const subsystems: Record<string, unknown> = {};
  for (const sub of subsystemsOf(airframe)) {
    subsystems[sub.id] = sub.init(airframe);
  }
  if (start === 'air') {
    for (const e of airframe.engines) {
      const id = `engine_${e.index + 1}`;
      const engine = subsystems[id] as PistonEngineState | undefined;
      if (engine !== undefined) {
        subsystems[id] = {
          ...engine,
          mode: 'running',
          shaftRadS: (e.data.rpmRated * 2 * Math.PI) / 60,
        } satisfies PistonEngineState;
      }
    }
    if (airframe.fsim.gear.retractable) {
      subsystems.gear = GEAR_UP;
    }
  }
  return {
    commands: NO_COMMANDS,
    cockpit: initialCockpit(airframe, start),
    subsystems,
    aero: { downwashRad: 0 },
    status: { mode: start === 'air' ? 'flying' : 'on_ground' },
    outputs: EMPTY_OUTPUTS,
  };
}
