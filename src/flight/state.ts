// Aircraft state (spec §7.2, §7.4): plain serialisable data, one ECS component. The flight system
// writes it; only `status` is written by the status system.

import type { Vec3 } from '@usf/core';
import { type ComponentType, defineComponent, type Entity } from '@usf/world';
import type { CockpitControls } from './cockpit.js';
import type { PilotCommands } from './commands.js';

export type CrashReason = 'airframe_impact' | 'gear_overload' | 'gear_up_landing' | 'collision';

export interface FlightStatus {
  readonly mode: 'flying' | 'on_ground' | 'crashed';
  readonly reason?: CrashReason;
}

/** Read-only view for the renderer and instruments. */
/**
 * One source of the loads on the aircraft (HUD telemetry): force and moment about the centre of
 * mass, body axes (x right, y up, z aft). `id`: a surface kind (`wing`, `stab_h`, `stab_v`, …),
 * `body` (fuselage and other drag bodies), a subsystem id (`engine_1`, …), `gear` or `hull`.
 * Their sum is the step's total load; gravity is not among them (the physics system applies it).
 */
export interface LoadSource {
  readonly id: string;
  readonly forceBodyN: Vec3;
  readonly torqueBodyNm: Vec3;
}

export interface FlightOutputs {
  readonly iasMs: number;
  readonly tasMs: number;
  readonly altitudeM: number;
  readonly verticalSpeedMs: number;
  readonly alphaRad: number;
  readonly betaRad: number;
  readonly mach: number;
  readonly rpm: readonly number[];
  readonly shaftAngleRad: readonly number[];
  readonly deflectionsRad: Readonly<Record<string, number>>;
  readonly gearExtension: number;
  readonly gearCompressionM: readonly number[];
  /** The step's loads by source, in a fixed order. */
  readonly loads: readonly LoadSource[];
}

export interface AircraftStateData {
  readonly commands: PilotCommands;
  readonly cockpit: CockpitControls;
  /** Layer 3, keyed by subsystem id, each owned by its module. */
  readonly subsystems: Readonly<Record<string, unknown>>;
  readonly aero: { readonly downwashRad: number };
  readonly status: FlightStatus;
  readonly outputs: FlightOutputs;
}

/** Spec §6.10: emitted by the collision system (built with the second vehicle). */
export interface CollisionEvent {
  readonly a: Entity;
  readonly b: Entity;
  readonly point: Vec3;
  readonly relativeSpeedMs: number;
}

export const EMPTY_OUTPUTS: FlightOutputs = {
  iasMs: 0,
  tasMs: 0,
  altitudeM: 0,
  verticalSpeedMs: 0,
  alphaRad: 0,
  betaRad: 0,
  mach: 0,
  rpm: [],
  shaftAngleRad: [],
  deflectionsRad: {},
  gearExtension: 1,
  gearCompressionM: [],
  loads: [],
};

export const NO_COMMANDS: PilotCommands = {
  pitch: 0,
  roll: 0,
  pitchKeys: 0,
  rollKeys: 0,
  stickCenter: false,
  yaw: 0,
  throttle: 0,
  throttleAbsolute: false,
  rpm: 0,
  engineStart: false,
  engineStop: false,
  magnetosToggle: false,
  flaps: 0,
  trim: 0,
  brakes: 0,
  gearToggle: false,
  reset: false,
};

export const AircraftState: ComponentType<AircraftStateData> = defineComponent<AircraftStateData>(
  'AircraftState',
  {
    commands: NO_COMMANDS,
    cockpit: {
      stick: { pitch: 0, roll: 0 },
      stickHeld: { pitch: 0, roll: 0 },
      pedals: 0,
      throttle: [],
      rpmLever: [],
      magnetos: [],
      starter: [],
      flapNotch: 0,
      trim: 0,
      brakes: 0,
      parkingBrake: false,
      gearLever: 'down',
    },
    subsystems: {},
    aero: { downwashRad: 0 },
    status: { mode: 'flying' },
    outputs: EMPTY_OUTPUTS,
  },
);
