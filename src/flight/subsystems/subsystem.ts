// Layer 3 (spec §7.3): a subsystem is a small state machine plus continuous state, updated by a
// pure function. The aircraft is the list of subsystems `createSubsystems` builds for it.

import type { Vec3 } from '@usf/core';
import type { Airframe } from '../airframe.js';
import type { Air } from '../atmosphere.js';
import type { CockpitControls } from '../cockpit.js';

export interface BodyKinematics {
  /** Velocity relative to the air, body frame, m/s. */
  readonly velocityBody: Vec3;
  /** Angular velocity, body frame, rad/s. */
  readonly omegaBody: Vec3;
  readonly altitudeM: number;
}

/** A force at a point, or a pure torque, body frame. */
export interface Load {
  readonly force: Vec3;
  readonly point: Vec3;
  readonly torque?: Vec3;
}

/** What the accelerometers and gyros of a flight control system measure. */
export interface MeasuredMotion {
  /** Acceleration less gravity, body frame, m/s². */
  readonly specificForceBody: Vec3;
  /** The world's vertical, body frame. */
  readonly upBody: Vec3;
  /** A wheel bears on the ground. */
  readonly onGround: boolean;
}

export interface SubsystemContext {
  readonly cockpit: CockpitControls;
  readonly kinematics: BodyKinematics;
  readonly air: Air;
  readonly airspeedMs: number;
  /** Of the step before; undefined in the trim solver. */
  readonly motion?: MeasuredMotion | undefined;
  /** Outputs of the subsystems before this one in registry order. */
  readonly outputs: Readonly<Record<string, number>>;
}

// method syntax on purpose: a `Subsystem<EngineState>` is usable as a `Subsystem<unknown>`
export interface Subsystem<S> {
  readonly id: string;
  init(airframe: Airframe): S;
  update(state: S, ctx: SubsystemContext, dt: number): S;
  loads?(state: S, ctx: SubsystemContext): readonly Load[];
  outputs?(state: S): Readonly<Record<string, number>>;
  /**
   * The state this subsystem settles to under constant inputs (spec §7.5: the trim solver needs
   * rpm at equilibrium, surfaces at their targets). Without it the state is taken as is.
   */
  steady?(state: S, ctx: SubsystemContext): S;
  /** Angular momentum of what the subsystem spins (propellers, rotary engines), body frame. */
  rotorMomentumBody?(state: S): Vec3;
}
