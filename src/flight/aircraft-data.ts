// Per-aircraft flight data (spec §6.7): only what the geometry in `extras.fsim` cannot give.
// Each object carries a `source` (a published figure with its reference, a spec row, or
// "assumed: <reason>"). Units are in the field names; angles in degrees, converted by the builder.

import type { Vec3 } from '@usf/core';
import type { FsimPhysics } from './fsim.js';

export interface Sourced {
  readonly source: string;
}

export interface AirfoilData extends Sourced {
  readonly alpha0Deg: number;
  readonly clMax: number;
  readonly cd0: number;
  readonly stallWidthDeg: number;
  /** Section pitching moment about the quarter chord (negative: nose down). */
  readonly cmAc: number;
}

export interface BodyData extends Sourced {
  readonly name: string;
  /** Model frame, m. */
  readonly point: Vec3;
  /** Drag area along the body axis, m². */
  readonly cdAM2: number;
  /** Drag area across the body (sideslip and vertical flow), m². */
  readonly sideCdAM2: number;
}

export interface ExtraDragData extends Sourced {
  readonly name: string;
  readonly point: Vec3;
  readonly cdAM2: number;
  /** `gear`: scaled by the gear extension (retractable gear). */
  readonly tag?: 'gear';
}

/** Full power in one gear of a supercharger's drive, held up to its rated altitude. */
export interface BlowerGear {
  readonly powerKw: number;
  readonly ratedAltitudeM: number;
}

/**
 * How full power falls with height. A supercharger with more than one gear (`blowerGears`, the
 * lowest first) runs in the gear that gives the most power at the height flown.
 */
export type AltitudeLaw =
  | 'unsupercharged'
  | { readonly ratedAltitudeM: number }
  | { readonly blowerGears: readonly BlowerGear[] };

export interface PistonEngineData extends Sourced {
  readonly kind?: 'piston_prop';
  readonly powerKw: number;
  readonly rpmRated: number;
  /**
   * Propeller turns per turn of the crankshaft, for a geared engine. All speeds here are the
   * propeller's; the instruments show the crankshaft's.
   */
  readonly reductionGear?: number;
  readonly altitudeLaw: AltitudeLaw;
  /** Rotary engine: the engine turns with the propeller. */
  readonly rotary: boolean;
  /** Polar moment of the propeller, spinner and crankshaft, kg·m². */
  readonly rotatingInertiaKgM2: number;
  /** Rotary engines only: polar moment of the cylinders and crankcase that turn with the propeller. */
  readonly engineInertiaKgM2?: number;
  /** Fraction of full power at closed throttle (idle). */
  readonly idleFraction: number;
  readonly start?: {
    readonly catchRpm?: number;
    readonly crankTimeoutS?: number;
    readonly starterTorqueNm?: number;
  };
  /**
   * Fuel for this engine at the reference mass, kg, and its consumption, kg/(kW·h), at 60 % power
   * or less and at full power (linear between). Without it the fuel burnt is left out.
   */
  readonly fuel?: { readonly kg: number; readonly sfcKgKwh: readonly [number, number] };
  readonly prop:
    | { readonly pitch: 'fixed'; readonly pitchM: number }
    | {
        /** Hydraulic hub with two blade settings and no governor: the lever picks one of them. */
        readonly pitch: 'two_position';
        /** Geometric pitch of the fine setting (take-off and climb) and of the coarse one, m. */
        readonly pitchM: number;
        readonly coarsePitchM: number;
        /** How fast the oil turns the blades, deg/s. */
        readonly pitchRateDegS: number;
      }
    | {
        readonly pitch: 'constant_speed';
        readonly pitchM: number;
        readonly pitchRangeM: readonly [number, number];
        readonly rpmRange: readonly [number, number];
        /** Pitch of the feathered blades and how fast the feathering pump turns them, deg/s. */
        readonly featherPitchM?: number;
        readonly featherRateDegS?: number;
      };
}

