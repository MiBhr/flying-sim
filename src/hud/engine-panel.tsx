// Engine panel (HUD): the indicated airspeed, the altitude, the gear, the brakes and, per engine, mode, rpm, throttle, magnetos, starter, thrust and, on
// constant-speed propellers, the blade pitch; refreshed every frame, re-rendered on change.

import { useFrameCallback, useWorld } from '@usf/ui';
import type { Entity } from '@usf/world';
import { type ReactNode, useState } from 'react';
import type { Airframe } from '../flight/airframe.js';
import { AircraftState } from '../flight/state.js';
import {
  altitudeReadout,
  brakesReadout,
  type EngineRow,
  engineReadout,
  gearReadout,
  speedReadout,
} from './engine-readout.js';

export function EnginePanel({
  airframe,
  craft,
}: {
  readonly airframe: Airframe;
  readonly craft: Entity;
}): ReactNode {
  const world = useWorld();
  const read = (): {
    speed: string;
    altitude: string;
    gear: string | undefined;
    brakes: string | undefined;
    rows: EngineRow[];
  } => {
    const state = world.get(craft, AircraftState);
    return state === undefined
      ? { speed: '—', altitude: '—', gear: undefined, brakes: undefined, rows: [] }
      : {
          speed: speedReadout(state.outputs),
          gear: gearReadout(airframe, state),
          altitude: altitudeReadout(state.outputs),
          brakes: brakesReadout(airframe, state.cockpit),
          rows: engineReadout(airframe, state),
        };
  };
  const [view, setView] = useState(read);
  useFrameCallback(() => {
    const next = read();
    if (JSON.stringify(next) !== JSON.stringify(view)) {
      setView(next);
    }
  });
  const { speed, altitude, gear, brakes, rows } = view;
  const alert = (text: string) => (text.includes('press') ? 'hud-alert' : undefined);
  return (
    <div className="engine-panel">
      <table>
        <caption>Flight</caption>
        <tbody>
          <tr>
            <th>Speed (IAS)</th>
            <td>{speed}</td>
          </tr>
          <tr>
            <th>Altitude</th>
            <td>{altitude}</td>
          </tr>
          {gear === undefined ? null : (
            <tr>
              <th>Gear</th>
              <td className={alert(gear)}>{gear}</td>
            </tr>
          )}
          {brakes === undefined ? null : (
            <tr>
              <th>Brakes</th>
              <td className={alert(brakes)}>{brakes}</td>
            </tr>
          )}
        </tbody>
      </table>
      {rows.map((r) => (
        <table key={r.label}>
          <caption>
            {r.label}{' '}
            <span className={`engine-mode engine-mode-${r.mode.toLowerCase()}`}>{r.mode}</span>
          </caption>
          <tbody>
            <tr>
              <th>RPM</th>
              <td>{r.rpm}</td>
            </tr>
            <tr>
              <th>Throttle</th>
              <td>{r.throttle}</td>
            </tr>
            <tr>
              <th>Magnetos</th>
              <td>{r.magnetos}</td>
            </tr>
            <tr>
              <th>Starter</th>
              <td>{r.starter ? 'ENGAGED' : '—'}</td>
            </tr>
            <tr>
              <th>Thrust</th>
              <td>{r.thrust}</td>
            </tr>
            {r.propPitch === undefined ? null : (
              <tr>
                <th>Prop pitch</th>
                <td>{r.propPitch}</td>
              </tr>
            )}
          </tbody>
        </table>
      ))}
    </div>
  );
}
