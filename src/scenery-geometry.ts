// Low-poly meshes for the scenery (src/scenery.ts): every building in one geometry, flat-shaded and
// coloured per vertex (no textures), so all the buildings are one draw call; and the far tree of
// each kind to be instanced (src/tree-lod.ts; the near trees are src/tree-models.ts).

import {
  BufferAttribute,
  BufferGeometry,
  Color,
  ConeGeometry,
  CylinderGeometry,
  IcosahedronGeometry,
  Vector3,
} from 'three';
import { type Airfield, toWorld } from './airfields.js';
import { BUILDING_TYPES, type BuildingType, OPENING_COLOUR } from './buildings.js';
import type { TreeKind } from './scenery.js';

type V = readonly [number, number, number];

/** Triangles with a colour each, wound to face away from a point inside the solid. */
class Mesher {
  readonly positions: number[] = [];
  readonly colours: number[] = [];

  tri(a: V, b: V, c: V, inside: V, colour: Color): void {
    const ab = new Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
    const ac = new Vector3(c[0] - a[0], c[1] - a[1], c[2] - a[2]);
    const out = new Vector3(a[0] - inside[0], a[1] - inside[1], a[2] - inside[2]);
    const [p, q] = ab.cross(ac).dot(out) >= 0 ? [b, c] : [c, b];
    this.positions.push(...a, ...p, ...q);
    for (let k = 0; k < 3; k++) {
      this.colours.push(colour.r, colour.g, colour.b);
    }
  }

  /** a, b, c, d in order round the quad. */
  quad(a: V, b: V, c: V, d: V, inside: V, colour: Color): void {
    this.tri(a, b, c, inside, colour);
    this.tri(a, c, d, inside, colour);
  }

  /** The sides and top of a box (the bottom stands on the ground). */
  box(x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, colour: Color): void {
    const c: V = [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2];
    this.quad([x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], c, colour);
    this.quad([x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], c, colour);
    this.quad([x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], c, colour);
    this.quad([x1, y0, z0], [x1, y0, z1], [x1, y1, z1], [x1, y1, z0], c, colour);
    this.quad([x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1], c, colour);
  }

  geometry(): BufferGeometry {
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(new Float32Array(this.positions), 3));
    g.setAttribute('color', new BufferAttribute(new Float32Array(this.colours), 3));
    g.computeVertexNormals(); // non-indexed: one normal per face, flat shading
    return g;
  }
}

/**
 * A pitched roof over x ∈ [x0, x1], z ∈ [z0, z1] from `eaves` to `ridge`; the ridge runs along x
 * (`along: 'x'`) or z. The gable ends take the wall colour.
 */
function gableRoof(
  m: Mesher,
  [x0, x1, z0, z1]: readonly [number, number, number, number],
  eaves: number,
  ridge: number,
  along: 'x' | 'z',
  wall: Color,
  roof: Color,
): void {
  const inside: V = [(x0 + x1) / 2, eaves, (z0 + z1) / 2];
  if (along === 'x') {
    const zm = (z0 + z1) / 2;
    m.quad([x0, eaves, z0], [x1, eaves, z0], [x1, ridge, zm], [x0, ridge, zm], inside, roof);
    m.quad([x0, eaves, z1], [x1, eaves, z1], [x1, ridge, zm], [x0, ridge, zm], inside, roof);
    m.tri([x0, eaves, z0], [x0, eaves, z1], [x0, ridge, zm], inside, wall);
    m.tri([x1, eaves, z0], [x1, eaves, z1], [x1, ridge, zm], inside, wall);
  } else {
    const xm = (x0 + x1) / 2;
    m.quad([x0, eaves, z0], [x0, eaves, z1], [xm, ridge, z1], [xm, ridge, z0], inside, roof);
    m.quad([x1, eaves, z0], [x1, eaves, z1], [xm, ridge, z1], [xm, ridge, z0], inside, roof);
    m.tri([x0, eaves, z0], [x1, eaves, z0], [xm, ridge, z0], inside, wall);
    m.tri([x0, eaves, z1], [x1, eaves, z1], [xm, ridge, z1], inside, wall);
  }
}

const ARCH_SEGMENTS = 10;

