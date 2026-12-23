// The cockpit's moving parts of the mig29: stick, two throttles, pedals, the undercarriage lever
// and the round-dial instruments. Instrument scales are the model file's (`extras.fsim.cockpit`);
// pure Three.js scene-graph work.

import type { Object3D } from 'three';
import type { CockpitControls } from '../../flight/cockpit.js';
import { interpolate } from '../../flight/elements/compressibility.js';
import type { Fsim, FsimInstrument, NodeName } from './model.js';

const DEG = Math.PI / 180;

const STICK_PITCH_RAD = 13 * DEG;
const STICK_ROLL_RAD = 11 * DEG;
/** Throttle lever about its X: cut off, idle, full dry power, full afterburner. */
const THROTTLE_RAD = { off: 0, idle: -6 * DEG, dry: -34 * DEG, full: -48 * DEG } as const;
const DRY_LEVER = 0.8;
const PEDALS_RAD = 12 * DEG;
const GEAR_LEVER_UP_RAD = -50 * DEG;

/** Throttle lever angle about local X: cut off while the engine's master switch is off. */
export function throttleLeverRad(lever: number, master: boolean): number {
  return master
    ? interpolate(
        [
          [0, THROTTLE_RAD.idle],
          [DRY_LEVER, THROTTLE_RAD.dry],
          [1, THROTTLE_RAD.full],
        ],
        lever,
      )
    : THROTTLE_RAD.off;
}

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

const restY = new WeakMap<Object3D, number>();

/** Sets the cockpit's moving nodes (identity rest poses) from the controls and the readings. */
export function animateCockpit(
  nodes: Readonly<Record<NodeName, Object3D>>,
  fsim: Fsim,
  cockpit: CockpitControls,
  readings: Readonly<Record<string, number>>,
): void {
  nodes.Ctl_Stick.rotation.set(
    cockpit.stick.pitch * STICK_PITCH_RAD,
    0,
    -cockpit.stick.roll * STICK_ROLL_RAD,
  );
  [nodes.Ctl_Throttle_L, nodes.Ctl_Throttle_R].forEach((lever, i) => {
    lever.rotation.x = throttleLeverRad(cockpit.throttle[i] ?? 0, cockpit.magnetos[i] === true);
  });
  nodes.Ctl_Rudder_Pedals.rotation.y = cockpit.pedals * PEDALS_RAD;
  nodes.Ctl_Gear.rotation.x = cockpit.gearLever === 'up' ? GEAR_LEVER_UP_RAD : 0;
  for (const i of fsim.cockpit.instruments) {
    const node = nodes[i.node as NodeName];
    const value = readings[i.quantity];
    if (value === undefined) {
      continue;
    }
    const at = instrumentPosition(i, value);
    if (i.travel) {
      const rest = restY.get(node) ?? node.position.y;
      restY.set(node, rest);
      node.position.y = rest + at;
    } else if (i.axis === 'X') {
      node.rotation.x = at;
    } else {
      node.rotation.z = at;
    }
  }
}
