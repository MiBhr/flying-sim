// Moves the model's animated nodes from the flight model's outputs (spec §6.10): control
// surfaces, propellers (blades or disc), a jet's fan, nozzle and afterburner flame, and retracting
// gear with its doors and nose-wheel steering. Rotations are set from each node's
// rest pose, captured on first use, so repeated calls never accumulate.

import { type Object3D, Quaternion, Vector3 } from 'three';
import type { FsimPhysics } from '../flight/fsim.js';
import type { FlightOutputs } from '../flight/state.js';
import type { PropDisc } from './prop-disc.js';

/** Without a blur drawing (`PropDisc`), above this the blades are drawn as the disc, rpm. */
export const DISC_RPM = 300;

const X = new Vector3(1, 0, 0);
const Z = new Vector3(0, 0, 1);
const AXES: Readonly<Record<string, Vector3>> = {
  X,
  Y: new Vector3(0, 1, 0),
  Z,
};

/** Share of the gear's travel in which its doors open, before the legs are far out. */
const DOOR_TRAVEL = 0.25;
/** Afterburner below which its flame is not shown. */
const FLAME_MIN = 0.02;

const restPose = new WeakMap<Object3D, Quaternion>();
const restPlace = new WeakMap<Object3D, Vector3>();
const turn = new Quaternion();

function rotate(node: Object3D | undefined, axis: Vector3, angleRad: number): void {
  if (node === undefined) {
    return;
  }
  let rest = restPose.get(node);
  if (rest === undefined) {
    rest = node.quaternion.clone();
    restPose.set(node, rest);
  }
  node.quaternion.copy(rest).multiply(turn.setFromAxisAngle(axis, angleRad));
}

/** Moves `node` by `metres` along one of its own axes from its rest place. */
function slide(node: Object3D | undefined, axis: Vector3, metres: number): void {
  if (node === undefined) {
    return;
  }
  let rest = restPlace.get(node);
  if (rest === undefined) {
    rest = node.position.clone();
    restPlace.set(node, rest);
  }
  node.position.copy(axis).applyQuaternion(node.quaternion).multiplyScalar(metres).add(rest);
}

export function animateAircraft(
  nodes: Readonly<Record<string, Object3D>>,
  outputs: FlightOutputs,
  fsim: FsimPhysics,
  props: readonly (PropDisc | undefined)[] = [],
): void {
  for (const c of fsim.controls) {
    rotate(nodes[c.node], X, outputs.deflectionsRad[c.node] ?? 0);
  }
  fsim.engines.forEach((e, i) => {
    rotate(nodes[e.node], Z, e.spinSign * (outputs.shaftAngleRad[i] ?? 0));
    for (const petal of e.nozzle?.petals ?? []) {
      const { axis, openRad } = e.nozzle ?? { axis: 'X', openRad: 0 };
      rotate(nodes[petal], AXES[axis] ?? X, openRad * (outputs.nozzle[i] ?? 0));
    }
    const flame = e.flame === undefined ? undefined : nodes[`${e.flame}_Mesh`];
    if (flame !== undefined) {
      const burning = outputs.afterburner[i] ?? 0;
      flame.visible = burning > FLAME_MIN;
      // longer with every stage
      flame.scale.z = 0.4 + 0.6 * burning;
    }
    const prop = props[i];
    if (prop !== undefined) {
      prop.update(outputs.rpm[i] ?? 0);
      return;
    }
    if (e.disc === undefined) {
      return;
    }
    const spinning = (outputs.rpm[i] ?? 0) > DISC_RPM;
    const disc = nodes[e.disc];
    const blades = nodes[`${e.node}_Mesh`];
    if (disc !== undefined) {
      disc.visible = spinning;
    }
    if (blades !== undefined) {
      blades.visible = !spinning;
    }
  });
  fsim.gear.legs.forEach((leg, i) => {
    const r = leg.retract;
    if (r !== undefined) {
      rotate(nodes[r.node], AXES[r.axis] ?? X, (1 - outputs.gearExtension) * r.retractedRad);
    }
    for (const door of leg.doors) {
      const shutAgain = door.transit ? (1 - outputs.gearExtension) / DOOR_TRAVEL : 1;
      const open = Math.min(1, outputs.gearExtension / DOOR_TRAVEL, shutAgain);
      rotate(nodes[door.node], AXES[door.axis] ?? X, open * door.maxRad);
    }
    if (leg.steer !== undefined) {
      // the axis points up the leg: positive turns the wheel left
      rotate(nodes[leg.steer.node], AXES[leg.steer.axis] ?? X, -outputs.steerRad);
    }
    if (leg.oleo !== undefined) {
      // the tyre's share of the leg's travel is not drawn
      const compressed = Math.min(leg.strutTravelM, outputs.gearCompressionM[i] ?? 0);
      slide(nodes[leg.oleo.node], AXES[leg.oleo.axis] ?? X, compressed);
    }
  });
}

/** Every node `animateAircraft` moves, looked up by name (missing ones left out). */
export function animatedNodes(
  lookup: (name: string) => Object3D | undefined,
  fsim: FsimPhysics,
): Readonly<Record<string, Object3D>> {
  const names = [
    ...fsim.controls.map((c) => c.node),
    ...fsim.engines.flatMap((e) => [
      e.node,
      `${e.node}_Mesh`,
      ...(e.disc ? [e.disc] : []),
      ...(e.nozzle?.petals ?? []),
      ...(e.flame ? [`${e.flame}_Mesh`] : []),
    ]),
    ...fsim.gear.legs.flatMap((l) => [
      ...(l.retract ? [l.retract.node] : []),
      ...l.doors.map((d) => d.node),
      ...(l.steer ? [l.steer.node] : []),
      ...(l.oleo ? [l.oleo.node] : []),
    ]),
  ];
  const out: Record<string, Object3D> = {};
  for (const n of names) {
    const node = lookup(n);
    if (node !== undefined) {
      out[n] = node;
    }
  }
  return out;
}