/** Low-bypass turbofan with an afterburner (subsystems/turbofan.ts). */
export interface TurbofanData extends Sourced {
  readonly kind: 'turbofan_afterburning';
  /** Sea-level static thrust without and with the afterburner, N. */
  readonly dryThrustN: number;
  readonly maxThrustN: number;
  /** Throttle ratio: θ0 above which the turbine temperature limits the thrust (Mattingly). */
  readonly throttleRatio: number;
  /** Thrust-specific fuel consumption without and with the afterburner, kg/(N·s). */
  readonly dryTsfc: number;
  readonly maxTsfc: number;
  /** Fuel on board at the reference mass, kg. */
  readonly fuelKg: number;
  /** Capture area of the intakes, m² (drag of a stopped engine). */
  readonly captureAreaM2: number;
  /** Speed of the fan spool at 100 %, rpm, and the polar moment of both spools. */
  readonly rpmRated: number;
  readonly rotatingInertiaKgM2: number;
  /** Idle speed, share of 100 %, and idle thrust, share of the dry thrust. */
  readonly idleSpeed: number;
  readonly idleThrust: number;
  /** Idle to full dry thrust, s. */
  readonly spoolUpS: number;
  /** Lever position of full dry thrust (military power), [0, 1]; the afterburner is above it. */
  readonly militaryLever: number;
  readonly start: {
    /** Speed the starter turns the engine to, speed at which it lights, shares of 100 %. */
    readonly starterSpeed: number;
    readonly lightSpeed: number;
    readonly timeoutS: number;
  };
  /**
   * Thrust of the installed engine read from the type's own charts, N at the height it is given
   * for; in place of the generic lapse with height and Mach number. Between the heights the thrust
   * over the air pressure is interpolated. Rows by rising height, points by rising Mach number.
   */
  readonly installed?: readonly {
    readonly altitudeM: number;
    readonly dry: readonly (readonly [mach: number, thrustN: number])[];
    readonly max: readonly (readonly [mach: number, thrustN: number])[];
  }[];
}

export type EngineData = PistonEngineData | TurbofanData;

export function isTurbofan(e: EngineData): e is TurbofanData {
  return e.kind === 'turbofan_afterburning';
}

/** The piston data of an engine; throws for another kind. */
export function pistonData(e: EngineData): PistonEngineData {
  if (isTurbofan(e)) {
    throw new Error('flight data: a piston engine is needed here');
  }
  return e;
}

/**
 * Flight at high Mach number (elements/compressibility.ts). Without it the aerodynamics are those
 * of M = 0.
 */
export interface CompressibilityData extends Sourced {
  /** Drag-divergence Mach number (Raymer: the Boeing definition, ΔCD 0.002). */
  readonly mDragDivergence: number;
  /** Largest cross-section less the intakes' capture area, m². */
  readonly maxAreaM2: number;
  /** Length less the part of constant section, m. */
  readonly lengthM: number;
  /** Wave drag over that of the Sears-Haack body (Raymer's E_WD). */
  readonly waveDragEfficiency: number;
  readonly sweepLeDeg: number;
  /** Share of the maximum lift lost to shocks from Mach 0.95 up. */
  readonly clMaxLoss: number;
  /**
   * Rise of the zero-lift drag coefficient over the subsonic one, on the gross wing area, read from
   * the type's own chart; in place of the wave drag estimated from the shape.
   */
  readonly dragRise?: readonly (readonly [mach: number, cd: number])[];
}

/**
 * A slender body or strake: normal force q·S·(Kp·sin α·cos α + Kv·sin²α·cos α), potential and
 * vortex lift after Polhamus (NASA TN D-3767).
 */
export interface SlenderBodyData extends Sourced {
  readonly name: string;
  readonly point: Vec3;
  readonly areaM2: number;
  readonly kp: number;
  readonly kv: number;
  /** Also across, in a sideslip (a round body; not a strake). */
  readonly sideways: boolean;
}

