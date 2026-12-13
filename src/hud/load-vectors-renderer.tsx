// Force and moment vectors on the aircraft (key V): the arrows of src/hud/load-vectors.ts drawn
// in the aircraft's own frame, as a child of its renderer, so they follow the interpolated model.
// Drawn over everything (no depth test) so arrows inside the airframe stay visible. Built once and
// updated in place every frame: no allocation per frame except the labels, redrawn 5 times a second.

import type { InputReader, Vec3 } from '@usf/core';
import { RigidBody } from '@usf/physics';
import { useFrameCallback, useWorld } from '@usf/ui';
import { type Entity, LocalTransform } from '@usf/world';
import { type ReactNode, useEffect, useMemo } from 'react';
import {
  BufferAttribute,
  BufferGeometry,
  CanvasTexture,
  ConeGeometry,
  CylinderGeometry,
  Group,
  Mesh,
  MeshBasicMaterial,
  Quaternion,
  Sprite,
  SpriteMaterial,
  Vector3,
} from 'three';
import { worldToBody } from '../flight/math.js';
import { AircraftState } from '../flight/state.js';
import {
  type LoadArrow,
  loadArrows,
  momentArcs,
  nextVectorMode,
  shownArrows,
  type VectorMode,
} from './load-vectors.js';

/** Drawn after the scene, over the aircraft. */
const RENDER_ORDER = 1000;
/** Arrow head, in shaft radii: its length and its base radius. */
const HEAD_LENGTH = 10;
const HEAD_WIDTH = 4;
const MAX_ARROWS = 16;
const MAX_SWEEP_RAD = (300 * Math.PI) / 180;
const ARC_SEGMENTS = 64;
const ARC_SIDES = 8;
const LABEL_REFRESH_MS = 200;
const UP = new Vector3(0, 1, 0);
const Z = new Vector3(0, 0, 1);

function material(): MeshBasicMaterial {
  return new MeshBasicMaterial({
    depthTest: false,
    depthWrite: false,
    transparent: true,
    opacity: 0.95,
    fog: false,
  });
}

/** A text label: a sprite on a small canvas, redrawn only when its text or colour changes. */
class Label {
  readonly sprite: Sprite;
  private readonly canvas = document.createElement('canvas');
  private readonly texture: CanvasTexture;
  private text = '';

  constructor(heightM: number) {
    this.canvas.width = 512;
    this.canvas.height = 64;
    this.texture = new CanvasTexture(this.canvas);
    this.sprite = new Sprite(
      new SpriteMaterial({ map: this.texture, depthTest: false, depthWrite: false, fog: false }),
    );
    this.sprite.renderOrder = RENDER_ORDER + 1;
    this.sprite.scale.set(heightM * 8, heightM, 1);
    this.sprite.center.set(0, 0.5);
  }

  set(text: string, color: string): void {
    const key = `${color}|${text}`;
    if (key === this.text) {
      return;
    }
    this.text = key;
    const ctx = this.canvas.getContext('2d');
    if (ctx === null) {
      return;
    }
    ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
    ctx.font = 'bold 40px system-ui, sans-serif';
    ctx.textBaseline = 'middle';
    ctx.lineWidth = 8;
    ctx.strokeStyle = 'rgba(0, 0, 0, 0.75)';
    ctx.strokeText(text, 4, 32);
    ctx.fillStyle = color;
    ctx.fillText(text, 4, 32);
    this.texture.needsUpdate = true;
  }

  dispose(): void {
    this.texture.dispose();
    this.sprite.material.dispose();
  }
}

/** Shaft and head along +Y from the origin, scaled to each arrow's length. */
class ArrowObject {
  readonly root = new Group();
  private readonly mat = material();
  private readonly shaft: Mesh;
  private readonly head: Mesh;
  readonly label: Label;
  private readonly q = new Quaternion();
  private readonly dir = new Vector3();

  constructor(
    shaftGeometry: CylinderGeometry,
    headGeometry: ConeGeometry,
    private readonly radiusM: number,
    labelM: number,
  ) {
    this.shaft = new Mesh(shaftGeometry, this.mat);
    this.head = new Mesh(headGeometry, this.mat);
    for (const m of [this.shaft, this.head]) {
      m.renderOrder = RENDER_ORDER;
      this.root.add(m);
    }
    this.label = new Label(labelM);
    this.root.add(this.label.sprite);
  }

