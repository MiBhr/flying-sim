// The f35's live cockpit displays: the symbols of the helmet display, the panoramic display (flight
// page, configuration, engine and fuel) and the standby attitude display, drawn on canvases over
// the model's display quads. The aircraft has no head-up display; its helmet shows one fixed ahead
// of the nose instead, which is what stands here: conformal, so that from the design eye point its
// horizon and its flight-path marker lie on the real ones. The symbols are those common to this
// class of aircraft; the pages follow no manual of the type (none is public).

import type { Quat, Vec3 } from '@usf/core';
import {
  AdditiveBlending,
  BufferAttribute,
  CanvasTexture,
  Mesh,
  MeshBasicMaterial,
  type Object3D,
  SRGBColorSpace,
  Vector3,
} from 'three';
import type { AircraftStateData } from '../../flight/state.js';
import { type FlightView, flightView, skyDirectionBody } from './flight-view.js';
import type { NodeName } from './model.js';

const DEG = Math.PI / 180;
const GREEN = '#4dff6e';
const WHITE = '#e8eef0';
const CYAN = '#6fd6e8';
const AMBER = '#ffb347';
const FONT = 'ui-monospace, Menlo, Consolas, monospace';

/** Displays are drawn while a camera is this near, m. */
const NEAR_M = 4;
/** The panoramic and standby displays are redrawn every so many frames. */
const PAGE_EVERY = 6;
const HELMET_PX_PER_M = 2000;
const PAGE_PX = 512;
const PANORAMA_PX_PER_M = 2520;
const STANDBY_PX_PER_M = 2560;

/** A display quad in the model frame: centre and half-size vectors to its right and its top. */
export interface Quad {
  readonly centre: Vec3;
  readonly right: Vec3;
  readonly top: Vec3;
}

const dot = (a: Vec3, b: Vec3): number => a.x * b.x + a.y * b.y + a.z * b.z;
const cross = (a: Vec3, b: Vec3): Vec3 => ({
  x: a.y * b.z - a.z * b.y,
  y: a.z * b.x - a.x * b.z,
  z: a.x * b.y - a.y * b.x,
});

/**
 * Where the line of sight from `eye` along `direction` crosses the quad's plane: [−1, 1] across
 * and up over the quad itself, larger outside it; undefined for a direction away from it.
 */
export function onQuad(
  quad: Quad,
  eye: Vec3,
  direction: Vec3,
): { readonly x: number; readonly y: number } | undefined {
  const n = cross(quad.right, quad.top);
  const toward = dot(direction, n);
  const c = { x: quad.centre.x - eye.x, y: quad.centre.y - eye.y, z: quad.centre.z - eye.z };
  const t = dot(c, n) / toward;
  if (!Number.isFinite(t) || t <= 0) {
    return undefined;
  }
  const p = { x: direction.x * t - c.x, y: direction.y * t - c.y, z: direction.z * t - c.z };
  return {
    x: dot(p, quad.right) / dot(quad.right, quad.right),
    y: dot(p, quad.top) / dot(quad.top, quad.top),
  };
}

interface Surface {
  readonly quad: Quad;
  readonly ctx: CanvasRenderingContext2D;
  readonly texture: CanvasTexture;
  near: boolean;
}