/** Fly-by-wire flight control system (subsystems/flight-control.ts). */
export interface FlyByWireData extends Sourced {
  readonly maxG: number;
  readonly minG: number;
  /** Highest load factor the stick asks for with the gear down. */
  readonly gearDownMaxG: number;
  readonly alphaMaxDeg: number;
  readonly alphaMinDeg: number;
  readonly rollRateDegS: number;
  readonly sideslipMaxDeg: number;
  /** Trailing-edge flap (flaperon) droop with the gear handle down, deg. */
  readonly droopDeg: number;
  /** Airspeeds (IAS) between which the droop is taken out, km/h. */
  readonly droopOutKmh: readonly [number, number];
  /** Section clMax added by full droop, and by the leading-edge flaps fully down. */
  readonly droopClMax: number;
  readonly leadingEdgeClMax: number;
  /** Nose-wheel steering: full travel, and the ground speeds between which it fades, km/h. */
  readonly steerMaxDeg: number;
  readonly steerFadeKmh: readonly [number, number];
  /** Surface rates, deg/s. */
  readonly ratesDegS: {
    readonly elevator: number;
    readonly flaperon: number;
    readonly rudder: number;
    readonly leading_edge_flap: number;
    readonly airbrake: number;
  };
  /**
   * For an aircraft without airbrake panels: the switch turns the rudders outboard against each
   * other and raises the flaperons together, deg.
   */
  readonly speedBrake?: { readonly rudderDeg: number; readonly flaperonDeg: number };
  /** Tighter limits above a Mach number. */
  readonly highMach?: {
    readonly mach: number;
    readonly maxG: number;
    readonly minG: number;
    readonly alphaMaxDeg: number;
  };
  /**
   * Leading-edge flaps that go fully down at one angle of attack and up again at a lower one, below
   * a Mach number, and with the flaps; in place of the continuous schedule.
   */
  readonly leadingEdgeSwitch?: {
    readonly downAlphaDeg: number;
    readonly upAlphaDeg: number;
    readonly maxMach: number;
  };
  /** Angle of both ailerons with the stick in the middle, deg (positive: trailing edge down). */
  readonly aileronNeutralDeg?: number;
  /** Aileron travel that shrinks between two angles of attack to `toDeg`, deg. */
  readonly aileronFade?: {
    readonly alphaDeg: readonly [number, number];
    readonly toDeg: number;
  };
  /** Tailplane halves turned against each other at full roll command, deg; not with the
   * leading-edge flaps down. */
  readonly tailRollDeg?: number;
}

/** Brake parachute (subsystems/brake-chute.ts). */
export interface BrakeChuteData extends Sourced {
  /** Node the parachute's line pulls at. */
  readonly attachNode: string;
  readonly areaM2: number;
  /** Drag coefficient of the open canopy on `areaM2`, in the wake of the aircraft. */
  readonly cd: number;
  /** From the pull of the handle to the open canopy, s. */
  readonly openingS: number;
  /** Load at which the weak link in the line parts, N. */
  readonly weakLinkN: number;
}

interface PublishedBase extends Sourced {
  readonly massKg: number;
}

export type PublishedFigure =
  | (PublishedBase & {
      readonly kind: 'vmax';
      readonly kmh: number;
      readonly altitudeM: number;
      readonly config: { readonly gearDown: boolean; readonly flapsDeg: number };
    })
  | (PublishedBase & {
      readonly kind: 'time_to_altitude';
      readonly altitudeM: number;
      readonly seconds: number;
    })
  | (PublishedBase & {
      readonly kind: 'climb_rate';
      readonly ms: number;
      readonly altitudeM: number;
    })
  | (PublishedBase & {
      readonly kind: 'stall' | 'landing_speed';
      readonly kmh: number;
      readonly flapsDeg: number;
    })
  | (PublishedBase & { readonly kind: 'ceiling'; readonly altitudeM: number })
  | (PublishedBase & { readonly kind: 'takeoff_roll'; readonly m: number });

export interface Calibration {
  readonly cd0: number;
  readonly clMax: number;
  readonly power: number;
  readonly propEfficiency: number;
}

