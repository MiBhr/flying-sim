// Near trees (src/scenery-renderer.tsx draws them within a few hundred metres of the camera): the
// look of the trees in sailtakk (sibling project: archetypes baked from ez-tree, leaf cards with an
// alpha-tested texture, bent normals, instanced per archetype), grown here in code instead, so the
// repository ships no third-party meshes or images and needs no new dependency.
//
// Each archetype is a tree of unit height and unit crown diameter standing on the origin, like
// unitTreeGeometry (src/scenery-geometry.ts), so an instance scales it by its crown in x and z and
// its height in y, and its crown sits where the obstacle shapes (src/flight/obstacles/
// from-scenery.ts) expect it. Two parts, each one geometry:
//   bark   — trunk and limbs, tapered tubes coloured per vertex;
//   leaves — cards (quads) through the crown, textured with leafTexture(kind): a cluster of leaves
//            for a broadleaf, a needle bough for a conifer. Their normals are bent out of the
//            crown's centre (the usual foliage trick: with the cards' own normals a crown lights as
//            a speckle of random facets, not as a volume), and their vertex colour darkens the
//            inside and the underside of the crown (a cheap ambient occlusion).
// Deterministic: an archetype is grown from a fixed seed.

import { createRandom, type Random } from '@usf/core';
import { BufferAttribute, BufferGeometry, Color, Vector3 } from 'three';
import type { Tree, TreeKind } from './scenery.js';

/** How many archetypes each kind has; a tree's own is `treeVariant(tree)`. */
export const TREE_VARIANTS: Readonly<Record<TreeKind, number>> = { broadleaf: 3, conifer: 2 };

/** The archetype of `tree`, from a hash of its position (stable, and no rows of twins). */
export function treeVariant(tree: Tree): number {
  let h = Math.imul(
    Math.round(tree.x * 10) ^ Math.imul(Math.round(tree.z * 10), 0x9e3779b1),
    0x85ebca6b,
  );
  h ^= h >>> 13;
  h = Math.imul(h, 0xc2b2ae35);
  h ^= h >>> 16;
  return (h >>> 0) % TREE_VARIANTS[tree.kind];
}

type V3 = readonly [number, number, number];

/** Indexed triangles with a normal, uv and colour per vertex. */
export class TreeMesher {
  private readonly positions: number[] = [];
  private readonly normals: number[] = [];
  private readonly uvs: number[] = [];
  private readonly colours: number[] = [];
  private readonly indices: number[] = [];

  vertex(p: Vector3, n: Vector3, u: number, v: number, colour: Color): number {
    this.positions.push(p.x, p.y, p.z);
    this.normals.push(n.x, n.y, n.z);
    this.uvs.push(u, v);
    this.colours.push(colour.r, colour.g, colour.b);
    return this.positions.length / 3 - 1;
  }

  tri(a: number, b: number, c: number): void {
    this.indices.push(a, b, c);
  }

  quad(a: number, b: number, c: number, d: number): void {
    this.tri(a, b, c);
    this.tri(a, c, d);
  }

  geometry(): BufferGeometry {
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(new Float32Array(this.positions), 3));
    g.setAttribute('normal', new BufferAttribute(new Float32Array(this.normals), 3));
    g.setAttribute('uv', new BufferAttribute(new Float32Array(this.uvs), 2));
    g.setAttribute('color', new BufferAttribute(new Float32Array(this.colours), 3));
    g.setIndex(this.indices);
    return g;
  }
}

/** Two unit vectors across `axis` (unit), and each other. */
function across(axis: Vector3): [Vector3, Vector3] {
  const helper = Math.abs(axis.y) < 0.9 ? new Vector3(0, 1, 0) : new Vector3(1, 0, 0);
  const u = new Vector3().crossVectors(axis, helper).normalize();
  const w = new Vector3().crossVectors(axis, u).normalize();
  return [u, w];
}

/**
 * A tapered tube along `points`, radius from `r0` to `r1`, `sides` round, closed at the tip.
 * Normals point out of the axis.
 */
