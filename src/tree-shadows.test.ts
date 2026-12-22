import { ShaderMaterial, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { castOf, createTreeShadows, shadowBoxOnGround } from './tree-shadows.js';
import type { Tree } from './trees.js';

const sunAt = (altitudeDeg: number) => {
  const a = (altitudeDeg * Math.PI) / 180;
  return { x: Math.cos(a), y: Math.sin(a), z: 0 };
};
const tree = (x: number, z: number): Tree => ({
  kind: 'broadleaf',
  x,
  y: 0.1 * x,
  z,
  heightM: 12,
  crownM: 8,
  yawRad: 0,
  shade: 0.5,
});

describe('castOf', () => {
  it('points away from the Sun, as long as the height at 45°, bounded near the horizon', () => {
    expect(castOf(sunAt(45)).x).toBeCloseTo(-1);
    expect(castOf(sunAt(45)).z).toBe(1);
    expect(castOf(sunAt(2)).x).toBeCloseTo(-3.5);
    expect(castOf(sunAt(90)).x).toBeCloseTo(0);
  });
  it('fades out with the Sun', () => {
    expect(castOf(sunAt(5)).z).toBeCloseTo(0.5);
    expect(castOf(sunAt(-1))).toEqual(new Vector3());
  });
});

describe('shadowBoxOnGround', () => {
  it('lies down-Sun of a flying aircraft, and is gone past the reach of the shadow map', () => {
    const box = shadowBoxOnGround({ x: 0, y: 110, z: 0 }, 10, sunAt(45), 40, 1000);
    expect(box.x).toBeCloseTo(-100);
    expect(box.w).toBeCloseTo(38);
    expect(shadowBoxOnGround({ x: 0, y: 2000, z: 0 }, 0, sunAt(45), 40, 1000).w).toBe(0);
  });
});

it('one instance per tree, on the slope of the ground, all inside the bounds', () => {
  const trees = [tree(0, 0), tree(300, 40)];
  const mesh = createTreeShadows(trees, (x) => 0.1 * x, new ShaderMaterial());
  expect(mesh.geometry.instanceCount).toBe(2);
  const slope = mesh.geometry.getAttribute('slope');
  expect(slope.getX(1)).toBeCloseTo(0.1);
  expect(slope.getY(1)).toBeCloseTo(0);
  for (const t of trees) {
    const d = mesh.geometry.boundingSphere?.distanceToPoint(new Vector3(t.x, t.y, t.z));
    expect(d).toBeLessThan(-40);
  }
});
