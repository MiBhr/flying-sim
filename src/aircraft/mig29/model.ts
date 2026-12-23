// Runtime contract of the MiG-29 9-12A "mig29" model (one loader per aircraft).
// Reads what the two shipped .glb files carry: node names and the root's `extras.fsim`.
// No generation and no mesh processing happens here; all numbers come from the file.

import type { ColliderData, ColliderShape } from '@usf/physics';

export const AIRCRAFT_ID = 'mig29';
export const FSIM_DOMAIN = 'aircraft';
export const FSIM_SCHEMA = 1;
export const MODEL_URL = `/models/${AIRCRAFT_ID}/${AIRCRAFT_ID}.glb`;
export const COLLIDERS_URL = `/models/${AIRCRAFT_ID}/${AIRCRAFT_ID}_colliders.glb`;

/** Moving parts: an empty pivot `<Name>` (identity rest pose) with a child `<Name>_Mesh`. */
export const PIVOT_NODES = [
  'LEF_Inner_L',
  'LEF_Inner_R',
  'LEF_Outer_L',
  'LEF_Outer_R',
  'Flap_L',
  'Flap_R',
  'Aileron_L',
  'Aileron_R',
  'Stab_H_L',
  'Stab_H_R',
  'Rudder_L',
  'Rudder_R',
  'Airbrake_Upper',
  'Airbrake_Lower',
  'Fan_1',
  'Fan_2',
  'Afterburner_Flame_L',
  'Afterburner_Flame_R',
  'Nozzle_Petal_L_01',
  'Nozzle_Petal_L_02',
  'Nozzle_Petal_L_03',
  'Nozzle_Petal_L_04',
  'Nozzle_Petal_L_05',
  'Nozzle_Petal_L_06',
  'Nozzle_Petal_L_07',
  'Nozzle_Petal_L_08',
  'Nozzle_Petal_L_09',
  'Nozzle_Petal_L_10',
  'Nozzle_Petal_L_11',
  'Nozzle_Petal_L_12',
  'Nozzle_Petal_L_13',
  'Nozzle_Petal_L_14',
  'Nozzle_Petal_L_15',
  'Nozzle_Petal_L_16',
  'Nozzle_Petal_L_17',
  'Nozzle_Petal_L_18',
  'Nozzle_Petal_R_01',
  'Nozzle_Petal_R_02',
  'Nozzle_Petal_R_03',
  'Nozzle_Petal_R_04',
  'Nozzle_Petal_R_05',
  'Nozzle_Petal_R_06',
  'Nozzle_Petal_R_07',
  'Nozzle_Petal_R_08',
  'Nozzle_Petal_R_09',
  'Nozzle_Petal_R_10',
  'Nozzle_Petal_R_11',
  'Nozzle_Petal_R_12',
  'Nozzle_Petal_R_13',
  'Nozzle_Petal_R_14',
  'Nozzle_Petal_R_15',
  'Nozzle_Petal_R_16',
  'Nozzle_Petal_R_17',
  'Nozzle_Petal_R_18',
  'Intake_Door_L',
  'Intake_Door_R',
  'Louvre_L_1',
  'Louvre_L_2',
  'Louvre_L_3',
  'Louvre_L_4',
  'Louvre_L_5',
  'Louvre_R_1',
  'Louvre_R_2',
  'Louvre_R_3',
  'Louvre_R_4',
  'Louvre_R_5',
  'Canopy',
  'Gear_Main_L',
  'Gear_Main_R',
  'Gear_Nose',
  'Gear_Brace_Nose',
  'Nose_Steer',
  'Wheel_Main_L',
  'Wheel_Main_R',
  'Wheel_Nose',
  'Gear_Door_Main_L',
  'Gear_Door_Main_R',
  'Gear_Door_Wheel_L',
  'Gear_Door_Wheel_R',
  'Gear_Door_Nose_L',
  'Gear_Door_Nose_R',
  'Brake_Chute',
  'Ctl_Stick',
  'Ctl_Throttle_L',
  'Ctl_Throttle_R',
  'Ctl_Rudder_Pedals',
  'Ctl_Gear',
  'Instr_ADI_Drum',
  'Instr_ADI_Symbol',
  'Instr_ASI_Needle',
  'Instr_Alpha_Needle',
  'Instr_Altimeter_Long',
  'Instr_Altimeter_Short',
  'Instr_Clock_Hour',
  'Instr_Clock_Minute',
  'Instr_EGT_1_Needle',
  'Instr_EGT_2_Needle',
  'Instr_Fuel_Pointer',
  'Instr_G_Needle',
  'Instr_HSI_Card',
  'Instr_Mach_Needle',
  'Instr_Radio_Altimeter_Needle',
  'Instr_Tacho_1',
  'Instr_Tacho_2',
  'Instr_VSI_Needle',
] as const;