function tube(
  m: TreeMesher,
  points: readonly Vector3[],
  r0: number,
  r1: number,
  sides: number,
  colour: Color,
  rng: Random,
): void {
  const rings: number[][] = [];
  points.forEach((p, i) => {
    const next = points[Math.min(i + 1, points.length - 1)] ?? p;
    const prev = points[Math.max(i - 1, 0)] ?? p;
    const axis = new Vector3().subVectors(next, prev).normalize();
    const [u, w] = across(axis);
    const r = r0 + ((r1 - r0) * i) / (points.length - 1);
    const shade = colour.clone().multiplyScalar(0.85 + 0.3 * rng.next());
    const ring: number[] = [];
    for (let s = 0; s <= sides; s++) {
      const a = (2 * Math.PI * s) / sides;
      const n = u.clone().multiplyScalar(Math.cos(a)).addScaledVector(w, Math.sin(a));
      ring.push(m.vertex(p.clone().addScaledVector(n, r), n, s / sides, i, shade));
    }
    rings.push(ring);
  });
  for (let i = 0; i + 1 < rings.length; i++) {
    const a = rings[i] ?? [];
    const b = rings[i + 1] ?? [];
    for (let s = 0; s < sides; s++) {
      m.quad(a[s] ?? 0, a[s + 1] ?? 0, b[s + 1] ?? 0, b[s] ?? 0);
    }
  }
}

/** A gently bent line from `a` to `b` in `n` steps, bowed by up to `bow` across. */
function bent(a: Vector3, b: Vector3, n: number, bow: number, rng: Random): Vector3[] {
  const axis = new Vector3().subVectors(b, a);
  const [u, w] = across(axis.clone().normalize());
  const off = u
    .multiplyScalar((rng.next() - 0.5) * 2 * bow)
    .addScaledVector(w, (rng.next() - 0.5) * 2 * bow);
  const out: Vector3[] = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    out.push(
      a
        .clone()
        .addScaledVector(axis, t)
        .addScaledVector(off, Math.sin(Math.PI * t)),
    );
  }
  return out;
}

/** Uniform direction on the unit sphere. */
function direction(rng: Random): Vector3 {
  const y = 2 * rng.next() - 1;
  const a = 2 * Math.PI * rng.next();
  const r = Math.sqrt(1 - y * y);
  return new Vector3(r * Math.cos(a), y, r * Math.sin(a));
}

/** The broadleaf crown (as from-scenery.ts TREE_SHAPE): centre height, half-height, half-width. */
const CROWN = { y: 0.64, ry: 0.36, rxz: 0.5 } as const;

interface Archetype {
  readonly bark: BufferGeometry;
  readonly leaves: BufferGeometry;
}

interface BroadleafLook {
  readonly bark: string;
  readonly limbs: number;
  readonly cards: number;
  /** Leaf tint, multiplied into the texture. */
  readonly tint: string;
}

const BROADLEAF_LOOKS: readonly BroadleafLook[] = [
  { bark: '#5d4a3a', limbs: 6, cards: 70, tint: '#ffffff' }, // oak-like
  { bark: '#6b6155', limbs: 5, cards: 64, tint: '#f0f8e0' }, // ash/lime-like, a lighter green
  { bark: '#b9b4aa', limbs: 7, cards: 60, tint: '#fff8d8' }, // birch: pale bark, yellower leaves
];