export interface AircraftFlightData {
  readonly id: string;
  /** Keyed by a prefix of the panel names (`Wing_Upper` covers `Wing_Upper_L`/`_R`); longest prefix wins. */
  readonly airfoils: Readonly<Record<string, AirfoilData>>;
  readonly bodies: readonly BodyData[];
  readonly extraDrag: readonly ExtraDragData[];
  /** One entry per `fsim.engines`, same order. */
  readonly engines: readonly EngineData[];
  readonly linkages?: {
    readonly stickRateDegS?: number;
    readonly flapRateDegS?: number;
    readonly throttleRatePerS?: number;
    /** A stick and pedals that springs centre: rates of the keys and of the return, per second. */
    readonly springCentred?: { readonly keyRatePerS: number; readonly returnRatePerS: number };
  };
  readonly compressibility?: CompressibilityData;
  readonly slenderBodies?: readonly SlenderBodyData[];
  readonly flyByWire?: FlyByWireData;
  readonly brakeChute?: BrakeChuteData;
  readonly gear: Sourced & {
    readonly brakes: boolean;
    readonly tailWheelSteering: boolean;
    readonly retractTimeS?: number;
  };
  /** Present exactly when fsim has flap controls. */
  readonly flaps?: Sourced & {
    readonly notchesDeg: readonly number[];
    /** Increase of the section `clMax` at full flap, on the strips the flaps cover. */
    readonly clMaxIncrement: number;
    /** Section pitching moment at full flap about the quarter chord (nose down: negative). */
    readonly cmIncrement?: number;
  };
  /** Present exactly when fsim has slats. */
  readonly slats?: Sourced & {
    readonly openAlphaDeg: readonly [number, number];
    readonly clMaxIncrement: number;
  };
  /**
   * Ground-adjustable rigging (spec §7.7). Aircraft without an in-flight trim device fly hands-off
   * at the speed and power it was set for.
   */
  readonly rigging?: Sourced & {
    /** Added to the fsim incidence of every `stab_h` panel, deg. */
    readonly stabilizerIncidenceDeg?: number;
    /**
     * Left wing panels minus right wing panels, deg (half added left, half taken right): offsets
     * the engine's torque reaction in roll.
     */
    readonly wingIncidenceDifferenceDeg?: number;
    /**
     * Added to the fsim incidence of every `stab_v` panel, deg (positive along the panel's +X
     * normal): offsets the slipstream swirl and P-factor in yaw.
     */
    readonly finOffsetDeg?: number;
  };
  /**
   * Share of the lift that the slipstream adds to a wing strip and that a jet of finite width
   * really gives (default 1, the whole of it). Strip theory takes the jet as wide as the wing; one
   * no wider than the chord is long turns aside instead, and adds only a third or so (Smelt &
   * Davies, ARC R&M 1788). It matters at take-off with powerful engines over flaps.
   */
  readonly slipstreamLift?: Sourced & { readonly share: number };
  /** Trim speed of the airborne start for aircraft with a trim tab. */
  readonly cruiseKmh: number;
  readonly published: readonly PublishedFigure[];
  readonly crash?: {
    /**
     * Sink speed the gear absorbs at its limit load, m/s (default 3); a leg breaks at 1.5 × that
     * load (spec §6.9).
     */
    readonly gearSinkMs?: number;
    /** Normal speed at which an airframe (hull) point hitting the ground is a crash, m/s. */
    readonly airframeImpactMs?: number;
  };
  /**
   * Airframe strength (damage model spec §2): the limit load factor of the design rules the type
   * was built to; parts break at 1.5 × the loads it gives. Without it there is no damage model.
   */
  readonly structure?: Sourced & { readonly limitLoadFactor: number };
  readonly calibration: Calibration;
}

function fail(path: string, problem: string): never {
  throw new Error(`flight data ${path}: ${problem}`);
}

function requireSource(owner: Sourced, path: string): void {
  if (owner.source.trim() === '') {
    fail(`${path}.source`, 'is empty');
  }
}

/** Airfoil of a panel: the longest key that prefixes its name. */
export function airfoilFor(data: AircraftFlightData, surface: string): AirfoilData | undefined {
  let best: string | undefined;
  for (const key of Object.keys(data.airfoils)) {
    if (surface.startsWith(key) && (best === undefined || key.length > best.length)) {
      best = key;
    }
  }
  return best === undefined ? undefined : data.airfoils[best];
}

