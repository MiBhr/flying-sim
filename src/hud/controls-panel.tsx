// Controls indicators (HUD): three dials of one size, drawn like the aircraft's own cockpit
// instruments: the stick seen from above (forward up, with the trim on its rim where fitted), the
// pedals as a swinging needle and the throttles as needles on a rev-counter sweep, one per engine.
// Refreshed every frame, re-rendered on change.

import { useFrameCallback, useWorld } from '@usf/ui';
import type { Entity } from '@usf/world';
import { type ReactNode, useState } from 'react';
import { isTurbofan } from '../flight/aircraft-data.js';
import type { Airframe } from '../flight/airframe.js';
import { AircraftState } from '../flight/state.js';
import { type ControlsView, controlsView } from './controls-view.js';
import {
  PEDAL_SWEEP_DEG,
  pedalNeedleDeg,
  polar,
  THROTTLE_SWEEP_DEG,
  TRIM_SWEEP_DEG,
  throttleNeedleDeg,
  ticks,
  trimMarkerDeg,
} from './gauge.js';

/** The dial's drawing box, px. */
const DIAL = 120;
const C = DIAL / 2;
/** Radius of the bezel, the face and the travel (the stick's full deflection, the needles). */
const BEZEL_R = 57;
const FACE_R = 53;
const TRAVEL_R = 42;

function hasTrim(airframe: Airframe): boolean {
  return airframe.controls.some((c) => c.kind === 'trim_tab');
}

function Tile({
  title,
  lines,
  label,
  children,
}: {
  readonly title: string;
  readonly lines: readonly string[];
  readonly label: string;
  readonly children: ReactNode;
}): ReactNode {
  return (
    <div className="gauge-tile">
      <div className="gauge-title">{title}</div>
      <svg width={DIAL} height={DIAL} viewBox={`0 0 ${DIAL} ${DIAL}`} role="img">
        <title>{label}</title>
        <circle cx={C} cy={C} r={BEZEL_R} className="gauge-bezel" />
        <circle cx={C} cy={C} r={FACE_R} className="gauge-face" />
        {children}
      </svg>
      <div className="gauge-readout">
        {lines.map((l) => (
          <div key={l}>{l}</div>
        ))}
      </div>
    </div>
  );
}

/** Tick marks along the rim, from `inner` to the face's edge. */
function Ticks({
  angles,
  inner,
  major,
}: {
  readonly angles: readonly number[];
  readonly inner: number;
  readonly major: boolean;
}): ReactNode {
  return (
    <g className={major ? 'gauge-tick gauge-tick-major' : 'gauge-tick'}>
      {angles.map((deg) => {
        const a = polar(C, inner, deg);
        const b = polar(C, FACE_R - 2, deg);
        return <line key={deg} x1={a.x} y1={a.y} x2={b.x} y2={b.y} />;
      })}
    </g>
  );
}

function Mark({
  deg,
  r,
  text,
}: {
  readonly deg: number;
  readonly r: number;
  readonly text: string;
}) {
  const p = polar(C, r, deg);
  return (
    <text x={p.x} y={p.y} className="gauge-mark">
      {text}
    </text>
  );
}

function Needle({ deg, tip }: { readonly deg: number; readonly tip?: string }): ReactNode {
  const end = polar(C, TRAVEL_R, deg);
  const tail = polar(C, 10, deg + 180);
  const at = polar(C, TRAVEL_R + 6, deg);
  return (
    <g>
      <line x1={tail.x} y1={tail.y} x2={end.x} y2={end.y} className="gauge-needle" />
      {tip === undefined ? null : (
        <text x={at.x} y={at.y} className="gauge-needle-tip">
          {tip}
        </text>
      )}
    </g>
  );
}

const Hub = () => <circle cx={C} cy={C} r={4} className="gauge-hub" />;

