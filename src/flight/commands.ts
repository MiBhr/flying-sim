// Layer 1 (spec §5.2, §7.7): what the pilot asks for in this step, read from the input actions.
// Command filters (assists, autopilot) sit between this layer and the cockpit.

import type { InputReader } from '@usf/core';
import type { FlightStatus } from './state.js';

export interface PilotCommands {
  /** [−1, 1]; +1 nose up. */
  readonly pitch: number;
  /** [−1, 1]; +1 right wing down. */
  readonly roll: number;
  /**
   * Stick keys, a rate −1 … +1 (signs of `pitch`): they move the held stick, which stays where
   * they leave it. `pitch` and `roll` (a gamepad stick) add to it directly.
   */
  readonly pitchKeys: number;
  readonly rollKeys: number;
  /** Puts the held stick back in the middle. */
  readonly stickCenter: boolean;
  /** [−1, 1]; +1 nose right. The pedal axis (a gamepad): it adds to the held pedals. */
  readonly yaw: number;
  /** Pedal keys, a rate −1 … +1 (signs of `yaw`): they move the held pedals, which stay put. */
  readonly yawKeys: number;
  /** Puts the held pedals back in the middle. */
  readonly pedalsCenter: boolean;
  /** Lever rate −1 … +1, or the lever position [0, 1] when `throttleAbsolute`. */
  readonly throttle: number;
  readonly throttleAbsolute: boolean;
  /** RPM lever rate −1 … +1 (constant-speed propellers). */
  readonly rpm: number;
  /** Held: the starters turn. */
  readonly engineStart: boolean;
  readonly engineStop: boolean;
  readonly magnetosToggle: boolean;
  /** One notch up (−1) or down (+1) on this step. */
  readonly flaps: -1 | 0 | 1;
  /** Trim rate −1 … +1; +1 nose up. */
  readonly trim: number;
  /** Trim rates −1 … +1 of the ailerons (+1 right wing down) and rudders (+1 nose right). */
  readonly trimRoll?: number;
  readonly trimYaw?: number;
  /** Per engine: its feathering button, pressed in this step (propellers that can be feathered). */
  readonly feather?: readonly boolean[];
  /** [0, 1]. */
  readonly brakes: number;
  readonly gearToggle: boolean;
  /** Airbrakes out or in (aircraft that have them). */
  readonly airbrakeToggle: boolean;
  /** Streams the brake parachute; pressed again, drops it. Aircraft that have one. */
  readonly brakeChute: boolean;
  readonly reset: boolean;
}

export type CommandFilter = (
  commands: PilotCommands,
  ctx: { readonly status: FlightStatus },
) => PilotCommands;

function axis(input: InputReader, action: string): number {
  return Math.min(1, Math.max(-1, input.axis(action)));
}

export function readCommands(input: InputReader): PilotCommands {
  const flapsDown = input.pressed('flapsDown');
  const flapsUp = input.pressed('flapsUp');
  return {
    pitch: axis(input, 'pitch'),
    roll: axis(input, 'roll'),
    pitchKeys: axis(input, 'pitchKeys'),
    rollKeys: axis(input, 'rollKeys'),
    stickCenter: input.pressed('stickCenter'),
    yaw: axis(input, 'yaw'),
    yawKeys: axis(input, 'yawKeys'),
    pedalsCenter: input.pressed('pedalsCenter'),
    throttle: axis(input, 'throttle'),
    throttleAbsolute: false,
    rpm: axis(input, 'rpm'),
    engineStart: input.isDown('engineStart'),
    engineStop: input.pressed('engineStop'),
    magnetosToggle: input.pressed('magnetos'),
    flaps: flapsDown === flapsUp ? 0 : flapsDown ? 1 : -1,
    trim: axis(input, 'trim'),
    trimRoll: axis(input, 'trimRoll'),
    trimYaw: axis(input, 'trimYaw'),
    feather: [input.pressed('featherLeft'), input.pressed('featherRight')],
    brakes: input.isDown('brakes') ? 1 : 0,
    gearToggle: input.pressed('gear'),
    airbrakeToggle: input.pressed('airbrake'),
    brakeChute: input.pressed('brakeChute'),
    reset: input.pressed('reset'),
  };
}

export function applyFilters(
  commands: PilotCommands,
  filters: readonly CommandFilter[],
  ctx: { readonly status: FlightStatus },
): PilotCommands {
  return filters.reduce((c, filter) => filter(c, ctx), commands);
}