/** Puts a canvas on a display node's quad (its corners: bottom left, bottom right, top right, …). */
function surface(scene: Object3D, node: Object3D, pxPerM: number, glass: boolean): Surface {
  if (!(node instanceof Mesh)) {
    throw new Error(`f35: display "${node.name}" is not a mesh`);
  }
  const mesh: Mesh = node;
  const geometry = mesh.geometry.clone();
  const position = geometry.getAttribute('position');
  geometry.computeBoundingBox();
  const box = geometry.boundingBox;
  if (box === null || position.count !== 4) {
    throw new Error(`f35: display "${node.name}" is not a quad`);
  }
  const { min, max } = box;
  const uv = new Float32Array(8);
  for (let i = 0; i < 4; i++) {
    uv[2 * i] = (position.getX(i) - min.x) / (max.x - min.x);
    uv[2 * i + 1] = (position.getY(i) - min.y) / (max.y - min.y);
  }
  geometry.setAttribute('uv', new BufferAttribute(uv, 2));
  mesh.geometry = geometry;

  scene.updateWorldMatrix(true, true);
  // the edge running up the quad may lean: take the corners' own depth
  const corner = (u: number, v: number): Vector3 => {
    for (let i = 0; i < 4; i++) {
      if (Math.abs((uv[2 * i] ?? 0) - u) < 0.5 && Math.abs((uv[2 * i + 1] ?? 0) - v) < 0.5) {
        const p = new Vector3().fromBufferAttribute(position, i);
        return scene.worldToLocal(mesh.localToWorld(p));
      }
    }
    throw new Error(`f35: display "${node.name}" is not a rectangle`);
  };
  const a = corner(0, 0);
  const b = corner(1, 0);
  const d = corner(0, 1);
  const centre = b.clone().add(d).multiplyScalar(0.5);
  const right = b.clone().sub(a).multiplyScalar(0.5);
  const top = d.clone().sub(a).multiplyScalar(0.5);

  const canvas = document.createElement('canvas');
  canvas.width = Math.round(2 * right.length() * pxPerM);
  canvas.height = Math.round(2 * top.length() * pxPerM);
  const ctx = canvas.getContext('2d');
  if (ctx === null) {
    throw new Error('f35: no 2D canvas for the cockpit displays');
  }
  const texture = new CanvasTexture(canvas);
  texture.colorSpace = SRGBColorSpace;
  texture.anisotropy = 4;
  const material = new MeshBasicMaterial({ map: texture, toneMapped: false, fog: false });
  if (glass) {
    // light on a visor: added to what is behind it
    material.transparent = true;
    material.blending = AdditiveBlending;
    material.depthWrite = false;
  }
  mesh.material = material;
  const out: Surface = { quad: { centre, right, top }, ctx, texture, near: false };
  const at = new Vector3();
  const eye = new Vector3();
  mesh.onBeforeRender = (_renderer, _scene, camera) => {
    out.near ||=
      at
        .setFromMatrixPosition(mesh.matrixWorld)
        .distanceTo(eye.setFromMatrixPosition(camera.matrixWorld)) < NEAR_M;
  };
  return out;
}

function drawHelmet(s: Surface, v: FlightView, rotation: Quat, eye: Vec3): void {
  const { ctx } = s;
  const { width: w, height: h } = ctx.canvas;
  // black adds nothing to the view through the visor
  ctx.globalAlpha = 1;
  ctx.fillStyle = '#000';
  ctx.fillRect(0, 0, w, h);
  ctx.strokeStyle = GREEN;
  ctx.fillStyle = GREEN;
  ctx.lineWidth = 3;
  ctx.textBaseline = 'middle';
  const at = (d: Vec3) => {
    const p = onQuad(s.quad, eye, d);
    return p === undefined ? undefined : { x: ((p.x + 1) / 2) * w, y: ((1 - p.y) / 2) * h };
  };
  const line = (x1: number, y1: number, x2: number, y2: number) => {
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
  };

  // pitch ladder about the heading of the flight path, inside the middle of the picture
  ctx.save();
  ctx.beginPath();
  ctx.rect(w * 0.2, h * 0.1, w * 0.6, h * 0.78);
  ctx.clip();
  ctx.font = `600 24px ${FONT}`;
  const heading = v.headingDeg * DEG;
  for (let deg = -85; deg <= 85; deg += 5) {
    const e = deg * DEG;
    const c = Math.max(0.05, Math.cos(e));
    const half = (deg === 0 ? 7 : 3.2) * DEG;
    const gap = 1.1 * DEG;
    for (const side of [-1, 1]) {
      const a = at(skyDirectionBody(rotation, e, heading + (side * gap) / c));
      const b = at(skyDirectionBody(rotation, e, heading + (side * half) / c));
      if (a === undefined || b === undefined || Math.abs(a.y) > 4 * h || Math.abs(b.y) > 4 * h) {
        continue;
      }
      ctx.setLineDash(deg < 0 ? [12, 8] : []);
      line(a.x, a.y, b.x, b.y);
      if (deg !== 0) {
        ctx.save();
        ctx.translate(b.x, b.y);
        ctx.rotate(Math.atan2((b.y - a.y) * side, (b.x - a.x) * side));
        ctx.textAlign = side < 0 ? 'right' : 'left';
        ctx.fillText(` ${Math.abs(deg)} `, 0, 0);
        ctx.restore();
      }
    }
  }
  ctx.setLineDash([]);
  ctx.restore();

  // gun cross: straight ahead; flight-path marker: where the aircraft is going
  const ahead = at({ x: 0, y: 0, z: -1 });
  if (ahead !== undefined) {
    line(ahead.x - 14, ahead.y, ahead.x + 14, ahead.y);
    line(ahead.x, ahead.y - 14, ahead.x, ahead.y + 14);
  }
  const path = at(v.flightPathBody);
  if (path !== undefined) {
    const x = Math.min(w * 0.8, Math.max(w * 0.2, path.x));
    const y = Math.min(h * 0.88, Math.max(h * 0.1, path.y));
    ctx.beginPath();
    ctx.arc(x, y, 11, 0, 2 * Math.PI);
    ctx.stroke();
    line(x - 30, y, x - 11, y);
    line(x + 11, y, x + 30, y);
    line(x, y - 24, x, y - 11);
  }

  // airspeed left, altitude right, heading below
  ctx.font = `600 30px ${FONT}`;
  const box = (x: number, y: number, text: string, width: number) => {
    ctx.strokeRect(x - width / 2, y - 20, width, 40);
    ctx.textAlign = 'center';
    ctx.fillText(text, x, y + 1);
  };
  const mid = h * 0.45;
  box(w * 0.1, mid, Math.round(v.speedKt).toString(), 92);
  box(
    w * 0.885,
    mid,
    Math.round(v.altitudeFt / 10)
      .toString()
      .concat('0'),
    122,
  );
  box(
    w / 2,
    h * 0.94,
    Math.round(v.headingDeg % 360)
      .toString()
      .padStart(3, '0'),
    76,
  );
  ctx.font = `600 24px ${FONT}`;
  ctx.textAlign = 'left';
  const left = [
    `${v.loadFactor.toFixed(1)} G`,
    `M ${v.mach.toFixed(2)}`,
    `α ${v.alphaDeg.toFixed(0)}`,
  ];
  left.forEach((t, i) => {
    ctx.fillText(t, w * 0.02, h * 0.68 + i * 30);
  });
  ctx.textAlign = 'right';
  const right = [
    `${Math.round(v.verticalFtMin / 100) * 100}`,
    v.gear === 'UP' ? '' : v.gear === 'DOWN' ? 'GEAR' : 'GEAR ↕',
    v.airbrake ? 'SPD BRK' : '',
  ];
  right.forEach((t, i) => {
    ctx.fillText(t, w * 0.98, h * 0.68 + i * 30);
  });
  s.texture.needsUpdate = true;
}

