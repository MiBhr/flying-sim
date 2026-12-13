// Controls indicators (HUD), one card each: the stick seen from above (forward up), the throttles,
// the pedals and, where fitted, the trim, drawn as positions within their travel; refreshed every
// frame, re-rendered on change.

import { useFrameCallback, useWorld } from '@usf/ui';
import type { Entity } from '@usf/world';
import { type ReactNode, useState } from 'react';
import type { Airframe } from '../flight/airframe.js';
import { AircraftState } from '../flight/state.js';
import { type ControlsView, controlsView } from './controls-view.js';

const BOX = 96;
const HALF = BOX / 2;
const BAR = 12;
const GAP = 8;
const LABEL = 14;

function hasTrim(airframe: Airframe): boolean {
  return airframe.controls.some((c) => c.kind === 'trim_tab');
}

function Card({
  title,
  text,
  children,
}: {
  readonly title: string;
  readonly text: string;
  readonly children: ReactNode;
}): ReactNode {
  return (
    <div className="controls-card">
      <div className="controls-title">{title}</div>
      {children}
      <div className="controls-text">{text}</div>
    </div>
  );
}

/** A vertical bar filled from the bottom, or from its middle for a value in [−1, 1]. */
function VerticalBar({
  x,
  value,
  fromMiddle,
  label,
}: {
  readonly x: number;
  readonly value: number;
  readonly fromMiddle: boolean;
  readonly label: string | undefined;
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
      {label === undefined ? null : (
        <text x={x + BAR / 2} y={BOX + 12} className="controls-label">
          {label}
        </text>
      )}
    </g>
  );
}

function Stick({ view }: { readonly view: ControlsView }): ReactNode {
  const at = (p: { x: number; y: number }) => ({ cx: HALF + p.x * HALF, cy: HALF - p.y * HALF });
  return (
    <Card title="Stick" text={view.stickText}>
      <svg width={BOX} height={BOX} viewBox={`0 0 ${BOX} ${BOX}`} role="img">
        <title>Stick seen from above: forward up, right to the right</title>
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
      </svg>
    </Card>
  );
}

function Throttle({ view }: { readonly view: ControlsView }): ReactNode {
  const n = view.throttle.length;
  const labelled = n > 1;
  const width = n * BAR + (n - 1) * GAP;
  const height = BOX + (labelled ? LABEL : 0);
  return (
    <Card title="Throttle" text={view.throttleText}>
      <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} role="img">
        <title>Throttle lever per engine</title>
        {view.throttle.map((t, i) => (
          <VerticalBar
            // biome-ignore lint/suspicious/noArrayIndexKey: one bar per engine, in engine order
            key={i}
            x={i * (BAR + GAP)}
            value={t}
            fromMiddle={false}
            label={labelled ? `${i + 1}` : undefined}
          />
        ))}
      </svg>
    </Card>
  );
}

function Pedals({ view }: { readonly view: ControlsView }): ReactNode {
  const w = Math.abs(view.pedals) * HALF;
  return (
    <Card title="Pedals" text={view.pedalsText}>
      <svg width={BOX} height={BAR} viewBox={`0 0 ${BOX} ${BAR}`} role="img">
        <title>Pedals: filled towards the pedal pushed forward</title>
        <rect x={0} y={0} width={BOX} height={BAR} className="controls-track" />
        <rect
          x={view.pedals < 0 ? HALF - w : HALF}
          y={0}
          width={w}
          height={BAR}
          className="controls-fill"
        />
        <line x1={HALF} x2={HALF} y1={0} y2={BAR} className="controls-axis" />
      </svg>
    </Card>
  );
}

function Trim({ value, text }: { readonly value: number; readonly text: string }): ReactNode {
  return (
    <Card title="Trim" text={text}>
      <svg width={BAR} height={BOX} viewBox={`0 0 ${BAR} ${BOX}`} role="img">
        <title>Trim: up is nose up</title>
        <VerticalBar x={0} value={value} fromMiddle={true} label={undefined} />
      </svg>
    </Card>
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
  return (
    <div className="controls-panel">
      <Stick view={view} />
      <Throttle view={view} />
      <Pedals view={view} />
      {view.trim === undefined || view.trimText === undefined ? null : (
        <Trim value={view.trim} text={view.trimText} />
      )}
    </div>
  );
}
