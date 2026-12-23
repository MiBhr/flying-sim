// The model nodes of each part (damage model spec §7): a broken part's nodes are hidden on the
// aircraft and drawn on its debris. Pure: nodes are matched to parts by where their meshes sit.

import { type Quat, quatRotateVec3, type Vec3 } from '@usf/core';
import type { HullPoints } from '../airframe.js';
import { type Glb, meshPositions } from '../glb.js';
import { vec3Normalize } from '../math.js';
import type { Part, PartKind, PartModel } from './parts.js';
import { contains, corners } from './primitive.js';

/** The model groups whose children are matched to parts (the cockpit stays with the fuselage). */
export const PART_NODE_GROUPS: readonly string[] = ['Exterior', 'Engine_Bay'];

/** Part kinds in the order they claim a node whose centre lies in two primitives at one depth. */
const CLAIM_ORDER: readonly PartKind[] = [
  'prop',
  'wing',
  'stab_h',
  'stab_v',
  'nose',
  'leg',
  'gear',
];

function depth(parts: readonly Part[], part: Part): number {
  let d = 0;
  for (let p = part.parent; p !== undefined; p = parts.find((q) => q.id === p)?.parent) {
    d++;
  }
  return d;
}

/**
 * For each part id, the nodes whose bounding-box centre (model frame) lies in its primitive (a
 * propeller: the node of its name); nodes in none, and the fuselage (it never breaks off), are
 * left out. A child part sits in or across
 * its parent (a nacelle in its wing), so of the primitives holding a centre the deepest part's
 * claims it.
 */
export function nodesByPart(
  nodes: readonly { readonly name: string; readonly centre: Vec3 }[],
  parts: readonly Part[],
): ReadonlyMap<string, readonly string[]> {
  // a propeller's primitive may be the disc's sphere, which holds the engine as well: the propeller
  // takes its own node (`Prop_n`, with its LODs) by name, the other parts claim by position
  const claimants = CLAIM_ORDER.filter((kind) => kind !== 'prop')
    .flatMap((kind) => parts.filter((p) => p.kind === kind))
    .map((p, order) => ({ p, order, depth: depth(parts, p) }))
    .sort((a, b) => b.depth - a.depth || a.order - b.order)
    .map((c) => c.p);
  const out = new Map<string, string[]>();
  for (const node of nodes) {
    const owner =
      parts.find((p) => p.kind === 'prop' && node.name.replace(/_LOD\d+$/, '') === p.id) ??
      claimants.find((p) => contains(p.primitive, node.centre));
    if (owner === undefined) {
      continue;
    }
    const list = out.get(owner.id) ?? [];
    list.push(node.name);
    out.set(owner.id, list);
  }
  return out;
}

/** A child of a part node group: its meshes' bounding-box centre and what is shown of it. */
export interface PartMesh {
  readonly name: string;
  /** Bounding-box centre of all its meshes, every level of detail, model frame. */
  readonly centre: Vec3;
  /** The vertices of what is shown of it, model frame. */
  readonly shown: readonly Vec3[];
}

/** `n` unit vectors spread evenly over the sphere (a Fibonacci lattice). */
function sphereDirections(n: number): Vec3[] {
  return Array.from({ length: n }, (_, i) => {
    const y = 1 - (2 * (i + 0.5)) / n;
    const r = Math.sqrt(1 - y * y);
    const a = i * Math.PI * (3 - Math.sqrt(5));
    return { x: r * Math.cos(a), y, z: r * Math.sin(a) };
  });
}

/** The 26 directions to the faces, edges and corners of a cube. */
const CUBE_DIRECTIONS: readonly Vec3[] = [-1, 0, 1].flatMap((x) =>
  [-1, 0, 1].flatMap((y) =>
    [-1, 0, 1].flatMap((z) => (x === 0 && y === 0 && z === 0 ? [] : [vec3Normalize({ x, y, z })])),
  ),
);

/**
 * Directions the extreme vertices are taken in: a lattice over the sphere, and the cube
 * directions in the model axes and in the part primitive's axes, so that a thin panel lying flat
 * (a wing, a propeller blade) keeps its face's extreme vertices.
 */
const LATTICE = sphereDirections(1024);

