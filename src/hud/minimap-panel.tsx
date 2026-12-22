// The topographic overview map (HUD, bottom right; src/hud/minimap.ts): north up, centred on the
// aircraft and moving with it. Drawn from the same tiles as the world outside: land cover, waters,
// roads, railways, runways and buildings, one tile at a time as they load (src/hud/map-tile.ts),
// with a 1 km grid, the aircraft's symbol and, at the edge, the direction and distance of the home
// field out of view. A card like the other HUD panels (dark, with a title, the heading and the
// scale under it); a click on the map changes its scale.

import type { Terrain } from '@usf/terrain';
import { useFrameCallback, useWorld } from '@usf/ui';
import { type Entity, LocalTransform } from '@usf/world';
import { type ReactNode, useMemo, useRef } from 'react';
import { FIELD } from '../home.js';
import { createMapTiles } from './map-tile.js';
import {
  edgeMarker,
  headingDeg,
  headingText,
  type MapView,
  tileTransform,
  toViewPixel,
  VIEW_SPANS_M,
} from './minimap.js';

/** Side of the map in the panel, CSS px. */
const SIZE_PX = 220;

/** Dark, muted colours with the HUD's accents (index.html). */
const COLOURS = {
  outside: '#1f2124',
  grid: 'rgba(255, 255, 255, 0.08)',
  /** The stick's colour on the controls panel. */
  aircraft: '#ffb347',
  /** The controls panel's fill colour. */
  marker: '#8ab4f8',
  text: '#e8eaed',
  halo: 'rgba(31, 33, 36, 0.85)',
};

/** The home field: the world's origin is on its runway. */
const HOME = { label: FIELD.code, x: 0, z: 0 };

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

export function MinimapPanel({
  craft,
  terrain,
}: {
  readonly craft: Entity;
  readonly terrain: Terrain;
}): ReactNode {
  const world = useWorld();
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const zoom = useRef(0);
  const headingRef = useRef<HTMLSpanElement>(null);
  const barRef = useRef<HTMLSpanElement>(null);
  const barTextRef = useRef<HTMLSpanElement>(null);
  const tiles = useMemo(() => createMapTiles(terrain), [terrain]);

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
    const spanM = VIEW_SPANS_M[zoom.current] ?? 3000;
    const centre = { x: t.position.x, z: t.position.z };
    const view: MapView = { centre, halfSpanM: spanM / 2, sizePx: SIZE_PX };

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = COLOURS.outside;
    ctx.fillRect(0, 0, SIZE_PX, SIZE_PX);
    for (const tile of tiles.around(centre, spanM / 2)) {
      const { width, height } = tile.image;
      const [a, b, c, d, e, f] = tileTransform(view, tile.corners, width, height);
      ctx.setTransform(a * dpr, b * dpr, c * dpr, d * dpr, e * dpr, f * dpr);
      ctx.drawImage(tile.image, 0, 0);
    }

    // from here on in CSS px
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const half = SIZE_PX / 2;
    const pxPerM = SIZE_PX / spanM;
    ctx.strokeStyle = COLOURS.grid;
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (
      let km = Math.ceil((centre.x - spanM / 2) / 1000);
      km * 1000 < centre.x + spanM / 2;
      km++
    ) {
      const { px } = toViewPixel(view, { x: km * 1000, z: 0 });
      ctx.moveTo(px, 0);
      ctx.lineTo(px, SIZE_PX);
    }
    for (
      let km = Math.ceil((centre.z - spanM / 2) / 1000);
      km * 1000 < centre.z + spanM / 2;
      km++
    ) {
      const { py } = toViewPixel(view, { x: 0, z: km * 1000 });
      ctx.moveTo(0, py);
      ctx.lineTo(SIZE_PX, py);
    }
    ctx.stroke();

    ctx.font = '600 11px system-ui, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    const write = (text: string, x: number, y: number): void => {
      ctx.lineWidth = 3;
      ctx.strokeStyle = COLOURS.halo;
      ctx.strokeText(text, x, y);
      ctx.fillStyle = COLOURS.text;
      ctx.fillText(text, x, y);
    };
    const marker = edgeMarker(centre, HOME, spanM / 2);
    if (marker === undefined) {
      const { px, py } = toViewPixel(view, HOME);
      write(HOME.label, px, py - 12);
    } else {
      // an arrow at the edge toward the field, with its distance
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
      const text = `${HOME.label} ${formatKm(marker.distanceM)}`;
      // kept wholly inside the map
      const w = ctx.measureText(text).width / 2 + 4;
      write(
        text,
        Math.min(Math.max(x - marker.u * 14, w), SIZE_PX - w),
        Math.min(Math.max(y - marker.v * 14, 10), SIZE_PX - 10),
      );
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
