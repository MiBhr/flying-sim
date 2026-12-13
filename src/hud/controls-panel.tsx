// Controls indicator (HUD): the stick seen from above (forward up), the pedals, the throttles and
// the trim, drawn as positions within their travel; refreshed every frame, re-rendered on change.

import { useFrameCallback, useWorld } from '@usf/ui';
import type { Entity } from '@usf/world';
import { type ReactNode, useState } from 'react';
import type { Airframe } from '../flight/airframe.js';
import { AircraftState } from '../flight/state.js';
import { type ControlsView, controlsView } from './controls-view.js';

const BOX = 104;
const HALF = BOX / 2;
const BAR = 10;
const GAP = 8;

function hasTrim(airframe: Airframe): boolean {
  return airframe.controls.some((c) => c.kind === 'trim_tab');
}

/** A vertical bar filled from the bottom (`from0`) or from its middle. */
function VerticalBar({
  x,
  value,
  fromMiddle,
  label,
}: {
  readonly x: number;
  readonly value: number;
  readonly fromMiddle: boolean;
  readonly label: string;
}): ReactNode {
  const top = fromMiddle ? HALF - Math.max(0, value) * HALF : BOX - value * BOX;
  const height = fromMiddle ? Math.abs(value) * HALF : value * BOX;
  return (
    <g>
      <rect x={x} y={0} width={BAR} height={BOX} className="controls-track" />
      <rect x={x} y={top} width={BAR} height={height} className="controls-fill" />
      {fromMiddle ? (
        <line x1={x} x2={x + BAR} y1={HALF} y2={HALF} className="controls-axis" />
      ) : null}
      <text x={x + BAR / 2} y={BOX + 12} className="controls-label">
        {label}
      </text>
    </g>
  );
}

export function ControlsPanel({
  airframe,
  craft,
}: {
  readonly airframe: Airframe;
  readonly craft: Entity;
}): ReactNode {
  const world = useWorld();
  const trimmable = hasTrim(airframe);
  const read = (): ControlsView | undefined => {
    const state = world.get(craft, AircraftState);
    return state === undefined ? undefined : controlsView(state.cockpit, trimmable);
  };
  const [view, setView] = useState(read);
  useFrameCallback(() => {
    const next = read();
    if (JSON.stringify(next) !== JSON.stringify(view)) {
      setView(next);
    }
  });
  if (view === undefined) {
    return null;
  }
  const at = (p: { x: number; y: number }) => ({ cx: HALF + p.x * HALF, cy: HALF - p.y * HALF });
  const bars = [
    ...view.throttle.map((t, i) => ({
      value: t,
      fromMiddle: false,
      label: view.throttle.length > 1 ? `T${i + 1}` : 'Thr',
    })),
    ...(view.trim === undefined ? [] : [{ value: view.trim, fromMiddle: true, label: 'Trim' }]),
  ];
  const width = BOX + bars.length * (BAR + GAP) + GAP;
  const height = BOX + GAP + BAR + 16;
  const pedalY = BOX + GAP;
  const pedalW = Math.abs(view.pedals) * HALF;
  return (
    <div className="controls-panel">
      <div className="controls-title">Controls</div>
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} role="img">
        <title>Stick, pedals and throttle positions</title>
        {/* stick seen from above: forward up, right to the right */}
        <rect x={0} y={0} width={BOX} height={BOX} className="controls-track" />
        <line x1={HALF} x2={HALF} y1={0} y2={BOX} className="controls-axis" />
        <line x1={0} x2={BOX} y1={HALF} y2={HALF} className="controls-axis" />
        <text x={HALF} y={10} className="controls-label">
          fwd
        </text>
        {view.held === undefined ? null : (
          <circle {...at(view.held)} r={6} className="controls-held" />
        )}
        <circle {...at(view.stick)} r={5} className="controls-stick" />
        {bars.map((b, i) => (
          <VerticalBar
            key={b.label}
            x={BOX + GAP + i * (BAR + GAP)}
            value={b.value}
            fromMiddle={b.fromMiddle}
            label={b.label}
          />
        ))}
        {/* pedals: filled from the middle towards the pedal pushed forward */}
        <rect x={0} y={pedalY} width={BOX} height={BAR} className="controls-track" />
        <rect
          x={view.pedals < 0 ? HALF - pedalW : HALF}
          y={pedalY}
          width={pedalW}
          height={BAR}
          className="controls-fill"
        />
        <line x1={HALF} x2={HALF} y1={pedalY} y2={pedalY + BAR} className="controls-axis" />
        <text x={HALF} y={pedalY + BAR + 12} className="controls-label">
          pedals
        </text>
      </svg>
      <div className="controls-text">{view.stickText}</div>
    </div>
  );
}
