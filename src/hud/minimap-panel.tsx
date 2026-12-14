// The topographic overview map (HUD, bottom right; src/hud/minimap.ts): north up, centred on the
// aircraft and moving with it. Woods and hedgerows, the airfields with their buildings and a 1 km
// grid are drawn once into a base map; every frame the part round the aircraft is copied into the
// panel with the aircraft's symbol, the airfield names and, at the edge, the direction and
// distance of airfields out of view. A card like the other HUD panels (dark, with a title, the
// heading and the scale under it); a click on the map changes its scale.

import { useFrameCallback, useWorld } from '@usf/ui';
import { type Entity, LocalTransform } from '@usf/world';
import { type ReactNode, useMemo, useRef } from 'react';
import { AIRFIELDS } from '../airfields.js';
import { mapTrees, TREES } from '../scenery.js';
import {
  airfieldFeatures,
  edgeMarker,
  headingDeg,
  headingText,
  type MapFrame,
  type MapPolygon,
  mapFrame,
  toMapPixel,
  treeMark,
  VIEW_SPANS_M,
  viewBlit,
} from './minimap.js';

/** Side of the map in the panel, CSS px. */
const SIZE_PX = 220;

/** Dark, muted topographic colours with the HUD's accents (index.html). */
const COLOURS = {
  meadow: '#2c3329',
  outside: '#1f2124',
  grid: 'rgba(255, 255, 255, 0.08)',
  wood: '#5f8a4c',
  strip: '#a9bd7c',
  stripEdge: '#d7e3b5',
  building: '#e8eaed',
  /** The stick's colour on the controls panel. */
  aircraft: '#ffb347',
  /** The controls panel's fill colour. */
  marker: '#8ab4f8',
  text: '#e8eaed',
  halo: 'rgba(31, 33, 36, 0.85)',
};

/** Traces a world polygon, mapping each corner with `toView`. */
function polygon(
  ctx: CanvasRenderingContext2D,
  p: MapPolygon,
  toView: (x: number, z: number) => { px: number; py: number },
): void {
  ctx.beginPath();
  p.corners.forEach((c, i) => {
    const { px, py } = toView(c.x, c.z);
    if (i === 0) {
      ctx.moveTo(px, py);
    } else {
      ctx.lineTo(px, py);
    }
  });
  ctx.closePath();
}

/** The base map, drawn once: meadow, grid and trees (the airfields are drawn over it each frame). */
function drawBase(frame: MapFrame): HTMLCanvasElement {
  const side = Math.round(frame.sizeM / frame.metresPerPixel);
  const canvas = document.createElement('canvas');
  canvas.width = side;
  canvas.height = side;
  const ctx = canvas.getContext('2d');
  if (ctx === null) {
    return canvas;
  }
  ctx.fillStyle = COLOURS.meadow;
  ctx.fillRect(0, 0, side, side);
  // 1 km grid
  ctx.strokeStyle = COLOURS.grid;
  ctx.lineWidth = 1;
  const kmPx = 1000 / frame.metresPerPixel;
  const first = (Math.ceil(frame.minX / 1000) * 1000 - frame.minX) / frame.metresPerPixel;
  ctx.beginPath();
  for (let p = first; p <= side; p += kmPx) {
    ctx.moveTo(Math.round(p) + 0.5, 0);
    ctx.lineTo(Math.round(p) + 0.5, side);
    ctx.moveTo(0, Math.round(p) + 0.5);
    ctx.lineTo(side, Math.round(p) + 0.5);
  }
  ctx.stroke();
  // woods, hedgerows and single trees
  ctx.fillStyle = COLOURS.wood;
  for (const t of mapTrees()) {
    const m = treeMark(frame, t, 0.6);
    ctx.fillRect(m.px - m.half, m.py - m.half, 2 * m.half, 2 * m.half);
  }
  return canvas;
}

/** A small aircraft seen from above, nose up, about 18 px across. */
function aircraftSymbol(ctx: CanvasRenderingContext2D): void {
  ctx.beginPath();
  ctx.moveTo(0, -9);
  ctx.lineTo(1.5, -3);
  ctx.lineTo(9, -1);
  ctx.lineTo(9, 1.5);
  ctx.lineTo(1.5, 1);
  ctx.lineTo(1, 6);
  ctx.lineTo(4, 7.5);
  ctx.lineTo(4, 9);
  ctx.lineTo(-4, 9);
  ctx.lineTo(-4, 7.5);
  ctx.lineTo(-1, 6);
  ctx.lineTo(-1.5, 1);
  ctx.lineTo(-9, 1.5);
  ctx.lineTo(-9, -1);
  ctx.lineTo(-1.5, -3);
  ctx.closePath();
}

function formatKm(m: number): string {
  return m < 10_000 ? `${(m / 1000).toFixed(1)} km` : `${Math.round(m / 1000)} km`;
}