function broadleaf(variant: number): Archetype {
  const look = BROADLEAF_LOOKS[variant % BROADLEAF_LOOKS.length] ?? BROADLEAF_LOOKS[0];
  if (look === undefined) {
    throw new Error('broadleaf look');
  }
  const rng = createRandom(7300 + variant);
  const bark = new TreeMesher();
  const barkColour = new Color(look.bark);
  const centre = new Vector3(0, CROWN.y, 0);
  // the trunk, leaning a little, up into the crown
  const lean = new Vector3((rng.next() - 0.5) * 0.04, 0, (rng.next() - 0.5) * 0.04);
  const fork = new Vector3(lean.x, 0.46, lean.z);
  tube(bark, bent(new Vector3(0, 0, 0), fork, 3, 0.015, rng), 0.042, 0.028, 7, barkColour, rng);
  // limbs from the fork out into the crown, each with a side branch
  const at = (a: number, up: number, out: number): Vector3 =>
    new Vector3(
      Math.cos(a) * CROWN.rxz * out,
      CROWN.y + up * CROWN.ry,
      Math.sin(a) * CROWN.rxz * out,
    );
  const a0 = rng.next() * 2 * Math.PI;
  for (let i = 0; i < look.limbs; i++) {
    const a = a0 + (2 * Math.PI * (i + 0.3 * (rng.next() - 0.5))) / look.limbs;
    const from = fork.clone().setY(fork.y - 0.06 * rng.next());
    const tip = at(a, -0.1 + 0.6 * rng.next(), 0.55 + 0.25 * rng.next());
    const limb = bent(from, tip, 3, 0.04, rng);
    tube(bark, limb, 0.022, 0.006, 5, barkColour, rng);
    const mid = limb[2] ?? tip;
    tube(
      bark,
      bent(mid, at(a + (rng.next() - 0.5) * 1.4, 0.2 + 0.5 * rng.next(), 0.65), 2, 0.03, rng),
      0.014,
      0.004,
      4,
      barkColour,
      rng,
    );
  }
  tube(
    bark,
    bent(fork, new Vector3(0, CROWN.y + 0.75 * CROWN.ry, 0), 3, 0.04, rng),
    0.03,
    0.006,
    5,
    barkColour,
    rng,
  );

  // leaf cards through the crown, more of them towards its skin
  const leaves = new TreeMesher();
  const tint = new Color(look.tint);
  for (let i = 0; i < look.cards; i++) {
    const d = direction(rng);
    const depth = 0.35 + 0.55 * Math.sqrt(rng.next());
    const half = 0.13 + 0.06 * rng.next();
    const c = new Vector3(
      d.x * CROWN.rxz * depth,
      CROWN.y + d.y * CROWN.ry * depth,
      d.z * CROWN.rxz * depth,
    );
    // facing partly outward, partly anywhere
    const facing = d.clone().add(direction(rng).multiplyScalar(0.9)).normalize();
    const [u0, w0] = across(facing);
    const spin = 2 * Math.PI * rng.next();
    const u = u0.clone().multiplyScalar(Math.cos(spin)).addScaledVector(w0, Math.sin(spin));
    const w = new Vector3().crossVectors(facing, u);
    const hue = tint.clone().multiplyScalar(0.9 + 0.2 * rng.next());
    const corner = (su: number, sw: number, tu: number, tv: number): number => {
      const p = c
        .clone()
        .addScaledVector(u, su * half)
        .addScaledVector(w, sw * half);
      return leafVertex(leaves, p, centre, tu, tv, hue);
    };
    leaves.quad(corner(-1, -1, 0, 0), corner(1, -1, 1, 0), corner(1, 1, 1, 1), corner(-1, 1, 0, 1));
  }
  return { bark: bark.geometry(), leaves: leaves.geometry() };
}

/**
 * A leaf vertex at `p`: the normal bent out of the crown's `centre` (and a little up, to the sky),
 * the colour darker inside the crown and on its underside.
 */
function leafVertex(
  m: TreeMesher,
  p: Vector3,
  centre: Vector3,
  u: number,
  v: number,
  tint: Color,
): number {
  const out = new Vector3(
    (p.x - centre.x) / CROWN.rxz,
    (p.y - centre.y) / CROWN.ry,
    (p.z - centre.z) / CROWN.rxz,
  );
  const depth = Math.min(1, out.length());
  const n = out
    .clone()
    .normalize()
    .add(new Vector3(0, 0.35, 0))
    .normalize();
  const below = Math.max(0, -out.y);
  const ao = (0.5 + 0.5 * depth) * (1 - 0.25 * below);
  return m.vertex(p, n, u, v, tint.clone().multiplyScalar(ao));
}

const CONIFER_LOOKS = [
  { bark: '#5a4030', tiers: 18, boughs: 8, droopDeg: 22 }, // spruce-like, drooping
  { bark: '#6e4a32', tiers: 15, boughs: 9, droopDeg: 12 }, // fir-like, flatter
] as const;

