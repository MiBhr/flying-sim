import { Group, Mesh, MeshStandardMaterial, SphereGeometry } from 'three';
import { expect, it } from 'vitest';
import { MIN_CASTER_RADIUS_M, setCraftShadows } from './shadows.js';

it('everything takes the shadow; glass and tiny fittings cast none', () => {
  const paint = new MeshStandardMaterial();
  const glass = new MeshStandardMaterial({ transparent: true });
  const wing = new Mesh(new SphereGeometry(3), paint);
  const canopy = new Mesh(new SphereGeometry(1), glass);
  const knob = new Mesh(new SphereGeometry(MIN_CASTER_RADIUS_M / 2), paint);
  const root = new Group().add(wing, new Group().add(canopy, knob));
  setCraftShadows(root);
  expect([wing, canopy, knob].map((m) => m.castShadow)).toEqual([true, false, false]);
  expect([wing, canopy, knob].map((m) => m.receiveShadow)).toEqual([true, true, true]);
});