function drawFlightPage(ctx: CanvasRenderingContext2D, v: FlightView): void {
  const n = PAGE_PX;
  const c = n / 2;
  const pxPerDeg = 6;
  ctx.fillStyle = '#05080a';
  ctx.fillRect(0, 0, n, n);
  ctx.save();
  ctx.beginPath();
  ctx.rect(96, 56, n - 192, n - 150);
  ctx.clip();
  const cy = 56 + (n - 150) / 2;
  ctx.translate(c, cy);
  ctx.rotate(-v.rollDeg * DEG);
  ctx.translate(0, v.pitchDeg * pxPerDeg);
  ctx.fillStyle = '#14558c';
  ctx.fillRect(-n, -200 * pxPerDeg, 2 * n, 200 * pxPerDeg);
  ctx.fillStyle = '#5b3a1c';
  ctx.fillRect(-n, 0, 2 * n, 200 * pxPerDeg);
  ctx.strokeStyle = WHITE;
  ctx.fillStyle = WHITE;
  ctx.lineWidth = 3;
  ctx.font = `600 18px ${FONT}`;
  ctx.textBaseline = 'middle';
  ctx.textAlign = 'left';
  for (let deg = -90; deg <= 90; deg += 10) {
    const half = deg === 0 ? n : 48;
    ctx.beginPath();
    ctx.moveTo(-half, -deg * pxPerDeg);
    ctx.lineTo(half, -deg * pxPerDeg);
    ctx.stroke();
    if (deg !== 0) {
      ctx.fillText(`${Math.abs(deg)}`, half + 6, -deg * pxPerDeg);
    }
  }
  ctx.restore();
  // the aircraft
  ctx.strokeStyle = AMBER;
  ctx.lineWidth = 6;
  ctx.beginPath();
  ctx.moveTo(c - 80, cy);
  ctx.lineTo(c - 28, cy);
  ctx.lineTo(c, cy + 20);
  ctx.lineTo(c + 28, cy);
  ctx.lineTo(c + 80, cy);
  ctx.stroke();
  const label = (x: number, y: number, name: string, value: string) => {
    ctx.textAlign = 'center';
    ctx.fillStyle = CYAN;
    ctx.font = `600 18px ${FONT}`;
    ctx.fillText(name, x, y);
    ctx.fillStyle = WHITE;
    ctx.font = `600 26px ${FONT}`;
    ctx.fillText(value, x, y + 28);
  };
  label(48, 180, 'KIAS', Math.round(v.speedKt).toString());
  label(48, 260, 'MACH', v.mach.toFixed(2));
  label(48, 340, 'G', v.loadFactor.toFixed(1));
  label(n - 48, 180, 'FT', Math.round(v.altitudeFt).toString());
  label(n - 48, 260, 'FT/MIN', (Math.round(v.verticalFtMin / 10) * 10).toString());
  label(n - 48, 340, 'AOA', v.alphaDeg.toFixed(1));
  label(c, 14, 'HDG', '');
  ctx.fillText(
    Math.round(v.headingDeg % 360)
      .toString()
      .padStart(3, '0'),
    c,
    38,
  );
}

