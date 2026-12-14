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

export type AltitudeLaw = 'unsupercharged' | { readonly ratedAltitudeM: number };

export interface EngineData extends Sourced {
  readonly powerKw: number;
  readonly rpmRated: number;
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
  readonly prop:
    | { readonly pitch: 'fixed'; readonly pitchM: number }
    | {
        readonly pitch: 'constant_speed';
        readonly pitchM: number;
        readonly pitchRangeM: readonly [number, number];
        readonly rpmRange: readonly [number, number];
      };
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
  };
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
    if (e.rotary !== (e.engineInertiaKgM2 !== undefined)) {
      fail(`engines.${i}.engineInertiaKgM2`, 'must be given exactly for a rotary engine');
    }
  });
  requireSource(data.gear, 'gear');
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
