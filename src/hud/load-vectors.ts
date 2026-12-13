// Force and moment vectors (HUD, key V): what the telemetry table lists, drawn on the aircraft in
// its own frame (model frame = body frame, origin at the centre of mass). Each source's force sits
// on its line of action, so the arrows show where the moments come from: a tailplane pushing down
// behind the centre of mass, the wing's lift ahead of or behind it. Pure: no rendering.

import type { Quat, Vec3 } from '@usf/core';
import { vec3Cross, vec3Dot, vec3Length, vec3Scale, worldToBody } from '../flight/math.js';
import type { LoadSource } from '../flight/state.js';
import {
  AIRFLOW_STYLE,
  loadColor,
  loadLabel,
  loadRank,
  TOTAL_STYLE,
  WEIGHT_STYLE,
} from './load-style.js';

export interface LoadArrow {
  /** Source id, or `weight`, `total`, `airflow`. */
  readonly id: string;
  readonly label: string;
  readonly color: string;
  /** Tail of the arrow, m, body frame. */
  readonly originBody: Vec3;
  /** The arrow itself, m, body frame. */
  readonly vectorBody: Vec3;
  /** The force it stands for, N (0 for the airflow). */
  readonly magnitudeN: number;
}

export interface ArrowScale {
  /** Arrow length per newton, m/N. */
  readonly metresPerNewton: number;
  /** Shortest force arrow, m: a small force stays visible, its direction true. */
  readonly minLengthM: number;
  /** A line of action farther than this from the centre of mass is drawn through it, m. */
  readonly maxOffsetM: number;
  /**
   * Where a source is recognised (a propeller hub), m, body frame: its arrow sits at the point of
   * its line of action nearest that, instead of nearest the centre of mass.
   */
  readonly anchors?: Readonly<Record<string, Vec3>>;
}

/** Smallest force worth an arrow, N. */
const MIN_FORCE_N = 1;
/** The total gets an arrow from this share of the weight; below it the aircraft is in balance. */
const TOTAL_SHARE = 0.02;
/** Slowest airspeed with a meaningful airflow direction, m/s. */
const MIN_AIRSPEED_MS = 1;
const ZERO: Vec3 = { x: 0, y: 0, z: 0 };

function arrowOf(id: string, label: string, color: string, origin: Vec3, f: Vec3, s: ArrowScale) {
  const magnitudeN = vec3Length(f);
  const length = Math.max(s.minLengthM, magnitudeN * s.metresPerNewton);
  return {
    id,
    label,
    color,
    originBody: origin,
    vectorBody: vec3Scale(f, length / magnitudeN),
    magnitudeN,
  };
}

/**
 * The point of the force's line of action nearest the centre of mass, from the force and its
 * moment about the centre of mass: r = F × M / |F|². A moment along the force (a propeller's
 * torque about its thrust line) leaves it in place.
 */
function lineOfAction(force: Vec3, torque: Vec3, maxOffsetM: number, anchor?: Vec3): Vec3 {
  const f2 = vec3Dot(force, force);
  let r = vec3Scale(vec3Cross(force, torque), 1 / f2);
  if (vec3Length(r) > maxOffsetM) {
    r = ZERO;
  }
  if (anchor !== undefined) {
    // slide along the line to the point nearest the anchor
    const along = vec3Dot({ x: anchor.x - r.x, y: anchor.y - r.y, z: anchor.z - r.z }, force) / f2;
    r = { x: r.x + along * force.x, y: r.y + along * force.y, z: r.z + along * force.z };
  }
  // (+ 0 turns a negated zero into 0)
  return { x: r.x + 0, y: r.y + 0, z: r.z + 0 };
}

/**
 * One arrow per load source with a force (on its line of action), the weight and, out of
 * balance, the total at the centre of mass, and the airflow (against `velocityBody`, ending at the centre of mass, as long
 * as the weight's arrow).
 */
