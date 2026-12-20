// The far tree of each kind (src/tree-lod.ts; the near trees are src/tree-models.ts): a low-poly
// mesh coloured per vertex, to be instanced.

import {
  BufferAttribute,
  BufferGeometry,
  Color,
  ConeGeometry,
  CylinderGeometry,
  IcosahedronGeometry,
  Vector3,
} from 'three';
import type { TreeKind } from './trees.js';

const TRUNK_COLOUR = '#5b4532';
const FOLIAGE_COLOUR: Readonly<Record<TreeKind, string>> = {
  broadleaf: '#4c7331',
  conifer: '#2f5530',
};

/** Parts of a far tree: positions, normals and colours, non-indexed. */
class FarTree {
  readonly positions: number[] = [];
  readonly normals: number[] = [];
  readonly colours: number[] = [];

  /** Appends `g` in `colour`, darkened by `shade(y)` (y: the vertex's height in `g`'s frame). */
  add(g: BufferGeometry, colour: string, shade: (p: Vector3) => number): void {
    const c = new Color(colour);
    const flat = g.index === null ? g : g.toNonIndexed();
    const p = flat.getAttribute('position');
    const n = flat.getAttribute('normal');
    const v = new Vector3();
    for (let i = 0; i < p.count; i++) {
      v.set(p.getX(i), p.getY(i), p.getZ(i));
      this.positions.push(v.x, v.y, v.z);
      this.normals.push(n.getX(i), n.getY(i), n.getZ(i));
      const s = shade(v);
      this.colours.push(c.r * s, c.g * s, c.b * s);
    }
    g.dispose();
    flat.dispose();
  }

  geometry(): BufferGeometry {
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(new Float32Array(this.positions), 3));
    g.setAttribute('normal', new BufferAttribute(new Float32Array(this.normals), 3));
    g.setAttribute('color', new BufferAttribute(new Float32Array(this.colours), 3));
    return g;
  }
}

/**
 * A lumpy round crown: an icosphere pushed in here and there, its normals smooth and bent out of
 * the centre (and a little up), so it lights as a volume of foliage, not as facets.
 */
function lumpyCrown(detail: number): BufferGeometry {
  const g = new IcosahedronGeometry(1, detail);
  const p = g.getAttribute('position');
  const n = g.getAttribute('normal');
  const d = new Vector3();
  for (let i = 0; i < p.count; i++) {
    d.set(p.getX(i), p.getY(i), p.getZ(i)).normalize();
    // a function of the direction alone, so the shared corners of faces move together
    const lump = Math.sin(5.1 * d.x + 1.3) * Math.sin(4.3 * d.y + 0.7) * Math.sin(4.7 * d.z + 2.1);
    const r = 0.9 + 0.1 * lump;
    p.setXYZ(i, d.x * r, d.y * r, d.z * r);
    const bentUp = d
      .clone()
      .add(new Vector3(0, 0.35, 0))
      .normalize();
    n.setXYZ(i, bentUp.x, bentUp.y, bentUp.z);
  }
  return g;
}

/**
 * The far tree (src/tree-lod.ts; near ones are src/tree-models.ts): unit height and unit crown
 * diameter standing on the origin (an instance scales it by its crown in x and z and its height in
 * y). A broadleaf has a lumpy round crown on a short trunk, a conifer two stacked cones. Smooth
 * shaded and coloured per vertex, the crown darker underneath. `distant`: the same shape in a quarter
 * of the triangles, for trees a few pixels high.
 */
export function unitTreeGeometry(kind: TreeKind, distant = false): BufferGeometry {
  const t = new FarTree();
  const trunk = (): number => 1;
  if (kind === 'broadleaf') {
    t.add(
      new CylinderGeometry(0.06, 0.08, 0.4, distant ? 3 : 5, 1, true).translate(0, 0.2, 0),
      TRUNK_COLOUR,
      trunk,
    );
    t.add(
      lumpyCrown(distant ? 0 : 1)
        .scale(0.5, 0.36, 0.5)
        .translate(0, 0.64, 0),
      FOLIAGE_COLOUR.broadleaf,
      (p) => 0.55 + 0.45 * Math.min(1, Math.max(0, (p.y - 0.28) / 0.72)),
    );
  } else {
    t.add(
      new CylinderGeometry(0.05, 0.07, 0.2, distant ? 3 : 5, 1, true).translate(0, 0.1, 0),
      TRUNK_COLOUR,
      trunk,
    );
    const needles = (p: Vector3): number =>
      0.6 + 0.4 * Math.min(1, Math.max(0, (p.y - 0.15) / 0.85));
    t.add(
      new ConeGeometry(0.5, 0.6, distant ? 4 : 8, 1, distant).translate(0, 0.45, 0),
      FOLIAGE_COLOUR.conifer,
      needles,
    );
    t.add(
      new ConeGeometry(0.36, 0.5, distant ? 4 : 8, 1, distant).translate(0, 0.75, 0),
      FOLIAGE_COLOUR.conifer,
      needles,
    );
  }
  const g = t.geometry();
  // exactly unit size, standing on y = 0 (the normals follow the scaling)
  g.computeBoundingBox();
  const box = g.boundingBox;
  if (box !== null) {
    const size = box.getSize(new Vector3());
    g.translate(-(box.min.x + box.max.x) / 2, -box.min.y, -(box.min.z + box.max.z) / 2);
    g.scale(1 / size.x, 1 / size.y, 1 / size.z);
  }
  return g;
}
