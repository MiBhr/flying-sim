// Layer 2 (spec §5.2, §7.7): the positions of the cockpit controls, moved by the commands at the
// rates a hand moves them. An input the aircraft has no device for does nothing.

import { type EngineData, isTurbofan } from './aircraft-data.js';
import type { Airframe } from './airframe.js';
import type { PilotCommands } from './commands.js';
import type { ControlKind } from './fsim.js';

export interface CockpitControls {
  /** [−1, 1], signs of `PilotCommands`: the held stick plus the stick axes. */
  readonly stick: { readonly pitch: number; readonly roll: number };
  /** Where the stick keys left the stick, [−1, 1]; it stays there until moved or centred. */
  readonly stickHeld: { readonly pitch: number; readonly roll: number };
  /** [−1, 1]; +1 nose right: where the feet are, moving toward the held pedals plus the axis. */
  readonly pedals: number;
  /** Where the pedal keys left the pedals, [−1, 1]; they stay there until moved or centred. */
  readonly pedalsHeld: number;
  /** Per engine, [0, 1]. */
  readonly throttle: readonly number[];
  /**
   * Per engine, [0, 1]; 1 = highest rpm. Moves only where the pilot sets the propeller: the
   * governor of a constant-speed one, or fine (1) and coarse (0) pitch of a two-position one.
   */
  readonly rpmLever: readonly number[];
  readonly magnetos: readonly boolean[];
  readonly starter: readonly boolean[];
  /** Index into the flight data's flap notches; 0 without flaps. */
  readonly flapNotch: number;
  /** [−1, 1]; +1 nose up. Stays 0 without a trim device. */
  readonly trim: number;
  /** [−1, 1]; +1 right wing down, +1 nose right. Undefined without a trim device in that axis. */
  readonly trimRoll?: number;
  readonly trimYaw?: number;
  /** Per engine: its propeller is feathered or on its way there. Undefined where it cannot be. */
  readonly feathered?: readonly boolean[];
  readonly brakes: number;
  /** Set on a ground start; released by the first brake command. Holds `brakes` at 1. */
  readonly parkingBrake: boolean;
  readonly gearLever: 'up' | 'down';
  /** Airbrake switch, 0 in or 1 out; undefined without airbrakes (panels or surfaces used as such). */
  readonly airbrake?: number;
  /** Handle of the brake parachute; undefined without one. There is one parachute a flight. */
  readonly brakeChute?: 'stowed' | 'streamed' | 'dropped';
  /**
   * The throttle key was let go at the stop of full dry thrust, so the next press goes on into the
   * afterburner (as lifting the lever over its stop does). Only with an afterburner.
   */
  readonly afterburnerGate?: boolean;
}

const DEFAULT_THROTTLE_RATE_PER_S = 0.5;
const RPM_LEVER_RATE_PER_S = 0.5;
const TRIM_RATE_PER_S = 0.25;
/**
 * The feet move the pedals at most this fast, per second: a short key press gives a small
 * deflection, and on the ground the rudder in the slipstream can be dosed (assumed).
 */
const PEDAL_RATE_PER_S = 1.5;
/**
 * The pedal keys move the held pedals at most this fast, per second: a 0.2 s press sets a fifth of
 * the travel and a deflection can be held against a swing or a sideslip (assumed).
 */
const PEDAL_KEY_RATE_PER_S = 1;
/**
 * The stick keys move the stick at most this fast, per second: a 0.4 s press gives a fifth of
 * the travel, so small deflections can be set and held from a keyboard (assumed).
 */
const STICK_KEY_RATE_PER_S = 0.5;

function clamp(v: number, lo: number, hi: number): number {
  return Math.min(hi, Math.max(lo, v));
}

function hasTrim(airframe: Airframe): boolean {
  return hasControl(airframe, 'trim_tab');
}

function hasControl(airframe: Airframe, kind: ControlKind): boolean {
  return airframe.controls.some((c) => c.kind === kind);
}

function canFeather(e: EngineData | undefined): boolean {
  return (
    e !== undefined &&
    !isTurbofan(e) &&
    e.prop.pitch === 'constant_speed' &&
    e.prop.featherPitchM !== undefined
  );
}

export function initialCockpit(airframe: Airframe, start: 'air' | 'ground'): CockpitControls {
  const n = airframe.data.engines.length;
  const air = start === 'air';
  return {
    ...(airframe.airbrakes.length > 0 || airframe.data.flyByWire?.speedBrake !== undefined
      ? { airbrake: 0 }
      : {}),
    ...(airframe.data.engines.some(isTurbofan) ? { afterburnerGate: false } : {}),
    ...(airframe.data.brakeChute === undefined ? {} : { brakeChute: 'stowed' as const }),
    ...(hasControl(airframe, 'aileron_tab') ? { trimRoll: 0 } : {}),
    ...(hasControl(airframe, 'rudder_tab') ? { trimYaw: 0 } : {}),
    ...(airframe.data.engines.some(canFeather)
      ? { feathered: new Array<boolean>(n).fill(false) }
      : {}),
    stick: { pitch: 0, roll: 0 },
    stickHeld: { pitch: 0, roll: 0 },
    pedals: 0,
    pedalsHeld: 0,
    throttle: new Array<number>(n).fill(0),
    // a two-position propeller flies in coarse pitch; fine is for the take-off
    rpmLever: airframe.data.engines.map((e) =>
      air && !isTurbofan(e) && e.prop.pitch === 'two_position' ? 0 : 1,
    ),
    magnetos: new Array<boolean>(n).fill(air),
    starter: new Array<boolean>(n).fill(false),
    flapNotch: 0,
    trim: 0,
    brakes: !air && airframe.data.gear.brakes ? 1 : 0,
    parkingBrake: !air && airframe.data.gear.brakes,
    gearLever: air && airframe.fsim.gear.retractable ? 'up' : 'down',
  };
}