function conifer(variant: number): Archetype {
  const look = CONIFER_LOOKS[variant % CONIFER_LOOKS.length] ?? CONIFER_LOOKS[0];
  const rng = createRandom(9100 + variant);
  const bark = new TreeMesher();
  tube(
    bark,
    bent(new Vector3(0, 0, 0), new Vector3(0, 0.97, 0), 4, 0.008, rng),
    0.05,
    0.008,
    6,
    new Color(look.bark),
    rng,
  );
  const leaves = new TreeMesher();
  const bottom = 0.15;
  const top = 0.99;
  // the crown's radius at height y: a cone, slightly convex
  const radius = (y: number): number => 0.03 + 0.47 * ((top - y) / (top - bottom)) ** 0.9;
  for (let k = 0; k < look.tiers; k++) {
    const y = bottom + ((top - 0.06 - bottom) * (k + 0.5 * rng.next())) / look.tiers;
    const r = radius(y);
    const a0 = (k * 0.618 + rng.next() * 0.2) * 2 * Math.PI;
    const low = 1 - k / look.tiers;
    for (let b = 0; b < look.boughs; b++) {
      const a = a0 + (2 * Math.PI * (b + 0.4 * (rng.next() - 0.5))) / look.boughs;
      const len = r * (0.85 + 0.2 * rng.next());
      const droop = ((look.droopDeg + 12 * low * rng.next()) * Math.PI) / 180;
      const out = new Vector3(Math.cos(a), 0, Math.sin(a));
      const side = new Vector3(-Math.sin(a), 0, Math.cos(a));
      const base = new Vector3(0, y + 0.03, 0);
      const tip = base
        .clone()
        .addScaledVector(out, len * Math.cos(droop))
        .setY(base.y - len * Math.sin(droop));
      bough(leaves, base, tip, side, 0.12 + 0.45 * len, low);
    }
  }
  // the leader: two crossed cards at the top
  for (const a of [0, Math.PI / 2]) {
    const side = new Vector3(Math.cos(a), 0, Math.sin(a));
    const base = new Vector3(0, top - 0.14, 0);
    bough(leaves, base, new Vector3(0, top, 0), side, 0.06, 0, true);
  }
  return { bark: bark.geometry(), leaves: leaves.geometry() };
}

/**
 * A bough card from `base` (at the trunk) to `tip`, `width` across along `side`, folded along its
 * length (edges raised) so it shows from the side too. The texture's u runs along the bough.
 */
function bough(
  m: TreeMesher,
  base: Vector3,
  tip: Vector3,
  side: Vector3,
  width: number,
  low: number,
  upright = false,
): void {
  const fold = upright ? 0 : width * 0.25;
  const outward = new Vector3(tip.x, 0, tip.z);
  const n = (outward.lengthSq() > 1e-9 ? outward.normalize() : side.clone())
    .add(new Vector3(0, 0.7, 0))
    .normalize();
  const tint = new Color(1, 1, 1);
  const vertex = (p: Vector3, along: number, across: number): number => {
    // darker at the trunk and on the lower tiers
    const ao = (0.55 + 0.45 * along) * (1 - 0.3 * low);
    return m.vertex(p, n, along, across, tint.clone().multiplyScalar(ao));
  };
  const half = width / 2;
  const row = (p: Vector3, along: number, w: number): [number, number, number] => [
    vertex(
      p
        .clone()
        .addScaledVector(side, -w)
        .setY(p.y + fold),
      along,
      0,
    ),
    vertex(p.clone(), along, 0.5),
    vertex(
      p
        .clone()
        .addScaledVector(side, w)
        .setY(p.y + fold),
      along,
      1,
    ),
  ];
  const [a0, a1, a2] = row(base, 0, half * 0.6);
  const [b0, b1, b2] = row(tip, 1, half);
  m.quad(a0, b0, b1, a1);
  m.quad(a1, b1, b2, a2);
}

/** Scales both parts together to exactly unit height and unit crown diameter on the origin. */
function toUnit({ bark, leaves }: Archetype): Archetype {
  bark.computeBoundingBox();
  leaves.computeBoundingBox();
  const a = bark.boundingBox;
  const b = leaves.boundingBox;
  if (a === null || b === null) {
    return { bark, leaves };
  }
  const all = a.clone().union(b);
  const size = all.getSize(new Vector3());
  for (const g of [bark, leaves]) {
    g.translate(-(all.min.x + all.max.x) / 2, -all.min.y, -(all.min.z + all.max.z) / 2);
    g.scale(1 / size.x, 1 / size.y, 1 / size.z);
    g.computeBoundingBox();
    g.computeBoundingSphere();
  }
  return { bark, leaves };
}

/** Archetype `variant` of `kind`: bark and leaves of unit height and crown diameter. */
export function treeModel(kind: TreeKind, variant: number): Archetype {
  return toUnit(kind === 'broadleaf' ? broadleaf(variant) : conifer(variant));
}

