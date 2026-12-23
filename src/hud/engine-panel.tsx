// Engine panel (HUD): the indicated airspeed, the altitude, the gear, the brakes and, per engine, its mode and what
// its kind has (engine-readout.ts); refreshed every frame, re-rendered on change.

import { useFrameCallback, useWorld } from '@usf/ui';
import type { Entity } from '@usf/world';
import { type ReactNode, useState } from 'react';
import type { Airframe } from '../flight/airframe.js';
import { AircraftState } from '../flight/state.js';
import {
  airbrakeReadout,
  altitudeReadout,
  brakesReadout,
  chuteReadout,
  type EngineRow,
  engineReadout,
  gearReadout,
  machReadout,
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
    mach: string | undefined;
    airbrake: string | undefined;
    chute: string | undefined;
    gear: string | undefined;
    brakes: string | undefined;
    rows: EngineRow[];
  } => {
    const state = world.get(craft, AircraftState);
    return state === undefined
      ? {
          speed: '—',
          altitude: '—',
          mach: undefined,
          airbrake: undefined,
          chute: undefined,
          gear: undefined,
          brakes: undefined,
          rows: [],
        }
      : {
          speed: speedReadout(state.outputs),
          gear: gearReadout(airframe, state),
          altitude: altitudeReadout(state.outputs),
          mach: machReadout(airframe, state.outputs),
          airbrake: airbrakeReadout(state.cockpit),
          chute: chuteReadout(state),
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
  const { speed, altitude, mach, airbrake, chute, gear, brakes, rows } = view;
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
          {mach === undefined ? null : (
            <tr>
              <th>Mach · load</th>
              <td>{mach}</td>
            </tr>
          )}
          {gear === undefined ? null : (
            <tr>
              <th>Gear</th>
              <td className={alert(gear)}>{gear}</td>
            </tr>
          )}
          {airbrake === undefined ? null : (
            <tr>
              <th>Airbrakes</th>
              <td>{airbrake}</td>
            </tr>
          )}
          {chute === undefined ? null : (
            <tr>
              <th>Brake chute</th>
              <td>{chute}</td>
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
            {r.rows.map(([label, value]) => (
              <tr key={label}>
                <th>{label}</th>
                <td>{value}</td>
              </tr>
            ))}
            <tr>
              <th>Starter</th>
              <td>{r.starter ? 'ENGAGED' : '—'}</td>
            </tr>
          </tbody>
        </table>
      ))}
    </div>
  );
}
