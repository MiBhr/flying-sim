// Generic parser of the physics subset of an aircraft's `extras.fsim` (schema 1), for any
// aircraft id. Field names are converted to camelCase and degrees to radians here, so the rest
// of the flight model is SI with radians. Errors name the field (`fsim.<path>`).
// The per-aircraft `src/aircraft/<id>/model.ts` parsers stay for the renderer.

import type { Vec3 } from '@usf/core';
import type { InertiaProducts } from './inertia.js';

export type SurfaceKind = 'wing' | 'stab_h' | 'stab_v';
const CONTROL_KINDS = [
  'aileron',
  'elevator',
  'rudder',
  'flap',
  'trim_tab',
  // tabs that only show the roll and yaw trim of an aircraft that has them
  'aileron_tab',
  'rudder_tab',
  // of a fly-by-wire aircraft: moved by its flight control computer only
  'flaperon',
  'leading_edge_flap',
  'airbrake',
] as const;
const ENGINE_KINDS = [
  'piston_prop',
  'turboprop',
  'jet',
  'turbofan_afterburning',
  'electric',
] as const;
const GEAR_LEG_KINDS = ['wheel', 'nose_wheel', 'tail_wheel', 'skid'] as const;

export type ControlKind = (typeof CONTROL_KINDS)[number];
export type EngineKind = (typeof ENGINE_KINDS)[number];
export type GearLegKind = (typeof GEAR_LEG_KINDS)[number];

export interface FsimSurface {
  readonly name: string;
  readonly kind: SurfaceKind;
  readonly areaM2: number;
  /** Semi-span of this panel, m. */
  readonly spanM: number;
  readonly macM: number;
  readonly rootChordM: number;
  readonly tipChordM: number;
  readonly incidenceRad: number;
  readonly dihedralRad: number;
  readonly sweepLeRad: number;
  /** Aerodynamic centre (25 % MAC), model frame. */
  readonly ac: Vec3;
}

export interface FsimControl {
  readonly node: string;
  readonly kind: ControlKind;
  readonly surface: string;
  readonly commandSign: 1 | -1;
  /** `trailing_edge_down` or `trailing_edge_left`: the direction of a positive deflection. */
  readonly positive: string;
  readonly minRad: number;
  readonly maxRad: number;
  readonly restRad: number;
  readonly hinge: readonly [Vec3, Vec3];
  readonly areaM2: number;
  readonly chordRatio: number;
}

export interface FsimEngine {
  readonly node: string;
  readonly kind: EngineKind;
  /** Node name of the thrust point. */
  readonly thrustPoint: string;
  readonly thrustDir: '-Z';
  /** 0 for an engine without a propeller. */
  readonly propDiameterM: number;
  /** 0 for an engine without a propeller. */
  readonly blades: number;
  readonly spinSign: 1 | -1;
  readonly spinAxis: 'Z';
  readonly disc?: string;
  /** Variable nozzle: the petals turn about `axis` from closed to `openRad`. */
  readonly nozzle?: {
    readonly petals: readonly string[];
    readonly axis: string;
    readonly openRad: number;
  };
  /** Node of the afterburner's flame, hidden while it is off. */
  readonly flame?: string;
}

export interface FsimTurn {
  readonly node: string;
  readonly axis: string;
  /** Rotation from the rest pose: a door fully open, a steered wheel at full travel. */
  readonly maxRad: number;
  /** A door open only while the leg moves: shut again with the leg down. */
  readonly transit?: true;
}

export interface FsimGearLeg {
  /** Node name of the contact point. */
  readonly contact: string;
  readonly kind: GearLegKind;
  readonly radiusM: number;
  readonly strutTravelM: number;
  readonly steerable: boolean;
  readonly castering: boolean;
  readonly retract?: {
    readonly node: string;
    readonly axis: string;
    readonly retractedRad: number;
  };
  /** Doors of the leg's bay that the file gives an angle for: closed in the rest pose. */
  readonly doors: readonly FsimTurn[];
  readonly steer?: FsimTurn;
  /** Node that slides up the leg as the strut is compressed. */
  readonly oleo?: { readonly node: string; readonly axis: string };
}

export interface FsimMassLine {
  readonly part: string;
  readonly kg: number;
  /** Centre of mass of the line, model frame. */
  readonly cg: Vec3;
}