/** An RGBA image, sRGB, rows from v = 0. */
export interface TreeImage {
  readonly size: number;
  readonly data: Uint8Array;
}

/** Paints into an RGBA image of `size`²: discs stamped along lines, leaves as pointed ellipses. */
class Painter {
  readonly data: Uint8Array;

  constructor(readonly size: number) {
    this.data = new Uint8Array(size * size * 4);
  }

  private put(x: number, y: number, c: V3): void {
    if (x < 0 || y < 0 || x >= this.size || y >= this.size) {
      return;
    }
    const i = (y * this.size + x) * 4;
    this.data[i] = Math.round(255 * Math.min(1, Math.max(0, c[0])));
    this.data[i + 1] = Math.round(255 * Math.min(1, Math.max(0, c[1])));
    this.data[i + 2] = Math.round(255 * Math.min(1, Math.max(0, c[2])));
    this.data[i + 3] = 255;
  }

  /** A line from (x0, y0) to (x1, y1), `r` thick each side. */
  line(x0: number, y0: number, x1: number, y1: number, r: number, c: V3): void {
    const steps = Math.ceil(Math.hypot(x1 - x0, y1 - y0) / Math.max(0.5, r * 0.5)) + 1;
    for (let s = 0; s <= steps; s++) {
      const x = x0 + ((x1 - x0) * s) / steps;
      const y = y0 + ((y1 - y0) * s) / steps;
      for (let dy = -Math.ceil(r); dy <= Math.ceil(r); dy++) {
        for (let dx = -Math.ceil(r); dx <= Math.ceil(r); dx++) {
          if (dx * dx + dy * dy <= r * r + 0.25) {
            this.put(Math.round(x + dx), Math.round(y + dy), c);
          }
        }
      }
    }
  }

  /** A pointed leaf centred on (x, y), `len` long and `wid` wide, its axis at `angle`. */
  leaf(x: number, y: number, len: number, wid: number, angle: number, c: V3): void {
    const a = len / 2;
    const b = wid / 2;
    const ca = Math.cos(angle);
    const sa = Math.sin(angle);
    const reach = Math.ceil(a);
    for (let py = Math.floor(y - reach); py <= Math.ceil(y + reach); py++) {
      for (let px = Math.floor(x - reach); px <= Math.ceil(x + reach); px++) {
        const dx = px - x;
        const dy = py - y;
        const along = (dx * ca + dy * sa) / a;
        const off = (-dx * sa + dy * ca) / b;
        if (Math.abs(along) > 1) {
          continue;
        }
        const edge = (1 - along * along) ** 0.7;
        if (Math.abs(off) > edge) {
          continue;
        }
        // lit on one half, the midrib darker
        const side = off > 0 ? 1.08 : 0.9;
        const rib = Math.abs(off) < 0.12 ? 0.82 : 1;
        const tip = 1 - 0.12 * along;
        this.put(px, py, [
          c[0] * side * rib * tip,
          c[1] * side * rib * tip,
          c[2] * side * rib * tip,
        ]);
      }
    }
  }

  /**
   * Every transparent texel takes the mean colour of the opaque ones, so filtering and mipmaps
   * blend toward the foliage, not toward black, at the cards' edges.
   */
  bleed(): TreeImage {
    let r = 0;
    let g = 0;
    let b = 0;
    let n = 0;
    const d = this.data;
    for (let i = 0; i < d.length; i += 4) {
      if ((d[i + 3] ?? 0) > 0) {
        r += d[i] ?? 0;
        g += d[i + 1] ?? 0;
        b += d[i + 2] ?? 0;
        n++;
      }
    }
    for (let i = 0; i < d.length; i += 4) {
      if (d[i + 3] === 0 && n > 0) {
        d[i] = Math.round(r / n);
        d[i + 1] = Math.round(g / n);
        d[i + 2] = Math.round(b / n);
      }
    }
    return { size: this.size, data: d };
  }
}

const LEAF_GREENS: readonly V3[] = [
  [0.27, 0.42, 0.16],
  [0.33, 0.5, 0.19],
  [0.22, 0.36, 0.13],
  [0.38, 0.52, 0.2],
  [0.3, 0.46, 0.22],
];