export function loadArrows(
  loads: readonly LoadSource[],
  weightN: number,
  rotation: Quat,
  velocityBody: Vec3,
  scale: ArrowScale,
): LoadArrow[] {
  const arrows: LoadArrow[] = [];
  let total = worldToBody(rotation, { x: 0, y: -weightN, z: 0 });
  for (const l of [...loads].sort((a, b) => loadRank(a.id) - loadRank(b.id))) {
    total = {
      x: total.x + l.forceBodyN.x,
      y: total.y + l.forceBodyN.y,
      z: total.z + l.forceBodyN.z,
    };
    if (vec3Length(l.forceBodyN) < MIN_FORCE_N) {
      continue;
    }
    const origin = lineOfAction(
      l.forceBodyN,
      l.torqueBodyNm,
      scale.maxOffsetM,
      scale.anchors?.[l.id],
    );
    arrows.push(arrowOf(l.id, loadLabel(l.id), loadColor(l.id), origin, l.forceBodyN, scale));
  }
  if (weightN >= MIN_FORCE_N) {
    const weight = worldToBody(rotation, { x: 0, y: -weightN, z: 0 });
    arrows.push(arrowOf('weight', WEIGHT_STYLE.label, WEIGHT_STYLE.color, ZERO, weight, scale));
  }
  if (vec3Length(total) >= Math.max(MIN_FORCE_N, TOTAL_SHARE * weightN)) {
    arrows.push(arrowOf('total', TOTAL_STYLE.label, TOTAL_STYLE.color, ZERO, total, scale));
  }
  const airspeed = vec3Length(velocityBody);
  if (airspeed >= MIN_AIRSPEED_MS) {
    const length = Math.max(scale.minLengthM, weightN * scale.metresPerNewton);
    const flow = vec3Scale(velocityBody, -length / airspeed);
    arrows.push({
      id: 'airflow',
      label: AIRFLOW_STYLE.label,
      color: AIRFLOW_STYLE.color,
      originBody: vec3Scale(flow, -1),
      vectorBody: flow,
      magnitudeN: 0,
    });
  }
  return arrows;
}

/** What key V shows: nothing, the main arrows (weight, total, airflow; and the moments), or every source too. */
export type VectorMode = 'off' | 'main' | 'all';

export function nextVectorMode(mode: VectorMode): VectorMode {
  return mode === 'off' ? 'main' : mode === 'main' ? 'all' : 'off';
}

const MAIN_IDS: ReadonlySet<string> = new Set(['weight', 'total', 'airflow']);
/** A source's arrow is drawn from this share of the weight; smaller ones stay in the table. */
const SOURCE_SHARE = 0.03;

export function shownArrows(
  arrows: readonly LoadArrow[],
  mode: VectorMode,
  weightN: number,
): LoadArrow[] {
  if (mode === 'off') {
    return [];
  }
  return arrows.filter(
    (a) => MAIN_IDS.has(a.id) || (mode === 'all' && a.magnitudeN >= SOURCE_SHARE * weightN),
  );
}

export interface MomentArc {
  readonly axis: 'roll' | 'pitch' | 'yaw';
  readonly label: string;
  readonly color: string;
  /** Pilot axes, N·m: roll right wing down, pitch nose up, yaw nose right positive. */
  readonly valueNm: number;
  /** Unit body axis the arc turns about counter-clockwise (right-hand rule on the moment). */
  readonly axisBody: Vec3;
  /** Angle the arc sweeps, rad: grows with the square root of the moment, at most 300°. */
  readonly sweepRad: number;
}

const MAX_SWEEP_RAD = (300 * Math.PI) / 180;
/** Smallest moment worth an arc, N·m. */
const MIN_MOMENT_NM = 1;

const AXES = [
  // body: x right, y up, z aft; roll right is −z, pitch up +x, yaw right −y
  { axis: 'roll', label: 'Roll', color: '#f06292', key: 'z', pilot: -1 },
  { axis: 'pitch', label: 'Pitch', color: '#ba68c8', key: 'x', pilot: 1 },
  { axis: 'yaw', label: 'Yaw', color: '#7986cb', key: 'y', pilot: -1 },
] as const;

/** The total moment about the centre of mass (body frame), one arc per axis that carries any. */
export function momentArcs(torqueBodyNm: Vec3, o: { readonly referenceNm: number }): MomentArc[] {
  return AXES.flatMap((a) => {
    const t = torqueBodyNm[a.key];
    if (Math.abs(t) < MIN_MOMENT_NM) {
      return [];
    }
    const unit = { x: 0, y: 0, z: 0, [a.key]: Math.sign(t) };
    return [
      {
        axis: a.axis,
        label: a.label,
        color: a.color,
        valueNm: a.pilot * t,
        axisBody: unit,
        sweepRad: MAX_SWEEP_RAD * Math.min(1, Math.sqrt(Math.abs(t) / o.referenceNm)),
      },
    ];
  });
}
