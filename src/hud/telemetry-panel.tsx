// Telemetry panel (HUD): every force and moment on the aircraft by source (src/hud/telemetry.ts),
// refreshed 10 times a second so the numbers can be read; collapsible by its title.

import type { Vec3 } from '@usf/core';
import { RigidBody } from '@usf/physics';
import { useFrameCallback, useWorld } from '@usf/ui';
import { type Entity, LocalTransform } from '@usf/world';
import { type ReactNode, useRef, useState } from 'react';
import { AircraftState } from '../flight/state.js';
import { type TelemetryRow, telemetryRows } from './telemetry.js';

const REFRESH_MS = 100;
const NUMBER = new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 });
const COLUMNS = ['forward', 'right', 'up', 'roll', 'pitch', 'yaw'] as const;

function format(v: number): string {
  const n = Math.round(v);
  return NUMBER.format(n === 0 ? 0 : n);
}

export function TelemetryPanel({
  craft,
  gravity,
}: {
  readonly craft: Entity;
  /** m/s², the physics system's gravity. */
  readonly gravity: Vec3;
}): ReactNode {
  const world = useWorld();
  const read = (): TelemetryRow[] => {
    const state = world.get(craft, AircraftState);
    const body = world.get(craft, RigidBody);
    const t = world.get(craft, LocalTransform);
    if (state === undefined || body === undefined || t === undefined) {
      return [];
    }
    const weightN = (body.mass ?? 0) * Math.hypot(gravity.x, gravity.y, gravity.z);
    return telemetryRows(state.outputs.loads, weightN, t.rotation);
  };
  const [rows, setRows] = useState(read);
  const last = useRef(0);
  useFrameCallback(() => {
    const now = performance.now();
    if (now - last.current >= REFRESH_MS) {
      last.current = now;
      setRows(read());
    }
  });
  return (
    <details className="telemetry-panel" open>
      <summary>Telemetry</summary>
      <table>
        <thead>
          <tr>
            <th rowSpan={2}>Source</th>
            <th colSpan={3}>Force, N</th>
            <th colSpan={3}>Moment, N·m</th>
          </tr>
          <tr>
            <th>fwd</th>
            <th>right</th>
            <th>up</th>
            <th>roll R</th>
            <th>pitch up</th>
            <th>yaw R</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.label} className={r.label === 'Total' ? 'telemetry-total' : undefined}>
              <th>{r.label}</th>
              {COLUMNS.map((c) => (
                <td key={c}>{format(r[c])}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </details>
  );
}
