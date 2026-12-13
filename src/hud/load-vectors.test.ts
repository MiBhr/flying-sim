import { QUAT_IDENTITY, quatFromAxisAngle, type Vec3 } from '@usf/core';
import { describe, expect, it } from 'vitest';
import type { LoadSource } from '../flight/state.js';
import {
  type LoadArrow,
  loadArrows,
  momentArcs,
  nextVectorMode,
  shownArrows,
} from './load-vectors.js';

const W = 8000;
const SCALE = { metresPerNewton: 2 / W, minLengthM: 0.3, maxOffsetM: 10 };
const src = (id: string, forceBodyN: Vec3, torqueBodyNm: Vec3 = { x: 0, y: 0, z: 0 }) =>
  ({ id, forceBodyN, torqueBodyNm }) as LoadSource;
const at = (arrows: readonly LoadArrow[], id: string) => {
  const a = arrows.find((x) => x.id === id);
  if (a === undefined) {
    throw new Error(`no arrow ${id}`);
  }
  return a;
};
const still = { x: 0, y: 0, z: 0 };

describe('loadArrows', () => {
  it('a force is drawn on its line of action: tail down-force 5 m behind the centre of mass', () => {
    // 2000 N down at z = +5 (aft): moment r × F = (0,0,5) × (0,-2000,0) = (10000, 0, 0)
    const tail = src('stab_h', { x: 0, y: -2000, z: 0 }, { x: 10000, y: 0, z: 0 });
    const a = at(loadArrows([tail], W, QUAT_IDENTITY, still, SCALE), 'stab_h');
    expect(a.originBody.z).toBeCloseTo(5, 9);
    expect(a.originBody.y).toBeCloseTo(0, 9);
    expect(a.vectorBody.y).toBeCloseTo(-2000 * SCALE.metresPerNewton, 9);
    expect(a.label).toBe('Tailplane');
  });

  it('a moment along the force (propeller torque about the thrust line) does not move the arrow', () => {
    const engine = src('engine_1', { x: 0, y: 0, z: -2000 }, { x: 0, y: 0, z: 900 });
    const a = at(loadArrows([engine], W, QUAT_IDENTITY, still, SCALE), 'engine_1');
    expect(a.originBody).toEqual({ x: 0, y: 0, z: 0 });
    expect(a.label).toBe('Engine 1');
  });

  it('with an anchor (the propeller hub) the arrow moves along its line of action to it', () => {
    const engine = src('engine_1', { x: 0, y: 0, z: -2000 }, { x: 0, y: 0, z: 900 });
    const anchors = { engine_1: { x: 0, y: 0.1, z: -2.5 } };
    const a = at(loadArrows([engine], W, QUAT_IDENTITY, still, { ...SCALE, anchors }), 'engine_1');
    // the line of action stays through the centre of mass; only its point moves forward
    expect(a.originBody.x).toBeCloseTo(0, 9);
    expect(a.originBody.y).toBeCloseTo(0, 9);
    expect(a.originBody.z).toBeCloseTo(-2.5, 9);
  });

  it('a line of action farther than maxOffsetM away is drawn at the centre of mass', () => {
    const fuselage = src('body', { x: 0, y: 1, z: 0 }, { x: 0, y: 0, z: 500 });
    const a = at(loadArrows([fuselage], W, QUAT_IDENTITY, still, SCALE), 'body');
    expect(a.originBody).toEqual({ x: 0, y: 0, z: 0 });
  });

  it('a small force still gets an arrow of the minimum length, in its own direction', () => {
    const a = at(
      loadArrows([src('body', { x: 0, y: 0, z: 10 })], W, QUAT_IDENTITY, still, SCALE),
      'body',
    );
    expect(a.vectorBody.z).toBeCloseTo(0.3, 9);
  });

  it('a force under 1 N gets no arrow', () => {
    expect(
      loadArrows([src('body', { x: 0, y: 0, z: 0.5 })], W, QUAT_IDENTITY, still, SCALE).map(
        (a) => a.id,
      ),
    ).not.toContain('body');
  });

  it('weight at the centre of mass, straight down in the world whatever the attitude', () => {
    const banked = quatFromAxisAngle({ x: 0, y: 0, z: 1 }, Math.PI / 2);
    const a = at(loadArrows([], W, banked, still, SCALE), 'weight');
    expect(a.originBody).toEqual({ x: 0, y: 0, z: 0 });
    // body x points up in the world after a 90° roll to the left: weight is along −x
    expect(a.vectorBody.x).toBeCloseTo(-2, 9);
    expect(a.vectorBody.y).toBeCloseTo(0, 9);
  });

  it('total: the sum of every force and the weight, at the centre of mass', () => {
    const lift = src('wing', { x: 0, y: 10000, z: 0 });
    const a = at(loadArrows([lift], W, QUAT_IDENTITY, still, SCALE), 'total');
    expect(a.vectorBody.y).toBeCloseTo(2000 * SCALE.metresPerNewton, 9);
  });

  it('no total arrow in balance (under 2 % of the weight)', () => {
    const lift = src('wing', { x: 0, y: W + 100, z: 0 });
    const ids = loadArrows([lift], W, QUAT_IDENTITY, still, SCALE).map((a) => a.id);
    expect(ids).not.toContain('total');
  });

  it('airflow: towards the centre of mass against the motion, a fixed length', () => {
    const climbing = { x: 0, y: 0, z: -50 };
    const a = at(loadArrows([], W, QUAT_IDENTITY, climbing, SCALE), 'airflow');
    expect(a.vectorBody.z).toBeGreaterThan(0);
    // ends at the centre of mass
    expect(a.originBody.z + a.vectorBody.z).toBeCloseTo(0, 9);
  });
});