export interface FsimPhysics {
  readonly id: string;
  readonly name: string;
  readonly mass: {
    readonly emptyKg: number;
    readonly referenceKg: number;
    readonly maxTakeoffKg: number;
    readonly inertia: InertiaProducts;
    /** Mass budget lines (damage model spec §1); empty when the file has none. */
    readonly budget: readonly FsimMassLine[];
  };
  readonly dimensions: {
    readonly spanM: number;
    readonly wingAreaM2: number;
    readonly macM: number;
    readonly aspectRatio: number;
    /** Wing area with the part inside the fuselage, for files whose panels leave it out. */
    readonly wingAreaGrossM2?: number;
    readonly gapM?: number;
    readonly staggerM?: number;
  };
  readonly surfaces: readonly FsimSurface[];
  readonly controls: readonly FsimControl[];
  readonly engines: readonly FsimEngine[];
  readonly gear: {
    readonly retractable: boolean;
    readonly configuration: string;
    readonly legs: readonly FsimGearLeg[];
  };
  readonly slats?: { readonly kind: 'automatic'; readonly nodes: readonly string[] };
  readonly boundsM: { readonly min: Vec3; readonly max: Vec3 };
  readonly colliders: { readonly hullToleranceM: number };
}

type Doc = Readonly<Record<string, unknown>>;

const DEG = Math.PI / 180;

function fail(path: string, problem: string): never {
  throw new Error(`fsim.${path} ${problem}`);
}

function obj(owner: Doc, key: string, path: string): Doc {
  const value = owner[key];
  if (typeof value !== 'object' || value === null || Array.isArray(value)) {
    fail(`${path}${key}`, 'is missing or not an object');
  }
  return value as Doc;
}

function arr(owner: Doc, key: string, path: string): readonly Doc[] {
  const value = owner[key];
  if (!Array.isArray(value)) {
    fail(`${path}${key}`, 'is missing or not an array');
  }
  return value as Doc[];
}

function num(owner: Doc, key: string, path: string): number {
  const value = owner[key];
  if (typeof value !== 'number' || !Number.isFinite(value)) {
    fail(`${path}${key}`, 'is missing or not a number');
  }
  return value;
}

function optNum(owner: Doc, key: string, path: string): number | undefined {
  return owner[key] === undefined ? undefined : num(owner, key, path);
}

function str(owner: Doc, key: string, path: string): string {
  const value = owner[key];
  if (typeof value !== 'string') {
    fail(`${path}${key}`, 'is missing or not a string');
  }
  return value;
}

function oneOf<T extends string>(owner: Doc, key: string, path: string, allowed: readonly T[]): T {
  const value = str(owner, key, path);
  if (!(allowed as readonly string[]).includes(value)) {
    fail(`${path}${key}`, `is "${value}", expected one of ${allowed.join(', ')}`);
  }
  return value as T;
}

function sign(owner: Doc, key: string, path: string): 1 | -1 {
  const value = num(owner, key, path);
  if (value !== 1 && value !== -1) {
    fail(`${path}${key}`, 'must be 1 or -1');
  }
  return value;
}

function vec(owner: Doc, key: string, path: string): Vec3 {
  const v = obj(owner, key, path);
  const p = `${path}${key}.`;
  return { x: num(v, 'x', p), y: num(v, 'y', p), z: num(v, 'z', p) };
}

function surface(d: Doc, path: string): FsimSurface {
  return {
    name: str(d, 'name', path),
    kind: oneOf(d, 'kind', path, ['wing', 'stab_h', 'stab_v'] as const),
    areaM2: num(d, 'area_m2', path),
    spanM: num(d, 'span_m', path),
    macM: num(d, 'mac_m', path),
    rootChordM: num(d, 'root_chord_m', path),
    tipChordM: num(d, 'tip_chord_m', path),
    incidenceRad: num(d, 'incidence_deg', path) * DEG,
    dihedralRad: num(d, 'dihedral_deg', path) * DEG,
    sweepLeRad: num(d, 'sweep_le_deg', path) * DEG,
    ac: vec(d, 'ac_m', path),
  };
}

function control(d: Doc, path: string): FsimControl {
  const hinge = arr(d, 'hinge_m', path);
  const h0 = hinge[0];
  const h1 = hinge[1];
  if (hinge.length !== 2 || h0 === undefined || h1 === undefined) {
    fail(`${path}hinge_m`, 'must hold two points');
  }
  const point = (p: Doc, i: number): Vec3 => {
    const q = `${path}hinge_m.${i}.`;
    return { x: num(p, 'x', q), y: num(p, 'y', q), z: num(p, 'z', q) };
  };
  return {
    node: str(d, 'node', path),
    kind: oneOf(d, 'kind', path, CONTROL_KINDS),
    surface: str(d, 'surface', path),
    commandSign: sign(d, 'command_sign', path),
    positive: str(d, 'positive', path),
    minRad: num(d, 'min_deg', path) * DEG,
    maxRad: num(d, 'max_deg', path) * DEG,
    restRad: num(d, 'rest_deg', path) * DEG,
    hinge: [point(h0, 0), point(h1, 1)],
    areaM2: num(d, 'area_m2', path),
    chordRatio: num(d, 'chord_ratio', path),
  };
}

