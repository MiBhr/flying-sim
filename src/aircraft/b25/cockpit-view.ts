// The moving parts of the b25's flight deck: both control columns and pedals, the pedestal's
// levers and trim wheels, switches, gear lamps and the instruments. Instrument scales are the
// model file's (`extras.fsim.cockpit`); pure Three.js scene-graph work.

import { type Mesh, MeshStandardMaterial, type Object3D } from 'three';
import { interpolate } from '../../flight/elements/compressibility.js';
import type { AircraftStateData } from '../../flight/state.js';
import { FLIGHT_DATA } from './flight.js';
import { blowerGear } from './flight-view.js';
import type { Fsim, FsimInstrument, NodeName } from './model.js';

const DEG = Math.PI / 180;

// ranges of the controls, as in the model file's `extras.control`
const COLUMN_RAD = 13 * DEG;
const WHEEL_RAD = 90 * DEG;
const PEDALS_RAD = 15 * DEG;
const THROTTLE_CLOSED_RAD = -48 * DEG;
const PROP_LOW_RAD = -45 * DEG;
const MIXTURE_CUT_OFF_RAD = -45 * DEG;
const BLOWER_HIGH_RAD = 35 * DEG;
const GEAR_UP_RAD = 45 * DEG;
const ELEVATOR_WHEEL_RAD = 720 * DEG;
const TRIM_KNOB_RAD = 360 * DEG;
const SWITCH_ON_RAD = 48 * DEG;
const PARKING_BRAKE_M = 0.04;
const FEATHER_BUTTON_M = -0.008;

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

/** Sets the flight deck's moving nodes (identity rest poses) from the state and the readings. */
export function animateCockpit(
  nodes: Nodes,
  fsim: Fsim,
  state: AircraftStateData,
  readings: Readonly<Record<string, number>>,
): void {
  const { cockpit, outputs } = state;
  for (const [column, wheel, pedals] of [
    ['Ctl_Yoke', 'Ctl_Yoke_Wheel', 'Ctl_Rudder_Pedals'],
    ['Ctl_Yoke_Copilot', 'Ctl_Yoke_Wheel_Copilot', 'Ctl_Rudder_Pedals_Copilot'],
  ] as const) {
    nodes[column].rotation.x = cockpit.stick.pitch * COLUMN_RAD;
    nodes[wheel].rotation.y = -cockpit.stick.roll * WHEEL_RAD;
    nodes[pedals].rotation.y = cockpit.pedals * PEDALS_RAD;
  }
  const high = blowerGear(outputs.altitudeM) > 0;
  for (const i of [0, 1] as const) {
    const n = (i + 1) as 1 | 2;
    const on = cockpit.magnetos[i] === true;
    nodes[`Ctl_Throttle_${n}`].rotation.x = (1 - (cockpit.throttle[i] ?? 0)) * THROTTLE_CLOSED_RAD;
    nodes[`Ctl_Prop_${n}`].rotation.x = (1 - (cockpit.rpmLever[i] ?? 1)) * PROP_LOW_RAD;
    nodes[`Ctl_Mixture_${n}`].rotation.x = on ? 0 : MIXTURE_CUT_OFF_RAD;
    nodes[`Ctl_Supercharger_${n}`].rotation.x = high ? BLOWER_HIGH_RAD : 0;
    nodes[`Sw_Ignition_${n}`].rotation.x = on ? SWITCH_ON_RAD : 0;
    nodes[`Sw_Starter_${n}`].rotation.x = cockpit.starter[i] === true ? SWITCH_ON_RAD : 0;
    const button = nodes[`Ctl_Feather_${n}`];
    button.position.z = restOf(button).z + (cockpit.feathered?.[i] === true ? FEATHER_BUTTON_M : 0);
  }
  nodes.Ctl_Flaps.rotation.x = (FLIGHT_DATA.flaps?.notchesDeg[cockpit.flapNotch] ?? 0) * DEG;
  nodes.Ctl_Gear.rotation.x = cockpit.gearLever === 'up' ? GEAR_UP_RAD : 0;
  nodes.Ctl_Trim_Elevator.rotation.x = -cockpit.trim * ELEVATOR_WHEEL_RAD;
  nodes.Ctl_Trim_Aileron.rotation.x = -(cockpit.trimRoll ?? 0) * TRIM_KNOB_RAD;
  nodes.Ctl_Trim_Rudder.rotation.x = -(cockpit.trimYaw ?? 0) * TRIM_KNOB_RAD;
  const brake = nodes.Ctl_Parking_Brake;
  brake.position.z = restOf(brake).z + (cockpit.parkingBrake ? PARKING_BRAKE_M : 0);
  for (const lamp of ['Lamp_Gear_L', 'Lamp_Gear_N', 'Lamp_Gear_R'] as const) {
    setLamp(nodes[lamp], outputs.gearExtension >= 1);
  }
  for (const i of fsim.cockpit.instruments) {
    const node = nodes[i.node as NodeName];
    const value = readings[i.quantity];
    if (node === undefined || value === undefined) {
      continue;
    }
    const at = instrumentPosition(i, value);
    if (i.travel) {
      node.position.y = restOf(node).y + at;
    } else {
      node.rotation.z = at;
    }
  }
}