/** Reference points (empties). */
export const POINT_NODES = [
  'Pt_Eye',
  'Pt_Head_Pivot',
  'Pt_Hand_L',
  'Pt_Hand_R',
  'Pt_Thrust_1',
  'Pt_Thrust_2',
  'Pt_Exhaust_1',
  'Pt_Exhaust_2',
  'Pt_Gun',
  'Pt_AC_Wing',
  'Pt_AC_Stab_H',
  'Pt_AC_Stab_V',
  'Pt_Gear_Contact_Main_L',
  'Pt_Gear_Contact_Main_R',
  'Pt_Gear_Contact_Nose',
  'Pt_Cam_Chase',
  'Pt_Cam_Tail',
  'Pt_Cam_Wing_L',
  'Pt_Cam_Wing_R',
  'Pt_Chute',
  'Pt_Landing_Light',
  'Pt_Pitot',
] as const;

/** The quads the head-up and head-down displays are drawn on (displays.ts). */
export const DISPLAY_NODES = ['Display_HUD', 'Display_HDD'] as const;

/** Groups and other nodes the application addresses by name. */
export const OTHER_NODES = [
  'Aircraft',
  'Exterior',
  'Cockpit',
  'Engine_Bay',
  'Gear_Wells',
  'Cockpit_LOD1',
  ...DISPLAY_NODES,
] as const;

export const REQUIRED_NODES = [...OTHER_NODES, ...PIVOT_NODES, ...POINT_NODES] as const;
export type NodeName = (typeof REQUIRED_NODES)[number];

