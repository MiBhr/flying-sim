import { Group, Mesh, MeshBasicMaterial, MeshStandardMaterial, Texture } from 'three';
import { describe, expect, it } from 'vitest';
import { ANISOTROPY, setCraftFiltering } from './texture-filtering.js';

describe('setCraftFiltering', () => {
  it('filters every texture once, also in a list of materials', () => {
    const skin = new Texture();
    const relief = new Texture();
    const marks = new Texture();
    const root = new Group();
    root.add(
      new Mesh(undefined, new MeshStandardMaterial({ map: skin, normalMap: relief })),
      new Mesh(undefined, [new MeshStandardMaterial({ map: marks }), new MeshBasicMaterial()]),
    );
    setCraftFiltering(root);
    expect([skin, relief, marks].map((t) => t.anisotropy)).toEqual(Array(3).fill(ANISOTROPY));
    const { version } = skin;
    setCraftFiltering(root);
    expect(skin.version).toBe(version); // not sent to the GPU again
  });
});
