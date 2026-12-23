// The parts of the pzl_los that move besides its control surfaces, propellers and gear: the
// pilot's levers, switches, lamps and instruments, the commander's coupled throttles, the
// automatic slats and the automatic elevator tab. Instrument scales are the model file's
// (`extras.fsim.cockpit`); pure Three.js scene-graph work.

import { type Mesh, MeshStandardMaterial, type Object3D } from 'three';
import { interpolate } from '../../flight/elements/compressibility.js';
import type { AircraftStateData } from '../../flight/state.js';
import { FLIGHT_DATA } from './flight.js';
import type { Fsim, FsimInstrument, NodeName } from './model.js';

const DEG = Math.PI / 180;

// ranges of the controls, as in the model file's `extras.control`
const COLUMN_RAD = 14 * DEG;
const WHEEL_RAD = 80 * DEG;
const PEDALS_RAD = 15 * DEG;
/** The throttles of this aircraft open aft. */
const THROTTLE_OPEN_RAD = 44 * DEG;
const PROP_COARSE_RAD = 34 * DEG;
const MIXTURE_CUT_OFF_RAD = 40 * DEG;
const GEAR_UP_RAD = 40 * DEG;
const FLAPS_FULL_RAD = 48 * DEG;
const ELEVATOR_WHEEL_RAD = 720 * DEG;
const RUDDER_KNOB_RAD = 360 * DEG;
const SWITCH_ON_RAD = 48 * DEG;
const PARKING_BRAKE_M = 0.04;
/** Way of a slat out of the wing's nose, along its own axis, m. */
const SLAT_TRAVEL_M = 0.085;
/** Automatic tab: turned against the elevator by this share of its angle (assumed). */
const BALANCE_TAB_SHARE = -0.5;
/** Below this airspeed the slats stay shut: there is no air to draw them out, m/s. */
const SLATS_MIN_MS = 10;

const SLATS = ['Slat_Inner_L', 'Slat_Inner_R', 'Slat_Outer_L', 'Slat_Outer_R'] as const;

type Nodes = Readonly<Record<NodeName, Object3D>>;

/** Where an instrument's moving part stands at `value`: rad, or m for one that slides. */
export function instrumentPosition(i: FsimInstrument, value: number): number {
  const first = i.scale[0]?.value ?? 0;
  const last = i.scale[i.scale.length - 1]?.value ?? 0;
  const span = last - first;
  const v = i.wraps && span > 0 ? first + ((((value - first) % span) + span) % span) : value;
  const at = interpolate(
    i.scale.map((p) => [p.value, (i.travel ? p.offset_m : p.angle_deg) ?? 0] as const),
    v,
  );
  return i.travel ? at : at * DEG;
}

/** How far the slats are out, 0 to 1: the air draws them open with the angle of attack. */
export function slatOpening(alphaRad: number, airspeedMs: number): number {
  const [from, to] = FLIGHT_DATA.slats?.openAlphaDeg ?? [90, 91];
  return airspeedMs < SLATS_MIN_MS
    ? 0
    : Math.min(1, Math.max(0, (alphaRad / DEG - from) / (to - from)));
}

const rest = new WeakMap<Object3D, { readonly y: number; readonly z: number }>();

function restOf(node: Object3D): { readonly y: number; readonly z: number } {
  let r = rest.get(node);
  if (r === undefined) {
    r = { y: node.position.y, z: node.position.z };
    rest.set(node, r);
  }
  return r;
}

const lampMaterials = new WeakMap<
  Object3D,
  { dark: MeshStandardMaterial; lit: MeshStandardMaterial }
>();

/** Shows a lamp lit or dark; its material is the model's, copied once for this lamp. */
function setLamp(node: Object3D, on: boolean): void {
  const mesh = node as Mesh;
  let m = lampMaterials.get(node);
  if (m === undefined) {
    if (!(mesh.material instanceof MeshStandardMaterial)) {
      return;
    }
    const dark = mesh.material.clone();
    dark.color.multiplyScalar(0.25);
    const lit = mesh.material.clone();
    lit.emissive.copy(lit.color);
    lit.emissiveIntensity = 2;
    m = { dark, lit };
    lampMaterials.set(node, m);
  }
  mesh.material = on ? m.lit : m.dark;
}

