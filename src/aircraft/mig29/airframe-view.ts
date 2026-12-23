// Moving parts only the mig29 has: the intakes, shut on the ground against stones while the
// engines breathe through the louvres on top of the root extensions, and the brake parachute.
// Everything else moves in ../animate.ts. Pure Three.js scene-graph work.

import type { Object3D } from 'three';
import type { AircraftStateData } from '../../flight/state.js';
import type { BrakeChuteState } from '../../flight/subsystems/brake-chute.js';
import type { TurbofanState } from '../../flight/subsystems/turbofan.js';
import type { Fsim, NodeName } from './model.js';

const DEG = Math.PI / 180;
/** Airspeed at which the intakes open and the louvres shut (textbook, p. 15), and the change's
 * width (assumed: the doors take about a second), m/s. */
const OPEN_MS = 200 / 3.6;
const OPEN_WIDTH_MS = 4;
/** Share of the canopy's size at which the parachute leaves its housing. */
const CHUTE_MIN = 0.08;
/** The open canopy's radius and its distance behind the tail on the model, m. */
const CHUTE_RADIUS_M = 2.43;
const CHUTE_LENGTH_M = 13;

/** Share of the intake door's way to shut, [0, 1]: only with the engine running. */
export function intakeShut(running: boolean, airspeedMs: number): number {
  return running ? Math.min(1, Math.max(0, (OPEN_MS - airspeedMs) / OPEN_WIDTH_MS + 0.5)) : 0;
}

export function animateAirframe(
  nodes: Readonly<Record<NodeName, Object3D>>,
  fsim: Fsim,
  state: AircraftStateData,
): void {
  const node = (name: string): Object3D | undefined => nodes[name as NodeName];
  for (const intake of fsim.intakes) {
    const engine = state.subsystems[`engine_${intake.engine}`] as TurbofanState | undefined;
    const shut = intakeShut(engine?.mode === 'running', state.outputs.iasMs);
    const door = node(intake.door.node);
    if (door !== undefined) {
      door.rotation.x = shut * intake.door.closed_deg * DEG;
    }
    for (const name of intake.louvres.nodes) {
      const louvre = node(name);
      if (louvre !== undefined) {
        louvre.rotation.x = shut * intake.louvres.open_deg * DEG;
      }
    }
  }

  const chute = state.subsystems.brake_chute as BrakeChuteState | undefined;
  const open = chute?.mode === 'open';
  const pivot = nodes.Brake_Chute;
  for (const mesh of pivot.children) {
    mesh.visible = open;
  }
  if (open) {
    // it streams along the airflow; the lines come out first, then the canopy fills
    const { alphaRad, betaRad, tasMs, heightAboveGroundM = Infinity } = state.outputs;
    const width = Math.max(CHUTE_MIN, Math.sqrt(chute.fill));
    // the ground holds the canopy's lower edge up
    const low = (width * CHUTE_RADIUS_M + 0.1 - heightAboveGroundM) / CHUTE_LENGTH_M;
    const up = Math.max(tasMs > 5 ? alphaRad : 0, Math.asin(Math.min(1, Math.max(-1, low))));
    pivot.rotation.set(-up, tasMs > 5 ? -betaRad : 0, 0);
    pivot.scale.set(width, width, Math.min(1, 0.4 + chute.fill));
  }
}
