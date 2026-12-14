// Generic parser of the physics subset of an aircraft's `extras.fsim` (schema 1), for any
// aircraft id. Field names are converted to camelCase and degrees to radians here, so the rest
// of the flight model is SI with radians. Errors name the field (`fsim.<path>`).
// The per-aircraft `src/aircraft/<id>/model.ts` parsers stay for the renderer.

import type { Vec3 } from '@usf/core';
import type { InertiaProducts } from './inertia.js';

export type SurfaceKind = 'wing' | 'stab_h' | 'stab_v';
export type ControlKind = 'aileron' | 'elevator' | 'rudder' | 'flap' | 'trim_tab';
export type EngineKind = 'piston_prop' | 'turboprop' | 'jet' | 'electric';
export type GearLegKind = 'wheel' | 'tail_wheel' | 'skid';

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
  readonly propDiameterM: number;
  readonly blades: number;
  readonly spinSign: 1 | -1;
  readonly spinAxis: 'Z';
  readonly disc?: string;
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
    kind: oneOf(d, 'kind', path, ['aileron', 'elevator', 'rudder', 'flap', 'trim_tab'] as const),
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

function engine(d: Doc, path: string): FsimEngine {
  const disc = d.disc;
  return {
    node: str(d, 'node', path),
    kind: oneOf(d, 'kind', path, ['piston_prop', 'turboprop', 'jet', 'electric'] as const),
    thrustPoint: str(d, 'thrust_point', path),
    thrustDir: oneOf(d, 'thrust_dir', path, ['-Z'] as const),
    propDiameterM: num(d, 'prop_diameter_m', path),
    blades: num(d, 'blades', path),
    spinSign: sign(d, 'spin_sign', path),
    spinAxis: oneOf(d, 'spin_axis', path, ['Z'] as const),
    ...(typeof disc === 'string' ? { disc } : {}),
  };
}

function gearLeg(d: Doc, path: string): FsimGearLeg {
  const kind =
    d.kind === undefined
      ? 'wheel'
      : oneOf(d, 'kind', path, ['wheel', 'tail_wheel', 'skid'] as const);
  const leg = {
    contact: str(d, 'contact', path),
    kind,
    radiusM: num(d, 'radius_m', path),
    strutTravelM: num(d, 'strut_travel_m', path),
    steerable: d.steerable === true,
    castering: d.castering === true,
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
            nodes: arr(slats, 'nodes', 'slats.').map((n, i) => {
              if (typeof n !== 'string') {
                fail(`slats.nodes.${i}`, 'is not a string');
              }
              return n;
            }),
          },
        }),
    boundsM: { min: vec(bounds, 'min', 'bounds_m.'), max: vec(bounds, 'max', 'bounds_m.') },
    colliders: { hullToleranceM: num(colliders, 'hull_tolerance_m', 'colliders.') },
  };
}