/** Sets the moving nodes (identity rest poses) from the state and the readings. */
export function animateCockpit(
  nodes: Nodes,
  fsim: Fsim,
  state: AircraftStateData,
  readings: Readonly<Record<string, number>>,
): void {
  const { cockpit, outputs } = state;
  nodes.Ctl_Yoke.rotation.x = cockpit.stick.pitch * COLUMN_RAD;
  nodes.Ctl_Yoke_Wheel.rotation.y = -cockpit.stick.roll * WHEEL_RAD;
  nodes.Ctl_Rudder_Pedals.rotation.y = cockpit.pedals * PEDALS_RAD;
  for (const i of [0, 1] as const) {
    const n = (i + 1) as 1 | 2;
    const on = cockpit.magnetos[i] === true;
    const throttle = (cockpit.throttle[i] ?? 0) * THROTTLE_OPEN_RAD;
    nodes[`Ctl_Throttle_${n}`].rotation.x = throttle;
    // the commander's pair in the nose is coupled to the pilot's
    nodes[`Ctl_Throttle_Nose_${n}`].rotation.x = throttle;
    nodes[`Ctl_Prop_${n}`].rotation.x = (1 - (cockpit.rpmLever[i] ?? 1)) * PROP_COARSE_RAD;
    nodes[`Ctl_Mixture_${n}`].rotation.x = on ? 0 : MIXTURE_CUT_OFF_RAD;
    nodes[`Sw_Ignition_${n}`].rotation.x = on ? SWITCH_ON_RAD : 0;
    nodes[`Sw_Starter_${n}`].rotation.x = cockpit.starter[i] === true ? SWITCH_ON_RAD : 0;
  }
  const notches = FLIGHT_DATA.flaps?.notchesDeg ?? [0];
  const fullFlap = notches[notches.length - 1] ?? 1;
  nodes.Ctl_Flaps.rotation.x = ((notches[cockpit.flapNotch] ?? 0) / fullFlap) * FLAPS_FULL_RAD;
  nodes.Ctl_Gear.rotation.x = cockpit.gearLever === 'up' ? GEAR_UP_RAD : 0;
  nodes.Ctl_Trim_Elevator.rotation.x = -cockpit.trim * ELEVATOR_WHEEL_RAD;
  nodes.Ctl_Trim_Rudder.rotation.x = -(cockpit.trimYaw ?? 0) * RUDDER_KNOB_RAD;
  const brake = nodes.Ctl_Parking_Brake;
  brake.position.z = restOf(brake).z + (cockpit.parkingBrake ? PARKING_BRAKE_M : 0);
  setLamp(nodes.Lamp_Gear_L, outputs.gearExtension >= 1);
  setLamp(nodes.Lamp_Gear_R, outputs.gearExtension >= 1);
  setLamp(nodes.Lamp_Bomb_Doors, false);

  const out = slatOpening(outputs.alphaRad, outputs.tasMs);
  for (const name of SLATS) {
    // the slat's own Z axis points aft and up along its tracks
    nodes[name].position.z = restOf(nodes[name]).z - out * SLAT_TRAVEL_M;
  }
  nodes.Tab_Elevator_R.rotation.x = (outputs.deflectionsRad.Elevator_R ?? 0) * BALANCE_TAB_SHARE;

  for (const i of fsim.cockpit.instruments) {
    const node = nodes[i.node as NodeName];
    const value = readings[i.quantity];
    if (node === undefined || value === undefined) {
      continue;
    }
    const at = instrumentPosition(i, value);
    if (i.travel) {
      node.position.y = restOf(node).y + at;
    } else if (i.axis === 'Y') {
      node.rotation.y = at;
    } else {
      node.rotation.z = at;
    }
  }
}
