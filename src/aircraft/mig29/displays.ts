// The mig29's live cockpit displays: the head-up display and the head-down display that repeats
// it, drawn on canvases over the model's display quads. The head-up display is conformal: from the
// design eye point its horizon, its pitch lines and its flight-path symbol lie on the real ones.
// Airspeed and altitude stand at the top beside the heading scale, as on the type; units (knots,
// feet, as on the dials of the Polish aircraft) and the smaller symbols are assumed: no picture of
// the working display of a Polish aircraft was found.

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
import { type FlightView, skyDirectionBody } from './flight-view.js';
import type { NodeName } from './model.js';

const DEG = Math.PI / 180;
const GREEN = '#4dff6e';
const FONT = 'ui-monospace, Menlo, Consolas, monospace';

/** Displays are drawn while a camera is this near, m. */
const NEAR_M = 4;
/** The head-down display is redrawn every so many frames. */
const REPEAT_EVERY = 4;
/** Half of the head-down display's width in the picture it repeats, tangent of 12°. */
const REPEAT_HALF = 0.2126;
const HUD_PX_PER_M = 4200;
const REPEAT_PX = 3600;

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
    throw new Error(`mig29: display "${node.name}" is not a mesh`);
  }
  const mesh: Mesh = node;
  const geometry = mesh.geometry.clone();
  const position = geometry.getAttribute('position');
  geometry.computeBoundingBox();
  const box = geometry.boundingBox;
  if (box === null || position.count !== 4) {
    throw new Error(`mig29: display "${node.name}" is not a quad`);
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
    throw new Error(`mig29: display "${node.name}" is not a rectangle`);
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
    throw new Error('mig29: no 2D canvas for the cockpit displays');
  }
  const texture = new CanvasTexture(canvas);
  texture.colorSpace = SRGBColorSpace;
  texture.anisotropy = 4;
  const material = new MeshBasicMaterial({ map: texture, toneMapped: false, fog: false });
  if (glass) {
    // light on a glass: added to what is behind it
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

type Project = (d: Vec3) => { readonly x: number; readonly y: number } | undefined;

/** Pixel of a direction on the glass, as the eye sees it. */
function throughGlass(s: Surface, eye: Vec3): Project {
  const { width: w, height: h } = s.ctx.canvas;
  return (d) => {
    const p = onQuad(s.quad, eye, d);
    return p === undefined ? undefined : { x: ((p.x + 1) / 2) * w, y: ((1 - p.y) / 2) * h };
  };
}

/** The same picture on the head-down display, with the nose in its middle. */
function repeated(s: Surface): Project {
  const { width: w, height: h } = s.ctx.canvas;
  const scale = w / 2 / REPEAT_HALF;
  return (d) =>
    d.z > -0.05
      ? undefined
      : { x: w / 2 + (d.x / -d.z) * scale, y: h * 0.52 - (d.y / -d.z) * scale };
}

function drawSymbols(s: Surface, v: FlightView, rotation: Quat, at: Project): void {
  const { ctx } = s;
  const { width: w, height: h } = ctx.canvas;
  /** Sizes follow the display's height. */
  const u = h / 100;
  // black adds nothing to the view through the glass
  ctx.globalAlpha = 1;
  ctx.fillStyle = '#000';
  ctx.fillRect(0, 0, w, h);
  ctx.strokeStyle = GREEN;
  ctx.fillStyle = GREEN;
  ctx.lineWidth = Math.max(1.5, 0.4 * u);
  ctx.textBaseline = 'middle';
  const line = (x1: number, y1: number, x2: number, y2: number) => {
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
  };
  const text = (t: string, x: number, y: number, size: number, align: CanvasTextAlign) => {
    ctx.font = `600 ${size * u}px ${FONT}`;
    ctx.textAlign = align;
    ctx.fillText(t, x, y);
  };

  // horizon and pitch lines about the heading, in the middle of the picture
  ctx.save();
  ctx.beginPath();
  ctx.rect(w * 0.12, h * 0.2, w * 0.76, h * 0.62);
  ctx.clip();
  const heading = v.headingDeg * DEG;
  for (let deg = -80; deg <= 80; deg += 10) {
    const e = deg * DEG;
    const c = Math.max(0.05, Math.cos(e));
    const half = (deg === 0 ? 8 : 3) * DEG;
    const gap = 1.4 * DEG;
    for (const side of [-1, 1]) {
      const a = at(skyDirectionBody(rotation, e, heading + (side * gap) / c));
      const b = at(skyDirectionBody(rotation, e, heading + (side * half) / c));
      if (a === undefined || b === undefined || Math.abs(a.y) > 4 * h || Math.abs(b.y) > 4 * h) {
        continue;
      }
      ctx.setLineDash(deg < 0 ? [2 * u, 1.4 * u] : []);
      line(a.x, a.y, b.x, b.y);
      if (deg !== 0 && side > 0) {
        ctx.save();
        ctx.translate(b.x, b.y);
        ctx.rotate(Math.atan2(b.y - a.y, b.x - a.x));
        text(` ${deg}`, 0, 0, 3.6, 'left');
        ctx.restore();
      }
    }
  }
  ctx.setLineDash([]);
  ctx.restore();

  // the aircraft: a circle with wings where it is going; a cross straight ahead of the nose
  const ahead = at({ x: 0, y: 0, z: -1 });
  if (ahead !== undefined) {
    line(ahead.x - 1.8 * u, ahead.y, ahead.x + 1.8 * u, ahead.y);
    line(ahead.x, ahead.y - 1.8 * u, ahead.x, ahead.y + 1.8 * u);
  }
  const path = at(v.flightPathBody);
  if (path !== undefined) {
    const x = Math.min(w * 0.88, Math.max(w * 0.12, path.x));
    const y = Math.min(h * 0.82, Math.max(h * 0.2, path.y));
    ctx.beginPath();
    ctx.arc(x, y, 1.5 * u, 0, 2 * Math.PI);
    ctx.stroke();
    line(x - 7 * u, y, x - 1.5 * u, y);
    line(x + 1.5 * u, y, x + 7 * u, y);
    line(x, y - 3.4 * u, x, y - 1.5 * u);
  }

  // heading scale: 40° across, tens numbered
  const tapeY = 13 * u;
  const pxPerDeg = (w * 0.3) / 40;
  for (let d = Math.ceil((v.headingDeg - 20) / 5) * 5; d <= v.headingDeg + 20; d += 5) {
    const x = w / 2 + (d - v.headingDeg) * pxPerDeg;
    const tens = d % 10 === 0;
    line(x, tapeY, x, tapeY - (tens ? 2.4 : 1.4) * u);
    if (tens) {
      text(
        `${(((d + 360) % 360) / 10).toString().padStart(2, '0')}`,
        x,
        tapeY - 5 * u,
        3.8,
        'center',
      );
    }
  }
  line(w / 2, tapeY + 0.6 * u, w / 2 - 1.2 * u, tapeY + 2.8 * u);
  line(w / 2, tapeY + 0.6 * u, w / 2 + 1.2 * u, tapeY + 2.8 * u);

  // airspeed left, altitude right, at the top; below 5000 ft over the ground the radio altitude
  text(Math.round(v.speedKt).toString(), w * 0.13, 13 * u, 6.4, 'left');
  text((Math.round(v.altitudeFt / 10) * 10).toString(), w * 0.87, 13 * u, 6.4, 'right');
  if (v.radioFt < 5000) {
    text(`R ${Math.round(v.radioFt)}`, w * 0.87, 19.5 * u, 4.4, 'right');
  }
  const left = [
    `M ${v.mach.toFixed(2)}`,
    `α ${v.alphaDeg.toFixed(0)}`,
    `G ${v.loadFactor.toFixed(1)}`,
  ];
  left.forEach((t, i) => {
    text(t, w * 0.04, (86 + i * 5) * u - 0.5 * u, 4.4, 'left');
  });
  const right = [
    `${v.verticalFtMin >= 50 ? '+' : ''}${Math.round(v.verticalFtMin / 100) * 100}`,
    v.gear === 'UP' ? '' : v.gear === 'DOWN' ? 'GEAR' : 'GEAR…',
    v.chute ? 'CHUTE' : v.airbrake ? 'BRAKE' : '',
  ];
  right.forEach((t, i) => {
    text(t, w * 0.96, (86 + i * 5) * u - 0.5 * u, 4.4, 'right');
  });
  s.texture.needsUpdate = true;
}

export interface Displays {
  /** Once per frame: redraws the displays a camera is near. */
  update(view: FlightView, rotation: Quat): void;
  dispose(): void;
}

/** Puts live pictures on the model's display quads; `eye` is the pilot's design eye point. */
export function createDisplays(
  scene: Object3D,
  nodes: Readonly<Record<NodeName, Object3D>>,
  eye: Vec3,
): Displays {
  const hud = surface(scene, nodes.Display_HUD, HUD_PX_PER_M, true);
  const repeat = surface(scene, nodes.Display_HDD, REPEAT_PX, false);
  const onGlass = throughGlass(hud, eye);
  const onRepeat = repeated(repeat);
  let frame = 0;
  return {
    update(view, rotation) {
      if (hud.near) {
        drawSymbols(hud, view, rotation, onGlass);
        hud.near = false;
      }
      if (repeat.near && frame++ % REPEAT_EVERY === 0) {
        drawSymbols(repeat, view, rotation, onRepeat);
        repeat.near = false;
      }
    },
    dispose() {
      hud.texture.dispose();
      repeat.texture.dispose();
    },
  };
}