/** The vertex furthest along each direction of the lattice and of the cubes of `axes`, each once. */
export function extremeVertices(vertices: readonly Vec3[], axes: readonly Quat[] = []): Vec3[] {
  const directions = [
    ...LATTICE,
    ...CUBE_DIRECTIONS,
    ...axes.flatMap((q) => CUBE_DIRECTIONS.map((d) => quatRotateVec3(q, d))),
  ];
  const picked = new Set<Vec3>();
  for (const d of directions) {
    let best: Vec3 | undefined;
    let reach = Number.NEGATIVE_INFINITY;
    for (const v of vertices) {
      const r = v.x * d.x + v.y * d.y + v.z * d.z;
      if (r > reach) {
        reach = r;
        best = v;
      }
    }
    if (best !== undefined) {
      picked.add(best);
    }
  }
  return [...picked];
}

/**
 * The children of the part node groups of a visual model: what a piece of debris shows of them is
 * what touches the ground (damage model spec §5.4). Shown: the first level of detail, not hidden
 * (glTF extras `lod`, `hidden`), not a spinning propeller disc (`discs`), as the renderer draws it.
 */
export function partMeshes(glb: Glb, discs: ReadonlySet<string>): readonly PartMesh[] {
  const nodes = glb.json.nodes;
  const isShown = (i: number) => {
    const n = nodes[i];
    const lod = n?.extras?.lod;
    return (
      !(typeof lod === 'number' && lod !== 0) &&
      n?.extras?.hidden !== true &&
      !discs.has(n?.name ?? '')
    );
  };
  const out: PartMesh[] = [];
  for (const group of PART_NODE_GROUPS) {
    for (const top of nodes.find((n) => n.name === group)?.children ?? []) {
      const lo = { x: Infinity, y: Infinity, z: Infinity };
      const hi = { x: -Infinity, y: -Infinity, z: -Infinity };
      const shown: Vec3[] = [];
      const stack: [number, boolean][] = [[top, isShown(top)]];
      while (stack.length > 0) {
        const [i, vis] = stack.pop() as [number, boolean];
        const n = nodes[i];
        if (n?.mesh !== undefined && n.name !== undefined) {
          for (const p of meshPositions(glb, n.name)) {
            lo.x = Math.min(lo.x, p.x);
            lo.y = Math.min(lo.y, p.y);
            lo.z = Math.min(lo.z, p.z);
            hi.x = Math.max(hi.x, p.x);
            hi.y = Math.max(hi.y, p.y);
            hi.z = Math.max(hi.z, p.z);
            if (vis) {
              shown.push(p);
            }
          }
        }
        for (const c of n?.children ?? []) {
          stack.push([c, vis && isShown(c)]);
        }
      }
      const name = nodes[top]?.name;
      if (name === undefined || lo.x > hi.x) {
        continue;
      }
      out.push({
        name,
        centre: { x: (lo.x + hi.x) / 2, y: (lo.y + hi.y) / 2, z: (lo.z + hi.z) / 2 },
        shown,
      });
    }
  }
  return out;
}

/**
 * Contact points with the gear away: the extreme vertices of everything drawn but the gear and its
 * legs, and the primitive's corners of a part with nothing drawn.
 */
export function gearUpHull(model: PartModel): HullPoints {
  const owner = new Map<Vec3, number>();
  model.parts.forEach((p, i) => {
    if (p.kind !== 'gear' && p.kind !== 'leg') {
      for (const v of p.drawn ?? corners(p.primitive)) {
        owner.set(v, i);
      }
    }
  });
  const points = extremeVertices([...owner.keys()]);
  return { points, part: points.map((v) => owner.get(v) ?? 0) };
}

/**
 * Each part with `drawn`: the extreme vertices of the meshes that go with it (`nodesByPart`); the
 * fuselage: of the meshes no other part takes that sit in it (its skin, cowlings, glazing), not
 * of the struts and wires that stay round it.
 */
export function withDrawnPoints(model: PartModel, meshes: readonly PartMesh[]): PartModel {
  const byName = new Map(meshes.map((m) => [m.name, m]));
  const byPart = new Map(nodesByPart(meshes, model.parts));
  const root = model.parts.find((p) => p.kind === 'root');
  if (root !== undefined) {
    const taken = new Set([...byPart.values()].flat());
    byPart.set(
      root.id,
      meshes
        .filter((m) => !taken.has(m.name) && contains(root.primitive, m.centre))
        .map((m) => m.name),
    );
  }
  return {
    ...model,
    parts: model.parts.map((p) => {
      const shown = (byPart.get(p.id) ?? []).flatMap((n) => byName.get(n)?.shown ?? []);
      return shown.length === 0
        ? p
        : { ...p, drawn: extremeVertices(shown, [p.primitive.rotation]) };
    }),
  };
}