/** A curved roof (half an ellipse across z) along x, with walled ends. */
function archRoof(
  m: Mesher,
  [x0, x1, z0, z1]: readonly [number, number, number, number],
  eaves: number,
  top: number,
  wall: Color,
  roof: Color,
): void {
  const zm = (z0 + z1) / 2;
  const half = (z1 - z0) / 2;
  const inside: V = [(x0 + x1) / 2, eaves, zm];
  const point = (i: number): [number, number] => {
    const a = (Math.PI * i) / ARCH_SEGMENTS;
    return [zm - half * Math.cos(a), eaves + (top - eaves) * Math.sin(a)];
  };
  for (let i = 0; i < ARCH_SEGMENTS; i++) {
    const [za, ya] = point(i);
    const [zb, yb] = point(i + 1);
    m.quad([x0, ya, za], [x1, ya, za], [x1, yb, zb], [x0, yb, zb], inside, roof);
    for (const x of [x0, x1]) {
      m.tri([x, eaves, zm], [x, ya, za], [x, yb, zb], inside, wall);
    }
  }
}

/** A dark rectangle just in front of the wall at x = `x` (facing +X), centred on z = 0. */
function opening(m: Mesher, x: number, widthM: number, y0: number, y1: number): void {
  const c = new Color(OPENING_COLOUR);
  const w = widthM / 2;
  const front = x + 0.05;
  m.quad([front, y0, -w], [front, y0, w], [front, y1, w], [front, y1, -w], [x - 1, y0, 0], c);
}

const SOCK_SEGMENTS = 8;

/**
 * A mast to the eaves with a windsock hanging from its top, limp (the simulated air is calm),
 * drooping toward +X; it stays within the footprint.
 */
function windsock(m: Mesher, t: BuildingType): void {
  const mast = new Color(t.wallColour);
  const sock = new Color(t.roofColour);
  m.box(-0.08, 0.08, 0, t.eavesM, -0.08, 0.08, mast);
  // the mouth on a short arm, the axis drooping 70° below the horizontal
  const mouthR = 0.3;
  const tipR = 0.08;
  const lengthM = 2;
  const mouth: V = [0.2, t.eavesM - mouthR - 0.05, 0];
  const droop = (70 * Math.PI) / 180;
  const axis: V = [Math.cos(droop), -Math.sin(droop), 0];
  // two unit vectors across the axis
  const u: V = [Math.sin(droop), Math.cos(droop), 0];
  const v: V = [0, 0, 1];
  const ring = (centre: V, r: number, i: number): V => {
    const a = (2 * Math.PI * i) / SOCK_SEGMENTS;
    const cu = r * Math.cos(a);
    const cv = r * Math.sin(a);
    return [
      centre[0] + cu * u[0] + cv * v[0],
      centre[1] + cu * u[1] + cv * v[1],
      centre[2] + cu * u[2] + cv * v[2],
    ];
  };
  const tip: V = [
    mouth[0] + lengthM * axis[0],
    mouth[1] + lengthM * axis[1],
    mouth[2] + lengthM * axis[2],
  ];
  const inside: V = [(mouth[0] + tip[0]) / 2, (mouth[1] + tip[1]) / 2, (mouth[2] + tip[2]) / 2];
  for (let i = 0; i < SOCK_SEGMENTS; i++) {
    m.quad(
      ring(mouth, mouthR, i),
      ring(tip, tipR, i),
      ring(tip, tipR, i + 1),
      ring(mouth, mouthR, i + 1),
      inside,
      sock,
    );
  }
}

