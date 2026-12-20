// Moves the model's animated nodes from the flight model's outputs (spec §6.10): control
// surfaces, propellers (blades or disc) and retracting gear. Rotations are set from each node's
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

const restPose = new WeakMap<Object3D, Quaternion>();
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
  for (const leg of fsim.gear.legs) {
    const r = leg.retract;
    if (r !== undefined) {
      rotate(nodes[r.node], AXES[r.axis] ?? X, (1 - outputs.gearExtension) * r.retractedRad);
    }
  }
}

/** Every node `animateAircraft` moves, looked up by name (missing ones left out). */
export function animatedNodes(
  lookup: (name: string) => Object3D | undefined,
  fsim: FsimPhysics,
): Readonly<Record<string, Object3D>> {
  const names = [
    ...fsim.controls.map((c) => c.node),
    ...fsim.engines.flatMap((e) => [e.node, `${e.node}_Mesh`, ...(e.disc ? [e.disc] : [])]),
    ...fsim.gear.legs.flatMap((l) => (l.retract ? [l.retract.node] : [])),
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
