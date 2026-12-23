// The immutable description of one aircraft that the flight model runs on, built once at load
// by `buildAirframe` (spec §5.3). SI units and radians; points in the model frame.

import type { Vec3 } from '@usf/core';
import type { AircraftFlightData, EngineData } from './aircraft-data.js';
import type { PartModel } from './damage/parts.js';
import type { FuselageSection } from './elements/fuselage-flow.js';
import type {
  ControlKind,
  FsimControl,
  FsimEngine,
  FsimGearLeg,
  FsimPhysics,
  SurfaceKind,
} from './fsim.js';
import type { Mat3 } from './math.js';

export interface AirfoilParams {
  readonly alpha0Rad: number;
  readonly clMax: number;
  readonly cd0: number;
  readonly stallWidthRad: number;
  readonly cmAc: number;
}

export interface StripControl {
  /** fsim control node, e.g. `Aileron_R`. */
  readonly control: string;
  readonly kind: ControlKind;
  /** Flap effectiveness: change of zero-lift angle per radian of deflection. */
  readonly tau: number;
  /** Share of the strip's span covered by the control, (0, 1]. */
  readonly fraction: number;
  readonly chordRatio: number;
  /** Increase of the section clMax per radian of deflection (flaps; 0 for other controls). */
  readonly clMaxPerRad: number;
  /** Section pitching moment per radian of deflection (flaps with data for it). */
  readonly cmPerRad?: number;
}

export interface Strip {
  readonly surface: string;
  /** A strip on the body beside this surface: it goes with the surface (build.ts). */
  readonly carriedFrom?: string;
  readonly kind: SurfaceKind;
  /** −1 left, +1 right, 0 centre (a single central fin). */
  readonly side: -1 | 0 | 1;
  /** Quarter-chord point, model frame. */
  readonly point: Vec3;
  /** Unit chord line pointing forward (towards the leading edge), incidence included. */
  readonly chordDir: Vec3;
  /** Unit normal: the direction of positive lift. */
  readonly normal: Vec3;
  /** Unit outboard direction (dihedral included, sweep excluded). */
  readonly spanDir: Vec3;
  readonly areaM2: number;
  readonly chordM: number;
  /** 3-D lift slope per radian. */
  readonly liftSlope: number;
  readonly oswald: number;
  readonly aspectRatio: number;
  /** Tangent of the half-chord sweep (the lift slope at high Mach numbers). */
  readonly tanSweepHalf: number;
  readonly airfoil: AirfoilParams;
  readonly controls: readonly StripControl[];
  readonly slatted: boolean;
  /** clMax increase with the slat fully open (0 when not slatted). */
  readonly slatClMaxIncrement: number;
  /** The other panel of a biplane cell on the same side. */
  readonly biplanePartner?: string;
}

export interface BodyElement {
  readonly name: string;
  readonly point: Vec3;
  readonly cdAM2: number;
  readonly sideCdAM2: number;
  /** Scaled by the gear extension. */
  readonly gearTag: boolean;
}

/** A slender body or strake (elements/slender-body.ts). */
export interface SlenderBody {
  readonly name: string;
  readonly point: Vec3;
  readonly areaM2: number;
  readonly kp: number;
  readonly kv: number;
  readonly sideways: boolean;
}

/** An airbrake panel: a plate at its hinge, opened by its control. */
export interface Airbrake {
  readonly control: string;
  readonly point: Vec3;
  readonly areaM2: number;
}

export interface EngineElement {
  readonly index: number;
  readonly fsim: FsimEngine;
  readonly data: EngineData;
  readonly thrustPoint: Vec3;
  /** Unit thrust direction, model frame. */
  readonly thrustDir: Vec3;
  /** Unit spin axis; the shaft turns about `fsim.spinSign · spinAxis`. */
  readonly spinAxis: Vec3;
  /** Its propeller or mount broke off (damage model spec §4): no thrust, the shaft stops. */
  readonly broken?: boolean;
  /** Of the propeller; 0 for a jet. */
  readonly diameterM: number;
}

export interface GearLegElement {
  readonly index: number;
  readonly fsim: FsimGearLeg;
  readonly contact: Vec3;
  readonly staticLoadN: number;
  /**
   * Travel along the ground normal before the hard stop, m: the strut's travel plus the tyre's
   * deflection, acting as one spring.
   */
  readonly travelM: number;
  /** One of the main pair (the others: nose or tail leg). */
  readonly isMain: boolean;
  readonly stiffnessNm: number;
  readonly dampingNsm: number;
  /**
   * Normal force at which the leg breaks, N: 1.5 × its peak load in a touchdown at the design sink
   * speed (spec §6.9).
   */
  readonly ultimateLoadN: number;
  /** Sink speed the leg is designed for, m/s. */
  readonly designSinkMs: number;
  /** Broken off (damage model spec §4): no force; its wheel's hull points are not skipped. */
  readonly broken?: boolean;
  /**
   * Largest friction force per m/s of sliding, N·s/m: the low-speed friction gradient that the
   * explicit 1/60 s step integrates without oscillating (spec §6.7).
   */
  readonly frictionDampingNsm: number;
  readonly brakes: boolean;
  readonly steering: boolean;
}

export interface DownwashLink {
  /** Total wing reference area and aspect ratio. */
  readonly wingAreaM2: number;
  readonly wingAspectRatio: number;
  /** Wing-to-tail distance along the body axis, m (sets the lag `l_t / V`). */
  readonly tailArmM: number;
  /** Strength factor k of `ε = k · 2 CL_wing / (π A)`. */
  readonly factor: number;
}

/** Ground contact points, model frame, and the index of the part each belongs to. */
export interface HullPoints {
  readonly points: readonly Vec3[];
  readonly part: readonly number[];
}

export interface Airframe {
  readonly id: string;
  readonly massKg: number;
  readonly inertiaBody: Mat3;
  readonly strips: readonly Strip[];
  readonly bodies: readonly BodyElement[];
  readonly slenderBodies: readonly SlenderBody[];
  readonly airbrakes: readonly Airbrake[];
  /** The fuselage's section, from the colliders file's `Fuselage` primitive; none without it. */
  readonly fuselage?: FuselageSection;
  readonly engines: readonly EngineElement[];
  readonly legs: readonly GearLegElement[];
  /** Attitude resting on all legs at their static compression, rad (+ nose up). */
  readonly groundPitchRad: number;
  /** `COL_Hull` contact points, model frame. */
  readonly hull: readonly Vec3[];
  /**
   * Hull contact is used only when this holds (spec §6.9): the exported hull lies within the model
   * bounds, or it was replaced by the part primitives' corners (damage model).
   */
  readonly hullValid: boolean;
  /**
   * Contact points while retractable gear is not down and locked: `COL_Hull` wraps the aircraft on
   * its wheels, which are not there then. Without it (fixed gear, no parts) `hull` serves always.
   */
  readonly hullGearUp?: HullPoints;
  readonly controls: readonly FsimControl[];
  readonly downwash: DownwashLink | undefined;
  readonly nodes: ReadonlyMap<string, Vec3>;
  readonly data: AircraftFlightData;
  readonly fsim: FsimPhysics;
  /** Breakable parts (damage model spec §1); undefined without part primitives or `structure`. */
  readonly parts?: PartModel;
}