  show(a: LoadArrow, text: string | undefined): void {
    const length = Math.hypot(a.vectorBody.x, a.vectorBody.y, a.vectorBody.z);
    // a head of fixed size, well wider than the shaft, so a short arrow still reads as one
    const head = Math.min(length * 0.5, this.radiusM * HEAD_LENGTH);
    this.mat.color.set(a.color);
    this.root.position.set(a.originBody.x, a.originBody.y, a.originBody.z);
    this.dir.set(a.vectorBody.x, a.vectorBody.y, a.vectorBody.z).divideScalar(length);
    this.root.quaternion.copy(this.q.setFromUnitVectors(UP, this.dir));
    this.shaft.scale.set(this.radiusM, length - head, this.radiusM);
    this.head.position.set(0, length - head, 0);
    this.head.scale.set(this.radiusM * HEAD_WIDTH, head, this.radiusM * HEAD_WIDTH);
    // the airflow's label at its upstream end, away from the centre of mass where most arrows meet
    this.label.sprite.position.set(0, a.id === 'airflow' ? 0 : length + this.radiusM * 2, 0);
    if (text !== undefined) {
      this.label.set(text, a.color);
    }
    this.root.visible = true;
  }

  dispose(): void {
    this.mat.dispose();
    this.label.dispose();
  }
}

/**
 * A tube along a circle of `radiusM` in the XY plane, from +X counter-clockwise about +Z through
 * MAX_SWEEP_RAD, its triangles in order along the arc so a draw range shows any part of it.
 */
function arcGeometry(radiusM: number, tubeM: number): BufferGeometry {
  const ring = ARC_SIDES + 1;
  const positions = new Float32Array((ARC_SEGMENTS + 1) * ring * 3);
  for (let i = 0; i <= ARC_SEGMENTS; i++) {
    const t = (MAX_SWEEP_RAD * i) / ARC_SEGMENTS;
    const c = Math.cos(t);
    const s = Math.sin(t);
    for (let j = 0; j < ring; j++) {
      const u = (2 * Math.PI * j) / ARC_SIDES;
      const r = radiusM + tubeM * Math.cos(u);
      positions.set([r * c, r * s, tubeM * Math.sin(u)], (i * ring + j) * 3);
    }
  }
  const index: number[] = [];
  for (let i = 0; i < ARC_SEGMENTS; i++) {
    for (let j = 0; j < ARC_SIDES; j++) {
      const a = i * ring + j;
      const b = (i + 1) * ring + j;
      index.push(a, b, a + 1, a + 1, b, b + 1);
    }
  }
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(positions, 3));
  g.setIndex(index);
  return g;
}

/** A moment: an arc about its axis through the centre of mass with a head at its end. */
class ArcObject {
  readonly root = new Group();
  private readonly mat = material();
  private readonly arc: Mesh;
  private readonly head: Mesh;
  readonly label: Label;
  private readonly axis = new Vector3();

  constructor(
    private readonly radiusM: number,
    tubeM: number,
    headGeometry: ConeGeometry,
    labelM: number,
  ) {
    this.arc = new Mesh(arcGeometry(radiusM, tubeM), this.mat);
    this.head = new Mesh(headGeometry, this.mat);
    this.head.scale.set(tubeM * 3, tubeM * 8, tubeM * 3);
    for (const m of [this.arc, this.head]) {
      m.renderOrder = RENDER_ORDER;
      this.root.add(m);
    }
    this.label = new Label(labelM);
    this.root.add(this.label.sprite);
  }

  show(color: string, axisBody: Vec3, sweepRad: number, text: string | undefined): void {
    this.mat.color.set(color);
    this.axis.set(axisBody.x, axisBody.y, axisBody.z);
    this.root.quaternion.setFromUnitVectors(Z, this.axis);
    const segments = Math.max(1, Math.round((ARC_SEGMENTS * sweepRad) / MAX_SWEEP_RAD));
    this.arc.geometry.setDrawRange(0, segments * ARC_SIDES * 6);
    const end = (MAX_SWEEP_RAD * segments) / ARC_SEGMENTS;
    // the head at the end of the arc, along its tangent (cone axis +Y turned to the tangent)
    this.head.position.set(this.radiusM * Math.cos(end), this.radiusM * Math.sin(end), 0);
    this.head.rotation.set(0, 0, end);
    this.label.sprite.position.set(this.radiusM * 1.1, 0, 0);
    if (text !== undefined) {
      this.label.set(text, color);
    }
    this.root.visible = true;
  }

  dispose(): void {
    this.arc.geometry.dispose();
    this.mat.dispose();
    this.label.dispose();
  }
}