function drawEnginePage(ctx: CanvasRenderingContext2D, v: FlightView): void {
  const n = PAGE_PX;
  ctx.fillStyle = '#05080a';
  ctx.fillRect(0, 0, n, n);
  ctx.textBaseline = 'middle';
  const dial = (x: number, y: number, name: string, value: string, share: number) => {
    const from = 140 * DEG;
    const sweep = 260 * DEG;
    ctx.lineWidth = 5;
    ctx.strokeStyle = '#2f3f45';
    ctx.beginPath();
    ctx.arc(x, y, 84, from, from + sweep);
    ctx.stroke();
    ctx.strokeStyle = GREEN;
    ctx.beginPath();
    ctx.arc(x, y, 84, from, from + sweep * Math.min(1, Math.max(0, share)));
    ctx.stroke();
    ctx.textAlign = 'center';
    ctx.fillStyle = WHITE;
    ctx.font = `600 36px ${FONT}`;
    ctx.fillText(value, x, y);
    ctx.fillStyle = CYAN;
    ctx.font = `600 18px ${FONT}`;
    ctx.fillText(name, x, y + 40);
  };
  dial(136, 140, 'RPM %', v.rpmPercent.toFixed(0), v.rpmPercent / 110);
  dial(376, 140, 'NOZ %', v.nozzlePercent.toFixed(0), v.nozzlePercent / 100);
  const row = (y: number, name: string, value: string, color = WHITE) => {
    ctx.textAlign = 'left';
    ctx.fillStyle = CYAN;
    ctx.font = `600 22px ${FONT}`;
    ctx.fillText(name, 60, y);
    ctx.textAlign = 'right';
    ctx.fillStyle = color;
    ctx.font = `600 28px ${FONT}`;
    ctx.fillText(value, n - 60, y);
  };
  row(276, 'ENGINE', v.engineMode, v.engineMode === 'RUNNING' ? GREEN : AMBER);
  row(320, 'THRUST kN', v.thrustKn.toFixed(1));
  row(
    364,
    'AFTERBURNER',
    v.afterburnerPercent < 1 ? 'OFF' : `${v.afterburnerPercent.toFixed(0)} %`,
  );
  row(408, 'FUEL FLOW LB/H', Math.round(v.fuelFlowLbH).toString());
  row(452, 'FUEL LB', Math.round(v.fuelLb).toString(), v.fuelLb < 2000 ? AMBER : WHITE);
}