export function MinimapPanel({ craft }: { readonly craft: Entity }): ReactNode {
  const world = useWorld();
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const zoom = useRef(0);
  const headingRef = useRef<HTMLSpanElement>(null);
  const barRef = useRef<HTMLSpanElement>(null);
  const barTextRef = useRef<HTMLSpanElement>(null);
  const map = useMemo(() => {
    const frame = mapFrame(TREES.extentM);
    const features = airfieldFeatures(AIRFIELDS);
    return { frame, features, base: drawBase(frame) };
  }, []);

  useFrameCallback(() => {
    const canvas = canvasRef.current;
    const t = world.get(craft, LocalTransform);
    const ctx = canvas?.getContext('2d');
    if (canvas === null || t === undefined || ctx === undefined || ctx === null) {
      return;
    }
    const dpr = window.devicePixelRatio || 1;
    const side = Math.round(SIZE_PX * dpr);
    if (canvas.width !== side) {
      canvas.width = side;
      canvas.height = side;
    }
    const { frame, features, base } = map;
    const spanM = VIEW_SPANS_M[zoom.current] ?? 3000;
    const centre = { x: t.position.x, z: t.position.z };
    const { px, py } = toMapPixel(frame, centre.x, centre.z);
    const spanPx = spanM / frame.metresPerPixel;

    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = COLOURS.outside;
    ctx.fillRect(0, 0, side, side);
    const blit = viewBlit(px, py, spanPx, base.width, side);
    if (blit !== undefined) {
      ctx.drawImage(base, blit.sx, blit.sy, blit.sw, blit.sh, blit.dx, blit.dy, blit.dw, blit.dh);
    }

    // from here on in CSS px, the view's centre at the middle
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const half = SIZE_PX / 2;
    const pxPerM = SIZE_PX / spanM;
    const toView = (x: number, z: number) => ({
      px: half + (x - centre.x) * pxPerM,
      py: half + (z - centre.z) * pxPerM,
    });
    // the strips and buildings, sharp at every scale
    for (const a of features) {
      polygon(ctx, a.strip, toView);
      ctx.fillStyle = COLOURS.strip;
      ctx.fill();
      ctx.strokeStyle = COLOURS.stripEdge;
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.fillStyle = COLOURS.building;
      ctx.strokeStyle = COLOURS.building;
      for (const b of a.buildings) {
        polygon(ctx, b, toView);
        ctx.fill();
        ctx.stroke();
      }
    }
    ctx.font = '600 11px system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    for (const a of features) {
      const marker = edgeMarker(centre, a.centre, spanM / 2);
      if (marker === undefined) {
        const x = half + (a.centre.x - centre.x) * pxPerM;
        const y = half + (a.centre.z - centre.z) * pxPerM;
        ctx.lineWidth = 3;
        ctx.strokeStyle = COLOURS.halo;
        ctx.strokeText(a.label, x, y - 12);
        ctx.fillStyle = COLOURS.text;
        ctx.fillText(a.label, x, y - 12);
      } else {
        // an arrow at the edge toward the airfield, with its distance
        const inset = 10;
        const x = half + marker.u * (half - inset);
        const y = half + marker.v * (half - inset);
        ctx.save();
        ctx.translate(x, y);
        ctx.rotate((marker.bearingDeg * Math.PI) / 180);
        ctx.beginPath();
        ctx.moveTo(0, -7);
        ctx.lineTo(5, 3);
        ctx.lineTo(-5, 3);
        ctx.closePath();
        ctx.fillStyle = COLOURS.marker;
        ctx.fill();
        ctx.restore();
        const text = `${a.label} ${formatKm(marker.distanceM)}`;
        // kept wholly inside the map
        const w = ctx.measureText(text).width / 2 + 4;
        const tx = Math.min(Math.max(x - marker.u * 14, w), SIZE_PX - w);
        const ty = Math.min(Math.max(y - marker.v * 14, 10), SIZE_PX - 10);
        ctx.lineWidth = 3;
        ctx.strokeStyle = COLOURS.halo;
        ctx.strokeText(text, tx, ty);
        ctx.fillStyle = COLOURS.text;
        ctx.fillText(text, tx, ty);
      }
    }

    // the aircraft, turned to its heading
    const heading = headingDeg(t.rotation);
    ctx.save();
    ctx.translate(half, half);
    ctx.rotate((heading * Math.PI) / 180);
    aircraftSymbol(ctx);
    ctx.fillStyle = COLOURS.aircraft;
    ctx.fill();
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = '#1f2124';
    ctx.stroke();
    ctx.restore();

    // north mark; the heading and the scale bar are text under the map
    ctx.textAlign = 'left';
    ctx.fillStyle = COLOURS.text;
    ctx.globalAlpha = 0.75;
    ctx.fillText('N', 7, 10);
    ctx.globalAlpha = 1;
    const barM = spanM <= 3000 ? 500 : spanM <= 8000 ? 1000 : 5000;
    if (headingRef.current !== null) {
      headingRef.current.textContent = headingText(heading);
    }
    if (barRef.current !== null && barTextRef.current !== null) {
      barRef.current.style.width = `${barM * pxPerM}px`;
      barTextRef.current.textContent = barM >= 1000 ? `${barM / 1000} km` : `${barM} m`;
    }
  });

  return (
    <div className="minimap-panel controls-card">
      <div className="minimap-head">
        <span className="controls-title">Map</span>
        <span ref={headingRef} className="minimap-heading" />
      </div>
      <canvas
        ref={canvasRef}
        className="minimap"
        title="Click to change the scale"
        onClick={() => {
          zoom.current = (zoom.current + 1) % VIEW_SPANS_M.length;
        }}
      />
      <div className="controls-text minimap-scale">
        <span ref={barRef} className="minimap-bar" />
        <span ref={barTextRef} />
        <span className="minimap-hint">click: scale</span>
      </div>
    </div>
  );
}