/** Throws naming the path when the data does not fit its aircraft or the rules of spec §6.7–§6.8. */
export function validateFlightData(data: AircraftFlightData, fsim: FsimPhysics): void {
  if (data.id !== fsim.id) {
    fail('id', `is ${data.id}, the model is ${fsim.id}`);
  }
  for (const s of fsim.surfaces) {
    if (airfoilFor(data, s.name) === undefined) {
      fail('airfoils', `no entry covers surface ${s.name}`);
    }
  }
  for (const [key, airfoil] of Object.entries(data.airfoils)) {
    if (!fsim.surfaces.some((s) => s.name.startsWith(key))) {
      fail(`airfoils.${key}`, 'matches no surface');
    }
    requireSource(airfoil, `airfoils.${key}`);
  }
  data.bodies.forEach((b, i) => {
    requireSource(b, `bodies.${i}`);
  });
  data.extraDrag.forEach((b, i) => {
    requireSource(b, `extraDrag.${i}`);
  });
  if (data.engines.length !== fsim.engines.length) {
    fail('engines', `has ${data.engines.length} entries, the model has ${fsim.engines.length}`);
  }
  data.engines.forEach((e, i) => {
    requireSource(e, `engines.${i}`);
    const jet = fsim.engines[i]?.kind === 'turbofan_afterburning';
    if (isTurbofan(e) !== jet) {
      fail(`engines.${i}.kind`, `does not fit the model's ${fsim.engines[i]?.kind}`);
    }
    if (!isTurbofan(e) && e.rotary !== (e.engineInertiaKgM2 !== undefined)) {
      fail(`engines.${i}.engineInertiaKgM2`, 'must be given exactly for a rotary engine');
    }
  });
  requireSource(data.gear, 'gear');
  data.slenderBodies?.forEach((b, i) => {
    requireSource(b, `slenderBodies.${i}`);
  });
  if (data.compressibility !== undefined) {
    requireSource(data.compressibility, 'compressibility');
  }
  if (data.flyByWire !== undefined) {
    requireSource(data.flyByWire, 'flyByWire');
  }
  if (data.brakeChute !== undefined) {
    requireSource(data.brakeChute, 'brakeChute');
  }
  const computed = fsim.controls.some(
    (c) => c.kind === 'flaperon' || c.kind === 'leading_edge_flap',
  );
  if (computed && data.flyByWire === undefined) {
    fail('flyByWire', 'must be given when the model has flaperons or leading-edge flaps');
  }
  if (data.rigging !== undefined) {
    requireSource(data.rigging, 'rigging');
  }
  if (data.structure !== undefined) {
    requireSource(data.structure, 'structure');
    if (!(Number.isFinite(data.structure.limitLoadFactor) && data.structure.limitLoadFactor > 1)) {
      fail('structure.limitLoadFactor', 'must be a finite number above 1');
    }
  }
  if ((data.gear.retractTimeS !== undefined) !== fsim.gear.retractable) {
    fail('gear.retractTimeS', 'must be given exactly for retractable gear');
  }
  const hasFlaps = fsim.controls.some((c) => c.kind === 'flap');
  if ((data.flaps !== undefined) !== hasFlaps) {
    fail('flaps', 'must be given exactly when the model has flaps');
  }
  if ((data.slats !== undefined) !== (fsim.slats !== undefined)) {
    fail('slats', 'must be given exactly when the model has slats');
  }
  const vmax = data.published.filter((p) => p.kind === 'vmax');
  if (vmax.length !== 1) {
    fail('published', 'needs exactly one vmax figure');
  }
  if (!data.published.some((p) => p.kind === 'climb_rate' || p.kind === 'time_to_altitude')) {
    fail('published', 'needs a climb_rate or time_to_altitude figure');
  }
  data.published.forEach((p, i) => {
    requireSource(p, `published.${i}`);
    if (!(p.massKg > 0)) {
      fail(`published.${i}.massKg`, 'must be positive');
    }
  });
  for (const [key, value] of Object.entries(data.calibration)) {
    if (!(value >= 0.7 && value <= 1.4)) {
      fail(`calibration.${key}`, `is ${value}, allowed range [0.7, 1.4]`);
    }
  }
}
