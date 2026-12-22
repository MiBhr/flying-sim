// The front and rear cockpit's moving parts of the fa50: side sticks, throttles, pedals, the
// undercarriage levers and the standby instruments' needles. Ranges and axes are the model file's
// (`extras.fsim.cockpit`); pure Three.js scene-graph work.

import type { Object3D } from 'three';
import type { CockpitControls } from '../../flight/cockpit.js';
import type { FlightOutputs } from '../../flight/state.js';
import type { NodeName } from './model.js';

const DEG = Math.PI / 180;
const KNOT_MS = 0.514444;
const FOOT_M = 0.3048;

/** Side stick travel, either way (a force stick: it hardly moves). */
const STICK_RAD = 4 * DEG;
/** Throttle lever: cut-off upright, idle, full afterburner forward. */
const THROTTLE_IDLE_RAD = -8 * DEG;
const THROTTLE_FULL_RAD = -50 * DEG;
const PEDALS_RAD = 12 * DEG;
const GEAR_LEVER_UP_RAD = -50 * DEG;

/** Standby airspeed indicator, kt; altimeter: one turn per 10 000 ft. */
const ASI_FULL_KT = 800;
const ASI_SWEEP_RAD = 330 * DEG;
const ALTIMETER_TURN_FT = 10_000;

/** Needle angle about local Z of the standby airspeed indicator (clockwise is negative). */
export function airspeedNeedleRad(iasMs: number): number {
  const kt = Math.min(ASI_FULL_KT, Math.max(0, iasMs / KNOT_MS));
  return 0 - (kt / ASI_FULL_KT) * ASI_SWEEP_RAD;
}

/** Needle angle about local Z of the standby altimeter. */
export function altimeterNeedleRad(altitudeM: number): number {
  return 0 - ((altitudeM / FOOT_M / ALTIMETER_TURN_FT) % 1) * 2 * Math.PI;
}

/** Throttle lever angle about local X: cut off while the engine's master switch is off. */
export function throttleLeverRad(lever: number, master: boolean): number {
  return master ? THROTTLE_IDLE_RAD + lever * (THROTTLE_FULL_RAD - THROTTLE_IDLE_RAD) : 0;
}

/** Sets the cockpit's moving nodes (identity rest poses) from the controls and the flight. */
export function animateCockpit(
  nodes: Readonly<Record<NodeName, Object3D>>,
  cockpit: CockpitControls,
  outputs: FlightOutputs,
): void {
  const throttle = throttleLeverRad(cockpit.throttle[0] ?? 0, cockpit.magnetos[0] === true);
  const gear = cockpit.gearLever === 'up' ? GEAR_LEVER_UP_RAD : 0;
  const airspeed = airspeedNeedleRad(outputs.iasMs);
  const altitude = altimeterNeedleRad(outputs.altitudeM);
  for (const stick of [nodes.Ctl_Stick, nodes.Ctl_Stick_Rear]) {
    stick.rotation.set(cockpit.stick.pitch * STICK_RAD, 0, -cockpit.stick.roll * STICK_RAD);
  }
  for (const lever of [nodes.Ctl_Throttle, nodes.Ctl_Throttle_Rear]) {
    lever.rotation.x = throttle;
  }
  for (const pedals of [nodes.Ctl_Rudder_Pedals, nodes.Ctl_Rudder_Pedals_Rear]) {
    pedals.rotation.y = cockpit.pedals * PEDALS_RAD;
  }
  for (const lever of [nodes.Ctl_Gear, nodes.Ctl_Gear_Rear]) {
    lever.rotation.x = gear;
  }
  for (const needle of [nodes.Instr_ASI_Front_Needle, nodes.Instr_ASI_Rear_Needle]) {
    needle.rotation.z = airspeed;
  }
  for (const needle of [nodes.Instr_Altimeter_Front_Needle, nodes.Instr_Altimeter_Rear_Needle]) {
    needle.rotation.z = altitude;
  }
}