/** One building in its own frame: footprint centred on the origin, the front facing +X. */
function buildingLocal(m: Mesher, t: BuildingType): void {
  if (t.roof === 'windsock') {
    windsock(m, t);
    return;
  }
  const wall = new Color(t.wallColour);
  const roof = new Color(t.roofColour);
  const dx = t.depthM / 2;
  const wz = t.widthM / 2;
  const rect = [-dx, dx, -wz, wz] as const;
  m.box(-dx, dx, 0, t.eavesM, -wz, wz, wall);
  switch (t.roof) {
    case 'gable_end':
      gableRoof(m, rect, t.eavesM, t.ridgeM, 'x', wall, roof);
      break;
    case 'gable_side':
      gableRoof(m, rect, t.eavesM, t.ridgeM, 'z', wall, roof);
      break;
    case 'arch':
      archRoof(m, rect, t.eavesM, t.ridgeM, wall, roof);
      break;
    case 'lookout': {
      // the lookout room on the roof: walls, a glazed band round it, a pitched roof
      const inset = 0.8;
      const roomTop = t.eavesM + 2.2;
      const rx = dx - inset;
      const rz = wz - inset;
      m.box(-rx, rx, t.eavesM, roomTop, -rz, rz, wall);
      const glass = new Color(OPENING_COLOUR);
      const g0 = t.eavesM + 0.8;
      const g1 = roomTop - 0.3;
      const o = 0.03;
      const c: V = [0, g0, 0];
      m.quad([rx + o, g0, -rz], [rx + o, g0, rz], [rx + o, g1, rz], [rx + o, g1, -rz], c, glass);
      m.quad(
        [-rx - o, g0, -rz],
        [-rx - o, g0, rz],
        [-rx - o, g1, rz],
        [-rx - o, g1, -rz],
        c,
        glass,
      );
      m.quad([-rx, g0, rz + o], [rx, g0, rz + o], [rx, g1, rz + o], [-rx, g1, rz + o], c, glass);
      m.quad(
        [-rx, g0, -rz - o],
        [rx, g0, -rz - o],
        [rx, g1, -rz - o],
        [-rx, g1, -rz - o],
        c,
        glass,
      );
      const eave = 0.3;
      gableRoof(
        m,
        [-rx - eave, rx + eave, -rz - eave, rz + eave],
        roomTop,
        t.ridgeM,
        'z',
        wall,
        roof,
      );
      break;
    }
  }
  if (t.door !== undefined) {
    opening(m, dx, t.widthM * t.door.widthFrac, 0, t.eavesM * t.door.heightFrac);
  }
}

/** Every building of the airfields in one geometry, in world coordinates on the ground plane. */
export function buildingsGeometry(airfields: readonly Airfield[]): BufferGeometry {
  const m = new Mesher();
  for (const a of airfields) {
    for (const b of a.buildings) {
      const local = new Mesher();
      buildingLocal(local, BUILDING_TYPES[b.kind]);
      // facing −X: half a turn about the vertical; then into the world (turns keep the winding)
      const p = local.positions;
      for (let i = 0; i < p.length; i += 3) {
        const w = toWorld(
          a,
          b.centerX + b.facing * (p[i] ?? 0),
          b.centerZ + b.facing * (p[i + 2] ?? 0),
        );
        m.positions.push(w.x, p[i + 1] ?? 0, w.z);
      }
      m.colours.push(...local.colours);
    }
  }
  return m.geometry();
}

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
function lumpyCrown(): BufferGeometry {
  const g = new IcosahedronGeometry(1, 1);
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
 * shaded and coloured per vertex, the crown darker underneath.
 */
export function unitTreeGeometry(kind: TreeKind): BufferGeometry {
  const t = new FarTree();
  const trunk = (): number => 1;
  if (kind === 'broadleaf') {
    t.add(
      new CylinderGeometry(0.06, 0.08, 0.4, 5, 1, true).translate(0, 0.2, 0),
      TRUNK_COLOUR,
      trunk,
    );
    t.add(
      lumpyCrown().scale(0.5, 0.36, 0.5).translate(0, 0.64, 0),
      FOLIAGE_COLOUR.broadleaf,
      (p) => 0.55 + 0.45 * Math.min(1, Math.max(0, (p.y - 0.28) / 0.72)),
    );
  } else {
    t.add(
      new CylinderGeometry(0.05, 0.07, 0.2, 5, 1, true).translate(0, 0.1, 0),
      TRUNK_COLOUR,
      trunk,
    );
    const needles = (p: Vector3): number =>
      0.6 + 0.4 * Math.min(1, Math.max(0, (p.y - 0.15) / 0.85));
    t.add(new ConeGeometry(0.5, 0.6, 8).translate(0, 0.45, 0), FOLIAGE_COLOUR.conifer, needles);
    t.add(new ConeGeometry(0.36, 0.5, 8).translate(0, 0.75, 0), FOLIAGE_COLOUR.conifer, needles);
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