function kilo(v: number, unit: string): string {
  return `${(v / 1000).toFixed(Math.abs(v) < 10_000 ? 2 : 1)} k${unit}`;
}

export interface LoadVectorsProps {
  readonly entity: Entity;
  /** Wing span, m: sizes the arrows. */
  readonly spanM: number;
  /** Where sources are recognised (propeller hubs by engine id), m, body frame. */
  readonly anchors?: Readonly<Record<string, Vec3>>;
  /** m/s², the physics system's gravity. */
  readonly gravity: Vec3;
  /** Frame-channel input: `vectors` pressed toggles the overlay. */
  readonly input: () => InputReader;
}

export function LoadVectors({
  entity,
  spanM,
  anchors,
  gravity,
  input,
}: LoadVectorsProps): ReactNode {
  const world = useWorld();
  const overlay = useMemo(() => {
    const root = new Group();
    root.visible = false;
    const shaft = new CylinderGeometry(1, 1, 1, 10).translate(0, 0.5, 0);
    const head = new ConeGeometry(1, 1, 14).translate(0, 0.5, 0);
    const radius = 0.0025 * spanM;
    const labelM = 0.03 * spanM;
    const arrows = Array.from(
      { length: MAX_ARROWS },
      () => new ArrowObject(shaft, head, radius, labelM),
    );
    const arcs = [0.1, 0.13, 0.16].map((r) => new ArcObject(r * spanM, radius * 0.8, head, labelM));
    for (const o of [...arrows, ...arcs]) {
      root.add(o.root);
    }
    return { root, shaft, head, arrows, arcs, lastLabels: 0, mode: 'off' as VectorMode };
  }, [spanM]);
  useEffect(
    () => () => {
      overlay.shaft.dispose();
      overlay.head.dispose();
      for (const o of [...overlay.arrows, ...overlay.arcs]) {
        o.dispose();
      }
    },
    [overlay],
  );
  useFrameCallback(() => {
    if (input().pressed('vectors')) {
      overlay.mode = nextVectorMode(overlay.mode);
      overlay.root.visible = overlay.mode !== 'off';
    }
    if (!overlay.root.visible) {
      return;
    }
    const state = world.get(entity, AircraftState);
    const body = world.get(entity, RigidBody);
    const t = world.get(entity, LocalTransform);
    if (state === undefined || body === undefined || t === undefined) {
      return;
    }
    const weightN = (body.mass ?? 0) * Math.hypot(gravity.x, gravity.y, gravity.z);
    const velocityBody = worldToBody(t.rotation, body.linearVelocity);
    const all = loadArrows(state.outputs.loads, weightN, t.rotation, velocityBody, {
      metresPerNewton: (0.35 * spanM) / Math.max(weightN, 1),
      // long enough for a shaft behind the head
      minLengthM: 0.06 * spanM,
      maxOffsetM: spanM,
      ...(anchors === undefined ? {} : { anchors }),
    });
    const arrows = shownArrows(all, overlay.mode, weightN);
    const torque = state.outputs.loads.reduce(
      (s, l) => ({
        x: s.x + l.torqueBodyNm.x,
        y: s.y + l.torqueBodyNm.y,
        z: s.z + l.torqueBodyNm.z,
      }),
      { x: 0, y: 0, z: 0 },
    );
    const arcs = momentArcs(torque, { referenceNm: 0.1 * weightN * spanM });
    const now = performance.now();
    const labels = now - overlay.lastLabels >= LABEL_REFRESH_MS;
    if (labels) {
      overlay.lastLabels = now;
    }
    overlay.arrows.forEach((o, i) => {
      const a = arrows[i];
      if (a === undefined) {
        o.root.visible = false;
        return;
      }
      const text = a.id === 'airflow' ? a.label : `${a.label} ${kilo(a.magnitudeN, 'N')}`;
      o.show(a, labels ? text : undefined);
    });
    overlay.arcs.forEach((o, i) => {
      const a = arcs[i];
      if (a === undefined) {
        o.root.visible = false;
        return;
      }
      const side = { roll: ['L', 'R'], pitch: ['down', 'up'], yaw: ['L', 'R'] }[a.axis];
      const text = `${a.label} ${side[a.valueNm >= 0 ? 1 : 0]} ${kilo(Math.abs(a.valueNm), 'N·m')}`;
      o.show(a.color, a.axisBody, a.sweepRad, labels ? text : undefined);
    });
  });
  return <primitive object={overlay.root} />;
}