/** Configuration page, half as wide as the other two: gear, brake, bays and the heading. */
function drawStatusPage(ctx: CanvasRenderingContext2D, v: FlightView): void {
  const w = PAGE_PX / 2;
  ctx.fillStyle = '#05080a';
  ctx.fillRect(0, 0, w, PAGE_PX);
  ctx.textBaseline = 'middle';
  // heading rose, the nose upwards
  const c = { x: w / 2, y: 140 };
  ctx.strokeStyle = WHITE;
  ctx.fillStyle = WHITE;
  ctx.lineWidth = 2;
  ctx.font = `600 18px ${FONT}`;
  ctx.textAlign = 'center';
  for (let deg = 0; deg < 360; deg += 10) {
    const a = (deg - v.headingDeg) * DEG;
    const inner = deg % 30 === 0 ? 82 : 90;
    ctx.beginPath();
    ctx.moveTo(c.x + inner * Math.sin(a), c.y - inner * Math.cos(a));
    ctx.lineTo(c.x + 98 * Math.sin(a), c.y - 98 * Math.cos(a));
    ctx.stroke();
    if (deg % 90 === 0) {
      ctx.fillText('NESW'[deg / 90] ?? '', c.x + 64 * Math.sin(a), c.y - 64 * Math.cos(a));
    }
  }
  ctx.fillStyle = GREEN;
  ctx.beginPath();
  ctx.moveTo(c.x, c.y - 26);
  ctx.lineTo(c.x + 16, c.y + 20);
  ctx.lineTo(c.x, c.y + 10);
  ctx.lineTo(c.x - 16, c.y + 20);
  ctx.fill();
  const row = (y: number, name: string, value: string, color: string) => {
    ctx.textAlign = 'left';
    ctx.fillStyle = CYAN;
    ctx.font = `600 20px ${FONT}`;
    ctx.fillText(name, 16, y);
    ctx.textAlign = 'right';
    ctx.fillStyle = color;
    ctx.font = `600 22px ${FONT}`;
    ctx.fillText(value, w - 16, y);
  };
  row(300, 'GEAR', v.gear, v.gear === 'DOWN' ? GREEN : v.gear === 'UP' ? WHITE : AMBER);
  row(344, 'SPD BRK', v.airbrake ? 'OUT' : 'IN', v.airbrake ? AMBER : WHITE);
  row(388, 'BAYS', 'CLOSED', WHITE);
}

/** The panoramic display: flight, configuration, engine and fuel, side by side. */
function drawPanorama(s: Surface, v: FlightView): void {
  const { ctx } = s;
  const { width, height } = ctx.canvas;
  const k = Math.min(width / (2.5 * PAGE_PX), height / PAGE_PX);
  ctx.fillStyle = '#05080a';
  ctx.fillRect(0, 0, width, height);
  const page = (
    x: number,
    w: number,
    draw: (c: CanvasRenderingContext2D, v: FlightView) => void,
  ) => {
    ctx.save();
    ctx.scale(k, k);
    ctx.translate(x, 0);
    ctx.beginPath();
    ctx.rect(0, 0, w, PAGE_PX);
    ctx.clip();
    draw(ctx, v);
    ctx.strokeStyle = '#2f3f45';
    ctx.lineWidth = 3;
    ctx.strokeRect(0, 0, w, PAGE_PX);
    ctx.restore();
  };
  page(0, PAGE_PX, drawFlightPage);
  page(PAGE_PX, PAGE_PX / 2, drawStatusPage);
  page(1.5 * PAGE_PX, PAGE_PX, drawEnginePage);
  s.texture.needsUpdate = true;
}

/** The standby display: the flight page, small. */
function drawStandby(s: Surface, v: FlightView): void {
  const { ctx } = s;
  ctx.save();
  ctx.scale(ctx.canvas.width / PAGE_PX, ctx.canvas.height / PAGE_PX);
  drawFlightPage(ctx, v);
  ctx.restore();
  s.texture.needsUpdate = true;
}

export interface Displays {
  /** Once per frame: redraws the displays a camera is near. */
  update(state: AircraftStateData, rotation: Quat): void;
  dispose(): void;
}

/** Puts live pictures on the model's display quads; `eye` is the pilot's design eye point. */
export function createDisplays(
  scene: Object3D,
  nodes: Readonly<Record<NodeName, Object3D>>,
  eye: Vec3,
): Displays {
  const helmet = surface(scene, nodes.Display_HMD, HELMET_PX_PER_M, true);
  const pages = [
    { on: surface(scene, nodes.Display_Panorama, PANORAMA_PX_PER_M, false), draw: drawPanorama },
    { on: surface(scene, nodes.Display_Standby, STANDBY_PX_PER_M, false), draw: drawStandby },
  ];
  let frame = 0;
  return {
    update(state, rotation) {
      if (!helmet.near && !pages.some((p) => p.on.near)) {
        frame = 0;
        return;
      }
      const v = flightView(state, rotation);
      if (helmet.near) {
        drawHelmet(helmet, v, rotation, eye);
        helmet.near = false;
      }
      if (frame++ % PAGE_EVERY === 0) {
        for (const { on, draw } of pages) {
          if (on.near) {
            draw(on, v);
            on.near = false;
          }
        }
      }
    },
    dispose() {
      for (const s of [helmet, ...pages.map((p) => p.on)]) {
        s.texture.dispose();
      }
    },
  };
}