export interface Xyz {
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

export interface FsimControl {
  readonly node: string;
  readonly kind: 'flaperon' | 'flap' | 'leading_edge_flap' | 'elevator' | 'rudder' | 'airbrake';
  readonly axis: 'X';
  readonly positive: string;
  readonly command_sign: number;
  readonly min_deg: number;
  readonly max_deg: number;
  readonly rest_deg: number;
  readonly hinge_m: readonly [Xyz, Xyz];
  readonly area_m2: number;
  readonly chord_ratio: number;
}

export interface FsimSurface {
  readonly name: string;
  readonly kind: 'wing' | 'stab_h' | 'stab_v';
  readonly area_m2: number;
  readonly span_m: number;
  readonly mac_m: number;
  readonly ac_m: Xyz;
}

/** A pointer, card or drum: how far it turns about `axis` (or, `travel`, moves along it) at a value. */
export interface FsimInstrument {
  readonly node: string;
  readonly quantity: string;
  readonly axis: 'X' | 'Y' | 'Z';
  readonly travel?: boolean;
  readonly wraps: boolean;
  readonly scale: readonly {
    readonly value: number;
    readonly angle_deg?: number;
    readonly offset_m?: number;
  }[];
}

/** The two-position intake of one engine: a door that shuts it and the louvres that feed it then. */
export interface FsimIntake {
  readonly engine: number;
  readonly door: { readonly node: string; readonly closed_deg: number };
  readonly louvres: { readonly nodes: readonly string[]; readonly open_deg: number };
}

/** The parts of `extras.fsim` this loader checks; the rest of the document is passed through. */
export interface Fsim {
  readonly schema: typeof FSIM_SCHEMA;
  readonly domain: typeof FSIM_DOMAIN;
  readonly id: typeof AIRCRAFT_ID;
  readonly name: string;
  readonly frame: {
    readonly forward: '-Z';
    readonly right: '+X';
    readonly up: '+Y';
    readonly units: 'm,kg,deg';
  };
  readonly mass: {
    readonly empty_kg: number;
    readonly reference_kg: number;
    readonly max_takeoff_kg: number;
    readonly cg_m: Xyz;
    readonly inertia_kgm2: Readonly<Record<'Ixx' | 'Iyy' | 'Izz' | 'Ixy' | 'Ixz' | 'Iyz', number>>;
  };
  readonly dimensions: Readonly<
    Record<'length_m' | 'span_m' | 'height_m' | 'wing_area_m2' | 'mac_m' | 'aspect_ratio', number>
  >;
  readonly surfaces: readonly FsimSurface[];
  readonly controls: readonly FsimControl[];
  readonly intakes: readonly FsimIntake[];
  readonly cockpit: { readonly instruments: readonly FsimInstrument[] };
  readonly colliders_file: string;
  readonly colliders_sha256: string;
  readonly [key: string]: unknown;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function requireNumber(owner: Record<string, unknown>, path: string, key: string): void {
  if (typeof owner[key] !== 'number' || !Number.isFinite(owner[key])) {
    throw new Error(`${AIRCRAFT_ID}: fsim.${path}.${key} is missing or not a number`);
  }
}

/**
 * Parses and checks the `extras` of the root node `Aircraft`. Throws an error naming the field
 * when the document is not this aircraft's contract (wrong domain, id or schema included).
 */
export function parseFsim(rootExtras: unknown): Fsim {
  const raw = isRecord(rootExtras) ? rootExtras.fsim : undefined;
  if (typeof raw !== 'string') {
    throw new Error(`${AIRCRAFT_ID}: Aircraft.extras.fsim is missing (expected a JSON string)`);
  }
  let doc: unknown;
  try {
    doc = JSON.parse(raw);
  } catch {
    throw new Error(`${AIRCRAFT_ID}: Aircraft.extras.fsim is not valid JSON`);
  }
  if (!isRecord(doc)) {
    throw new Error(`${AIRCRAFT_ID}: Aircraft.extras.fsim is not an object`);
  }
  if (doc.domain !== FSIM_DOMAIN) {
    throw new Error(
      `${AIRCRAFT_ID}: fsim.domain is ${JSON.stringify(doc.domain)}, this loader reads only "${FSIM_DOMAIN}" models`,
    );
  }
  if (doc.id !== AIRCRAFT_ID) {
    throw new Error(
      `${AIRCRAFT_ID}: fsim.id is ${JSON.stringify(doc.id)}, this loader reads only "${AIRCRAFT_ID}"`,
    );
  }
  if (doc.schema !== FSIM_SCHEMA) {
    throw new Error(
      `${AIRCRAFT_ID}: fsim.schema is ${JSON.stringify(doc.schema)}, this loader reads schema ${FSIM_SCHEMA}`,
    );
  }
  const frame = doc.frame;
  if (
    !isRecord(frame) ||
    frame.units !== 'm,kg,deg' ||
    frame.forward !== '-Z' ||
    frame.right !== '+X' ||
    frame.up !== '+Y'
  ) {
    throw new Error(
      `${AIRCRAFT_ID}: fsim.frame must be forward -Z, right +X, up +Y, units "m,kg,deg"`,
    );
  }
  const mass = doc.mass;
  if (!isRecord(mass)) {
    throw new Error(`${AIRCRAFT_ID}: fsim.mass is missing`);
  }
  for (const key of ['empty_kg', 'reference_kg', 'max_takeoff_kg']) {
    requireNumber(mass, 'mass', key);
  }
  const cg = mass.cg_m;
  if (!isRecord(cg) || cg.x !== 0 || cg.y !== 0 || cg.z !== 0) {
    throw new Error(
      `${AIRCRAFT_ID}: fsim.mass.cg_m must be 0,0,0 (the model origin is the centre of mass)`,
    );
  }
  const inertia = mass.inertia_kgm2;
  if (!isRecord(inertia)) {
    throw new Error(`${AIRCRAFT_ID}: fsim.mass.inertia_kgm2 is missing`);
  }
  for (const key of ['Ixx', 'Iyy', 'Izz', 'Ixy', 'Ixz', 'Iyz']) {
    requireNumber(inertia, 'mass.inertia_kgm2', key);
  }
  const dimensions = doc.dimensions;
  if (!isRecord(dimensions)) {
    throw new Error(`${AIRCRAFT_ID}: fsim.dimensions is missing`);
  }
  for (const key of ['length_m', 'span_m', 'height_m', 'wing_area_m2', 'mac_m', 'aspect_ratio']) {
    requireNumber(dimensions, 'dimensions', key);
  }
  for (const key of ['surfaces', 'controls', 'intakes']) {
    if (!Array.isArray(doc[key])) {
      throw new Error(`${AIRCRAFT_ID}: fsim.${key} is missing`);
    }
  }
  if (!isRecord(doc.cockpit) || !Array.isArray(doc.cockpit.instruments)) {
    throw new Error(`${AIRCRAFT_ID}: fsim.cockpit.instruments is missing`);
  }
  for (const key of ['colliders_file', 'colliders_sha256']) {
    if (typeof doc[key] !== 'string') {
      throw new Error(`${AIRCRAFT_ID}: fsim.${key} is missing`);
    }
  }
  return doc as unknown as Fsim;
}

/**
 * Looks up every node of the contract with `lookup` (for example a USF model handle's `node`).
 * Throws an error naming the first missing node.
 */
export function bindNodes<T>(
  lookup: (name: string) => T | undefined,
): Readonly<Record<NodeName, T>> {
  const out = {} as Record<NodeName, T>;
  for (const name of REQUIRED_NODES) {
    const node = lookup(name);
    if (node === undefined) {
      throw new Error(`${AIRCRAFT_ID}: model node "${name}" is missing`);
    }
    out[name] = node;
  }
  return out;
}

const SHAPES: readonly ColliderShape[] = ['box', 'sphere', 'capsule'];

function xyz(value: unknown, where: string): Xyz {
  if (
    !isRecord(value) ||
    typeof value.x !== 'number' ||
    typeof value.y !== 'number' ||
    typeof value.z !== 'number'
  ) {
    throw new Error(`${AIRCRAFT_ID}: ${where} is missing or not {x, y, z}`);
  }
  return { x: value.x, y: value.y, z: value.z };
}

/**
 * Turns the `extras` of one primitive collision node (`COL_<Part>_<shape>`) of the colliders file
 * into USF `ColliderData`. The orientation in the extras is not part of `ColliderData`.
 */
export function colliderFromExtras(name: string, extras: unknown): ColliderData {
  if (!isRecord(extras)) {
    throw new Error(`${AIRCRAFT_ID}: ${name}.extras is missing`);
  }
  const shape = SHAPES.find((s) => s === extras.shape);
  if (shape === undefined) {
    throw new Error(
      `${AIRCRAFT_ID}: ${name}.extras.shape ${JSON.stringify(extras.shape)} is not box, sphere or capsule`,
    );
  }
  const size = xyz(extras.size, `${name}.extras.size`);
  if (!(size.x > 0 && size.y > 0 && size.z > 0)) {
    throw new Error(`${AIRCRAFT_ID}: ${name}.extras.size must be positive`);
  }
  return { shape, size, offset: xyz(extras.offset, `${name}.extras.offset`) };
}