/** Kinds that drive a propeller. */
const PROPELLER_KINDS: readonly EngineKind[] = ['piston_prop', 'turboprop', 'electric'];

function strings(owner: Doc, key: string, path: string): readonly string[] {
  return (arr(owner, key, path) as readonly unknown[]).map((n, i) => {
    if (typeof n !== 'string') {
      fail(`${path}${key}.${i}`, 'is not a string');
    }
    return n;
  });
}

function turnOf(d: Doc, path: string, angleKey: string): FsimTurn {
  return {
    node: str(d, 'node', path),
    axis: str(d, 'axis', path),
    maxRad: num(d, angleKey, path) * DEG,
    ...(d.transit === true ? { transit: true as const } : {}),
  };
}

function engine(d: Doc, path: string): FsimEngine {
  const disc = d.disc;
  const kind = oneOf(d, 'kind', path, ENGINE_KINDS);
  const propeller = PROPELLER_KINDS.includes(kind);
  const nozzle = d.nozzle === undefined ? undefined : obj(d, 'nozzle', path);
  return {
    node: str(d, 'node', path),
    kind,
    thrustPoint: str(d, 'thrust_point', path),
    thrustDir: oneOf(d, 'thrust_dir', path, ['-Z'] as const),
    propDiameterM: propeller ? num(d, 'prop_diameter_m', path) : 0,
    blades: propeller ? num(d, 'blades', path) : 0,
    spinSign: sign(d, 'spin_sign', path),
    spinAxis: oneOf(d, 'spin_axis', path, ['Z'] as const),
    ...(typeof disc === 'string' ? { disc } : {}),
    ...(nozzle === undefined
      ? {}
      : {
          nozzle: {
            petals: strings(nozzle, 'petals', `${path}nozzle.`),
            axis: str(nozzle, 'axis', `${path}nozzle.`),
            openRad: num(nozzle, 'open_deg', `${path}nozzle.`) * DEG,
          },
        }),
    ...(typeof d.flame === 'string' ? { flame: d.flame } : {}),
  };
}

function gearLeg(d: Doc, path: string): FsimGearLeg {
  const kind = d.kind === undefined ? 'wheel' : oneOf(d, 'kind', path, GEAR_LEG_KINDS);
  const leg = {
    contact: str(d, 'contact', path),
    kind,
    radiusM: num(d, 'radius_m', path),
    strutTravelM: num(d, 'strut_travel_m', path),
    steerable: d.steerable === true,
    castering: d.castering === true,
    doors:
      d.doors === undefined
        ? []
        : (arr(d, 'doors', path) as readonly unknown[]).flatMap((x, i) =>
            // a door given by its name alone has no angle to open to: it stays as modelled
            typeof x === 'string' ? [] : [turnOf(x as Doc, `${path}doors.${i}.`, 'open_deg')],
          ),
    ...(d.steer === undefined
      ? {}
      : { steer: turnOf(obj(d, 'steer', path), `${path}steer.`, 'max_deg') }),
    ...(d.oleo === undefined
      ? {}
      : {
          oleo: {
            node: str(obj(d, 'oleo', path), 'node', `${path}oleo.`),
            axis: str(obj(d, 'oleo', path), 'axis', `${path}oleo.`),
          },
        }),
  };
  if (d.retract === undefined) {
    return leg;
  }
  const r = obj(d, 'retract', path);
  const rp = `${path}retract.`;
  return {
    ...leg,
    retract: {
      node: str(r, 'node', rp),
      axis: str(r, 'axis', rp),
      retractedRad: num(r, 'retracted_deg', rp) * DEG,
    },
  };
}