describe('momentArcs', () => {
  const REF = { referenceNm: 10_000 };
  it('one arc per axis with a moment, in pilot axes: roll right, pitch up, yaw right', () => {
    // body torque: +x nose up, −z right wing down, −y nose right
    const arcs = momentArcs({ x: 2000, y: -3000, z: -1000 }, REF);
    expect(arcs.map((a) => [a.axis, Math.sign(a.valueNm)])).toEqual([
      ['roll', 1],
      ['pitch', 1],
      ['yaw', 1],
    ]);
  });

  it('the sweep grows with the moment and is capped at 300°', () => {
    const [small] = momentArcs({ x: 1000, y: 0, z: 0 }, REF);
    const [big] = momentArcs({ x: 1e9, y: 0, z: 0 }, REF);
    expect(small?.sweepRad).toBeGreaterThan(0);
    expect(big?.sweepRad).toBeCloseTo((300 * Math.PI) / 180, 9);
  });

  it('no arc for a moment under 1 N·m', () => {
    expect(momentArcs({ x: 0.5, y: 0, z: 0 }, REF)).toEqual([]);
  });
});

describe('vector modes (key V)', () => {
  it('V cycles: off → main → all → off', () => {
    expect(nextVectorMode('off')).toBe('main');
    expect(nextVectorMode('main')).toBe('all');
    expect(nextVectorMode('all')).toBe('off');
  });

  const arrows = loadArrows(
    [
      src('wing', { x: 0, y: 8000, z: 0 }),
      src('stab_h', { x: 0, y: -400, z: 0 }),
      src('stab_v', { x: 30, y: 0, z: 0 }),
      src('engine_1', { x: 0, y: 0, z: -1200 }),
    ],
    W,
    QUAT_IDENTITY,
    { x: 0, y: 0, z: -40 },
    SCALE,
  );

  it('main: only the weight, the total and the airflow', () => {
    const ids = shownArrows(arrows, 'main', W).map((a) => a.id);
    expect(ids.sort()).toEqual(['airflow', 'total', 'weight']);
  });

  it('all: every source from 3 % of the weight, plus the weight, the total and the airflow', () => {
    const ids = shownArrows(arrows, 'all', W).map((a) => a.id);
    expect(ids).toContain('wing');
    expect(ids).toContain('stab_h'); // 400 N = 5 %
    expect(ids).toContain('engine_1');
    expect(ids).not.toContain('stab_v'); // 30 N: in the table only
    expect(ids).toContain('weight');
    expect(ids).toContain('airflow');
  });

  it('off: nothing', () => {
    expect(shownArrows(arrows, 'off', W)).toEqual([]);
  });
});