const NEEDLE_GREENS: readonly V3[] = [
  [0.13, 0.27, 0.14],
  [0.17, 0.32, 0.16],
  [0.1, 0.22, 0.12],
  [0.2, 0.36, 0.18],
];

/**
 * The leaf texture of `kind`, `size`² (a power of two, for mipmaps): for a broadleaf a round
 * cluster of leaves on twigs, for a conifer a bough of needles along u (from the trunk at u = 0).
 */
export function leafTexture(kind: TreeKind, size = 256): TreeImage {
  const p = new Painter(size);
  const rng = createRandom(kind === 'broadleaf' ? 4401 : 4402);
  const s = size / 256;
  if (kind === 'broadleaf') {
    const c = size / 2;
    const twig: V3 = [0.3, 0.24, 0.17];
    for (let i = 0; i < 6; i++) {
      const a = 2 * Math.PI * rng.next();
      p.line(c, c, c + Math.cos(a) * size * 0.4, c + Math.sin(a) * size * 0.4, 1.4 * s, twig);
    }
    const count = 190;
    for (let i = 0; i < count; i++) {
      const a = 2 * Math.PI * rng.next();
      const r = size * 0.42 * Math.sqrt(rng.next());
      const x = c + Math.cos(a) * r;
      const y = c + Math.sin(a) * r;
      const len = (16 + 12 * rng.next()) * s;
      const green = LEAF_GREENS[rng.nextInt(0, LEAF_GREENS.length)] ?? LEAF_GREENS[0];
      if (green === undefined) {
        continue;
      }
      // leaves later in the list (on top) a little lighter: the outer layer catches the light
      const light = 0.85 + 0.3 * (i / count) + 0.1 * (rng.next() - 0.5);
      p.leaf(x, y, len, len * (0.45 + 0.15 * rng.next()), a + (rng.next() - 0.5) * 1.6, [
        green[0] * light,
        green[1] * light,
        green[2] * light,
      ]);
    }
  } else {
    const twig: V3 = [0.28, 0.2, 0.13];
    const mid = size / 2;
    // the half-width of the bough at u (0..1): narrow at the trunk and at the tip
    const halfWidth = (u: number): number =>
      size * 0.46 * Math.sin(Math.PI * Math.min(1, 0.15 + u * 0.95)) ** 0.7;
    const stems: [number, number, number, number][] = [[0, mid, size * 0.94, mid]];
    for (let i = 0; i < 9; i++) {
      const u = 0.12 + 0.78 * (i / 9);
      const x = u * size;
      const sign = i % 2 === 0 ? 1 : -1;
      const reach = halfWidth(u + 0.1) * 0.62;
      stems.push([x, mid, Math.min(size * 0.94, x + reach * 1.1), mid + sign * reach]);
    }
    for (const [x0, y0, x1, y1] of stems) {
      p.line(x0, y0, x1, y1, 1.3 * s, twig);
    }
    for (let i = 0; i < 5000; i++) {
      const stem = stems[rng.nextInt(0, stems.length)] ?? stems[0];
      if (stem === undefined) {
        continue;
      }
      const [x0, y0, x1, y1] = stem;
      const t = rng.next();
      const x = x0 + (x1 - x0) * t;
      const y = y0 + (y1 - y0) * t;
      const dir = Math.atan2(y1 - y0, x1 - x0);
      const a = dir + (rng.next() < 0.5 ? 1 : -1) * (0.6 + 0.6 * rng.next());
      // shortened, not dropped, where it would stick out of the bough's outline
      let len = (7 + 7 * rng.next()) * s;
      while (
        len > 2 &&
        Math.abs(y + Math.sin(a) * len - mid) > halfWidth((x + Math.cos(a) * len) / size)
      ) {
        len *= 0.6;
      }
      const ex = x + Math.cos(a) * len;
      const ey = y + Math.sin(a) * len;
      const green = NEEDLE_GREENS[rng.nextInt(0, NEEDLE_GREENS.length)] ?? NEEDLE_GREENS[0];
      if (green === undefined) {
        continue;
      }
      const light = 0.85 + 0.35 * (ex / size);
      p.line(x, y, ex, ey, 1.1 * s, [green[0] * light, green[1] * light, green[2] * light]);
    }
  }
  return p.bleed();
}
