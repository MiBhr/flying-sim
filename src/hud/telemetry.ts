// Telemetry (HUD): the loads on the aircraft by source, in pilot axes. Forces in N: forward,
// right, up. Moments about the centre of mass in N·m: roll (right wing down), pitch (nose up),
// yaw (nose right), each positive. Weight is added here (the physics system applies gravity,
// the flight model does not), and the total is the sum of all rows above it.

import type { Quat, Vec3 } from '@usf/core';
import { worldToBody } from '../flight/math.js';
import type { LoadSource } from '../flight/state.js';
import { loadLabel, loadRank } from './load-style.js';

export interface TelemetryRow {
  readonly label: string;
  readonly forward: number;
  readonly right: number;
  readonly up: number;
  readonly roll: number;
  readonly pitch: number;
  readonly yaw: number;
}

function row(label: string, f: Vec3, t: Vec3): TelemetryRow {
  // body axes: x right, y up, z aft; nose-left yaw and right-wing-up roll are positive about +y, +z
  // (+ 0 turns a negated zero into 0)
  return {
    label,
    forward: -f.z + 0,
    right: f.x,
    up: f.y,
    roll: -t.z + 0,
    pitch: t.x,
    yaw: -t.y + 0,
  };
}

export function telemetryRows(
  loads: readonly LoadSource[],
  weightN: number,
  rotation: Quat,
): TelemetryRow[] {
  const sources = [...loads].sort((a, b) => loadRank(a.id) - loadRank(b.id));
  const weight = worldToBody(rotation, { x: 0, y: -weightN, z: 0 });
  const zero = { x: 0, y: 0, z: 0 };
  const rows = [
    ...sources.map((s) => row(loadLabel(s.id), s.forceBodyN, s.torqueBodyNm)),
    row('Weight', weight, zero),
  ];
  const total = rows.reduce(
    (a, r) => ({
      forward: a.forward + r.forward,
      right: a.right + r.right,
      up: a.up + r.up,
      roll: a.roll + r.roll,
      pitch: a.pitch + r.pitch,
      yaw: a.yaw + r.yaw,
    }),
    { forward: 0, right: 0, up: 0, roll: 0, pitch: 0, yaw: 0 },
  );
  return [...rows, { label: 'Total', ...total }];
}