/** Parses `Aircraft.extras` (holding `fsim` as a JSON string) of any aircraft. */
export function parsePhysicsFsim(rootExtras: unknown): FsimPhysics {
  const raw =
    typeof rootExtras === 'object' && rootExtras !== null ? (rootExtras as Doc).fsim : undefined;
  if (typeof raw !== 'string') {
    fail('', 'is missing (expected a JSON string in Aircraft.extras.fsim)');
  }
  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch {
    fail('', 'is not valid JSON');
  }
  if (typeof parsed !== 'object' || parsed === null || Array.isArray(parsed)) {
    fail('', 'is not an object');
  }
  const doc = parsed as Doc;
  if (doc.domain !== 'aircraft') {
    fail('domain', `is ${JSON.stringify(doc.domain)}, expected "aircraft"`);
  }
  if (doc.schema !== 1) {
    fail('schema', `is ${JSON.stringify(doc.schema)}, expected 1`);
  }
  const frame = obj(doc, 'frame', '');
  if (
    frame.forward !== '-Z' ||
    frame.right !== '+X' ||
    frame.up !== '+Y' ||
    frame.units !== 'm,kg,deg'
  ) {
    fail('frame', 'must be forward -Z, right +X, up +Y, units "m,kg,deg"');
  }
  const mass = obj(doc, 'mass', '');
  const cg = vec(mass, 'cg_m', 'mass.');
  if (cg.x !== 0 || cg.y !== 0 || cg.z !== 0) {
    fail('mass.cg_m', 'must be 0,0,0 (the model origin is the centre of mass)');
  }
  const inertia = obj(mass, 'inertia_kgm2', 'mass.');
  const ip = 'mass.inertia_kgm2.';
  const dims = obj(doc, 'dimensions', '');
  const gapM = optNum(dims, 'gap_m', 'dimensions.');
  const staggerM = optNum(dims, 'stagger_m', 'dimensions.');
  const grossM2 = optNum(dims, 'wing_area_gross_m2', 'dimensions.');
  const gear = obj(doc, 'gear', '');
  const bounds = obj(doc, 'bounds_m', '');
  const colliders = obj(doc, 'colliders', '');
  const slats = doc.slats === undefined ? undefined : obj(doc, 'slats', '');
  return {
    id: str(doc, 'id', ''),
    name: str(doc, 'name', ''),
    mass: {
      emptyKg: num(mass, 'empty_kg', 'mass.'),
      referenceKg: num(mass, 'reference_kg', 'mass.'),
      maxTakeoffKg: num(mass, 'max_takeoff_kg', 'mass.'),
      inertia: {
        Ixx: num(inertia, 'Ixx', ip),
        Iyy: num(inertia, 'Iyy', ip),
        Izz: num(inertia, 'Izz', ip),
        Ixy: num(inertia, 'Ixy', ip),
        Ixz: num(inertia, 'Ixz', ip),
        Iyz: num(inertia, 'Iyz', ip),
      },
      budget:
        mass.budget === undefined
          ? []
          : arr(mass, 'budget', 'mass.').map((d, i) => ({
              part: str(d, 'part', `mass.budget.${i}.`),
              kg: num(d, 'kg', `mass.budget.${i}.`),
              cg: vec(d, 'cg_m', `mass.budget.${i}.`),
            })),
    },
    dimensions: {
      spanM: num(dims, 'span_m', 'dimensions.'),
      wingAreaM2: num(dims, 'wing_area_m2', 'dimensions.'),
      macM: num(dims, 'mac_m', 'dimensions.'),
      aspectRatio: num(dims, 'aspect_ratio', 'dimensions.'),
      ...(grossM2 === undefined ? {} : { wingAreaGrossM2: grossM2 }),
      ...(gapM === undefined ? {} : { gapM }),
      ...(staggerM === undefined ? {} : { staggerM }),
    },
    surfaces: arr(doc, 'surfaces', '').map((d, i) => surface(d, `surfaces.${i}.`)),
    controls: arr(doc, 'controls', '').map((d, i) => control(d, `controls.${i}.`)),
    engines: arr(doc, 'engines', '').map((d, i) => engine(d, `engines.${i}.`)),
    gear: {
      retractable: gear.retractable === true,
      configuration: str(gear, 'configuration', 'gear.'),
      legs: arr(gear, 'legs', 'gear.').map((d, i) => gearLeg(d, `gear.legs.${i}.`)),
    },
    ...(slats === undefined
      ? {}
      : {
          slats: {
            kind: oneOf(slats, 'kind', 'slats.', ['automatic'] as const),
            nodes: strings(slats, 'nodes', 'slats.'),
          },
        }),
    boundsM: { min: vec(bounds, 'min', 'bounds_m.'), max: vec(bounds, 'max', 'bounds_m.') },
    colliders: { hullToleranceM: num(colliders, 'hull_tolerance_m', 'colliders.') },
  };
}