function Stick({ view }: { readonly view: ControlsView }): ReactNode {
  const at = (p: { x: number; y: number }) => ({
    cx: C + p.x * TRAVEL_R,
    cy: C - p.y * TRAVEL_R,
  });
  const lines = [view.stickText];
  if (view.trimText !== undefined) {
    lines.push(`trim ${view.trimText}`);
  }
  return (
    <Tile
      title="Stick"
      lines={lines}
      label="Stick seen from above: forward up, right to the right; trim on the right rim, up is nose up"
    >
      <g className="gauge-grid">
        <line x1={C} x2={C} y1={C - TRAVEL_R} y2={C + TRAVEL_R} />
        <line x1={C - TRAVEL_R} x2={C + TRAVEL_R} y1={C} y2={C} />
        <circle cx={C} cy={C} r={TRAVEL_R / 2} />
        <circle cx={C} cy={C} r={TRAVEL_R} />
      </g>
      <Mark deg={0} r={FACE_R - 6} text="fwd" />
      {view.trim === undefined ? null : (
        <g>
          <Ticks
            angles={ticks(90 - TRIM_SWEEP_DEG, 90 + TRIM_SWEEP_DEG, 2)}
            inner={FACE_R - 6}
            major={false}
          />
          <TrimMarker deg={trimMarkerDeg(view.trim)} />
        </g>
      )}
      {view.held === undefined ? null : <circle {...at(view.held)} r={7} className="gauge-held" />}
      <circle {...at(view.stick)} r={6} className="gauge-ball" />
    </Tile>
  );
}

/** A small triangle on the rim, pointing at the centre. */
function TrimMarker({ deg }: { readonly deg: number }): ReactNode {
  const tip = polar(C, FACE_R - 8, deg);
  const a = polar(C, FACE_R, deg - 5);
  const b = polar(C, FACE_R, deg + 5);
  return (
    <polygon points={`${tip.x},${tip.y} ${a.x},${a.y} ${b.x},${b.y}`} className="gauge-trim" />
  );
}

function Pedals({ view }: { readonly view: ControlsView }): ReactNode {
  const sweep = ticks(-PEDAL_SWEEP_DEG, PEDAL_SWEEP_DEG, 6);
  return (
    <Tile
      title="Pedals"
      lines={[view.pedalsText]}
      label="Pedals: the needle swings towards the pedal pushed forward"
    >
      <Ticks angles={sweep} inner={FACE_R - 6} major={false} />
      <Ticks angles={[-PEDAL_SWEEP_DEG, 0, PEDAL_SWEEP_DEG]} inner={FACE_R - 11} major={true} />
      <Mark deg={-PEDAL_SWEEP_DEG - 16} r={FACE_R - 10} text="L" />
      <Mark deg={PEDAL_SWEEP_DEG + 16} r={FACE_R - 10} text="R" />
      <Needle deg={pedalNeedleDeg(view.pedals)} />
      <Hub />
    </Tile>
  );
}

function Throttle({ view }: { readonly view: ControlsView }): ReactNode {
  const n = view.throttle.length;
  return (
    <Tile
      title={n > 1 ? 'Throttles' : 'Throttle'}
      lines={[view.throttleText]}
      label="Throttle: closed at the lower left, open at the lower right; one needle per engine"
    >
      <Ticks
        angles={ticks(-THROTTLE_SWEEP_DEG, THROTTLE_SWEEP_DEG, 10)}
        inner={FACE_R - 6}
        major={false}
      />
      <Ticks
        angles={ticks(-THROTTLE_SWEEP_DEG, THROTTLE_SWEEP_DEG, 2)}
        inner={FACE_R - 11}
        major={true}
      />
      <Mark deg={-THROTTLE_SWEEP_DEG} r={FACE_R - 20} text="0" />
      <Mark deg={0} r={FACE_R - 20} text="50" />
      <Mark deg={THROTTLE_SWEEP_DEG} r={FACE_R - 20} text="100" />
      {view.throttle.map((t, i) => (
        <Needle
          // biome-ignore lint/suspicious/noArrayIndexKey: one needle per engine, in engine order
          key={i}
          deg={throttleNeedleDeg(t)}
          {...(n > 1 ? { tip: `${i + 1}` } : {})}
        />
      ))}
      <Hub />
    </Tile>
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
  const militaryLever = airframe.data.engines.find(isTurbofan)?.militaryLever;
  const read = (): ControlsView | undefined => {
    const state = world.get(craft, AircraftState);
    return state === undefined ? undefined : controlsView(state.cockpit, trimmable, militaryLever);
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
      <Pedals view={view} />
      <Throttle view={view} />
    </div>
  );
}