export function updateCockpit(
  c: CockpitControls,
  cmd: PilotCommands,
  airframe: Airframe,
  dt: number,
): CockpitControls {
  const data = airframe.data;
  const throttleRate = data.linkages?.throttleRatePerS ?? DEFAULT_THROTTLE_RATE_PER_S;
  const notches = data.flaps?.notchesDeg.length ?? 1;
  const toggleMagnetos = cmd.magnetosToggle;
  const parkingBrake = c.parkingBrake && cmd.brakes === 0;
  // the feathering button of an engine cuts it too; pressed again it lets the blades out of feather
  // and the ignition back on, for the starter
  const featherPressed = (i: number) => cmd.feather?.[i] === true && canFeather(data.engines[i]);
  const feathered = c.feathered?.map((f, i) => (featherPressed(i) ? !f : f));
  const trimmed = (now: number, rate: number | undefined) =>
    clamp(now + (rate ?? 0) * TRIM_RATE_PER_S * dt, -1, 1);
  const spring = data.linkages?.springCentred;
  /** Where the keys move a control to; one with centring springs goes back when they are let go. */
  const moved = (now: number, rate: number, keyRatePerS: number) => {
    if (spring === undefined) {
      return clamp(now + rate * keyRatePerS * dt, -1, 1);
    }
    const back = spring.returnRatePerS * dt;
    if (rate === 0) {
      return now - clamp(now, -back, back);
    }
    // against the key's direction the spring helps
    const from = now * rate < 0 ? now - clamp(now, -back, back) : now;
    return clamp(from + rate * spring.keyRatePerS * dt, -1, 1);
  };
  const held = (now: number, rate: number) =>
    cmd.stickCenter ? 0 : moved(now, rate, STICK_KEY_RATE_PER_S);
  const pedalsHeld = cmd.pedalsCenter ? 0 : moved(c.pedalsHeld, cmd.yawKeys, PEDAL_KEY_RATE_PER_S);
  // the stop at full dry thrust: the lever halts there until its key is let go
  const military = data.engines.find(isTurbofan)?.militaryLever;
  const atStop = (t: number) => military !== undefined && Math.abs(t - military) < 1e-6;
  const lever = (t: number) => {
    if (cmd.throttleAbsolute) {
      return clamp(cmd.throttle, 0, 1);
    }
    const to = clamp(t + cmd.throttle * throttleRate * dt, 0, 1);
    if (military === undefined || c.afterburnerGate === true) {
      return to;
    }
    return t <= military + 1e-9 && to > military ? military : to;
  };
  const throttle = c.throttle.map(lever);
  const pedalsTarget = clamp(pedalsHeld + cmd.yaw, -1, 1);
  const stickHeld = {
    pitch: held(c.stickHeld.pitch, cmd.pitchKeys),
    roll: held(c.stickHeld.roll, cmd.rollKeys),
  };
  return {
    ...(c.airbrake === undefined
      ? {}
      : { airbrake: cmd.airbrakeToggle ? 1 - c.airbrake : c.airbrake }),
    ...(c.brakeChute === undefined
      ? {}
      : {
          brakeChute: !cmd.brakeChute
            ? c.brakeChute
            : c.brakeChute === 'stowed'
              ? ('streamed' as const)
              : ('dropped' as const),
        }),
    ...(c.afterburnerGate === undefined
      ? {}
      : {
          // open once the key is let go at the stop; shut again below it
          afterburnerGate:
            throttle.some(atStop) && cmd.throttle <= 0
              ? true
              : c.afterburnerGate && throttle.some((t) => t > (military ?? 1) - 1e-6),
        }),
    stick: {
      pitch: clamp(stickHeld.pitch + cmd.pitch, -1, 1),
      roll: clamp(stickHeld.roll + cmd.roll, -1, 1),
    },
    stickHeld,
    pedals:
      c.pedals + clamp(pedalsTarget - c.pedals, -PEDAL_RATE_PER_S * dt, PEDAL_RATE_PER_S * dt),
    pedalsHeld,
    throttle,
    rpmLever: c.rpmLever.map((r, i) => {
      const e = data.engines[i];
      return e !== undefined && !isTurbofan(e) && e.prop.pitch !== 'fixed'
        ? clamp(r + cmd.rpm * RPM_LEVER_RATE_PER_S * dt, 0, 1)
        : r;
    }),
    ...(feathered === undefined ? {} : { feathered }),
    ...(c.trimRoll === undefined ? {} : { trimRoll: trimmed(c.trimRoll, cmd.trimRoll) }),
    ...(c.trimYaw === undefined ? {} : { trimYaw: trimmed(c.trimYaw, cmd.trimYaw) }),
    magnetos: c.magnetos.map((m, i) =>
      featherPressed(i) ? feathered?.[i] !== true : !cmd.engineStop && (toggleMagnetos ? !m : m),
    ),
    starter: c.starter.map(() => cmd.engineStart),
    flapNotch: clamp(c.flapNotch + cmd.flaps, 0, notches - 1),
    trim: hasTrim(airframe) ? clamp(c.trim + cmd.trim * TRIM_RATE_PER_S * dt, -1, 1) : 0,
    brakes: !data.gear.brakes ? 0 : parkingBrake ? 1 : clamp(cmd.brakes, 0, 1),
    parkingBrake,
    gearLever:
      cmd.gearToggle && airframe.fsim.gear.retractable
        ? c.gearLever === 'up'
          ? 'down'
          : 'up'
        : c.gearLever,
  };
}
