// The f35's moving cockpit parts: side stick, throttle, pedals and the undercarriage lever.
// Ranges and axes are the model file's (`extras.fsim.cockpit`); pure Three.js scene-graph work.

import type { Object3D } from 'three';
import type { CockpitControls } from '../../flight/cockpit.js';
import type { NodeName } from './model.js';

const DEG = Math.PI / 180;
/** Side stick travel, either way (a force stick: it hardly moves). */
const STICK_RAD = 4 * DEG;
/** Throttle lever: cut-off upright, idle, full afterburner forward. */
const THROTTLE_IDLE_RAD = -8 * DEG;
const THROTTLE_FULL_RAD = -40 * DEG;
const PEDALS_RAD = 12 * DEG;
const GEAR_LEVER_UP_RAD = -50 * DEG;

/** Throttle lever angle about local X: cut off while the engine's master switch is off. */
export function throttleLeverRad(lever: number, master: boolean): number {
  return master ? THROTTLE_IDLE_RAD + lever * (THROTTLE_FULL_RAD - THROTTLE_IDLE_RAD) : 0;
}

/** Sets the cockpit's moving nodes (identity rest poses) from the controls. */
export function animateCockpit(
  nodes: Readonly<Record<NodeName, Object3D>>,
  cockpit: CockpitControls,
): void {
  nodes.Ctl_Stick.rotation.set(cockpit.stick.pitch * STICK_RAD, 0, -cockpit.stick.roll * STICK_RAD);
  nodes.Ctl_Throttle.rotation.x = throttleLeverRad(
    cockpit.throttle[0] ?? 0,
    cockpit.magnetos[0] === true,
  );
  nodes.Ctl_Rudder_Pedals.rotation.y = cockpit.pedals * PEDALS_RAD;
  nodes.Ctl_Gear.rotation.x = cockpit.gearLever === 'up' ? GEAR_LEVER_UP_RAD : 0;
}
