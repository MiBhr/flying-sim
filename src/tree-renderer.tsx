// Draws the trees of the map (src/trees.ts) round the camera, at two levels of detail
// (src/tree-lod.ts): far ones instanced in one mesh per map tile and kind (so tiles off screen, and
// outside the Sun's shadow box, are culled), near ones in full (src/tree-models.ts: limbs and
// textured leaf cards), one mesh per archetype and part, refilled as the camera moves. All cast and
// receive the Sun's shadow; outside its box a soft ellipse stands in for it (src/tree-shadows.ts).
// Lambert materials: foliage has no gloss, and they cost less than physically based ones. Tiles come and go as the camera moves, one a frame.

import { useFrame } from '@react-three/fiber';
import type { Vec3 } from '@usf/core';
import { getEnvironment } from '@usf/environment';
import { useWorld } from '@usf/ui';
import { type Entity, LocalTransform } from '@usf/world';
import { type ReactNode, useEffect, useMemo } from 'react';
import {
  type BufferGeometry,
  type Camera,
  ClampToEdgeWrapping,
  DataTexture,
  DoubleSide,
  Group,
  InstancedBufferAttribute,
  InstancedMesh,
  LinearFilter,
  LinearMipmapLinearFilter,
  type Material,
  Matrix4,
  type Mesh,
  MeshDepthMaterial,
  MeshLambertMaterial,
  Quaternion,
  RGBADepthPacking,
  RGBAFormat,
  SRGBColorSpace,
  Vector3,
} from 'three';
import { unitTreeGeometry } from './far-tree.js';
import { NEAR_M, REFILL_M, treeLodUniforms, withTreeLod } from './tree-lod.js';
import { leafTexture, TREE_VARIANTS, treeModel, treeVariant } from './tree-models.js';
import {
  castOf,
  createTreeShadowMaterial,
  createTreeShadows,
  shadowBoxOnGround,
  treeShadowUniforms,
} from './tree-shadows.js';
import type { MapTrees, Tree, TreeKind, TreeTile } from './trees.js';

/** Trees of the tiles this near the camera are drawn, m: past it a tree is under a pixel or two. */
const VIEW_M = 5000;
/** A tile farther than this is drawn with the simplest trees, m: there a tree is under 8 pixels. */
const DISTANT_M = 1800;
const KINDS: readonly TreeKind[] = ['broadleaf', 'conifer'];
/** Leaf texels below this alpha are cut out. */
const LEAF_ALPHA_TEST = 0.45;

/** A tree's instance colour: its own shade of the kind's colours. */
function shadeOf(t: Tree): [number, number, number] {
  const s = 0.8 + 0.35 * t.shade;
  return [s * 0.97, s, s * 0.92];
}

function leafMap(kind: TreeKind): DataTexture {
  const image = leafTexture(kind);
  const t = new DataTexture(image.data, image.size, image.size, RGBAFormat);
  t.colorSpace = SRGBColorSpace;
  t.wrapS = ClampToEdgeWrapping;
  t.wrapT = ClampToEdgeWrapping;
  t.magFilter = LinearFilter;
  t.minFilter = LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 4;
  t.needsUpdate = true;
  return t;
}

/** One archetype's near meshes: bark and leaves, sharing their instance matrices. */
interface NearArchetype {
  readonly bark: BufferGeometry;
  readonly leaves: BufferGeometry;
  readonly kind: TreeKind;
  meshes: { bark: InstancedMesh; leaves: InstancedMesh } | undefined;
  capacity: number;
}

interface TreeMaterials {
  readonly far: MeshLambertMaterial;
  readonly farDepth: MeshDepthMaterial;
  readonly bark: MeshLambertMaterial;
  readonly barkDepth: MeshDepthMaterial;
  readonly leaves: Record<TreeKind, MeshLambertMaterial>;
  readonly leavesDepth: Record<TreeKind, MeshDepthMaterial>;
}

/** A tile's trees as the GPU takes them, and its far meshes. */
interface DrawnTile {
  readonly tile: TreeTile;
  /** Per tree: its instance matrix (16), colour (3) and archetype. */
  readonly matrices: Float32Array;
  readonly colours: Float32Array;
  readonly archetypeOf: Uint8Array;
  readonly far: readonly { readonly kind: TreeKind; readonly mesh: InstancedMesh }[];
  readonly shadows: Mesh | undefined;
}

/** The Sun's shadow box, as `SunLight` has it. */
export interface ShadowBox {
  readonly extentM: number;
  readonly rangeM: number;
}

/** The trees round the camera, both levels of detail, under one group. */
class TreeView {
  readonly group = new Group();
  private readonly uniforms = treeLodUniforms();
  private readonly materials: TreeMaterials;
  private readonly farGeometry: Record<TreeKind, BufferGeometry>;
  private readonly distantGeometry: Record<TreeKind, BufferGeometry>;
  private readonly firstOf: Readonly<Record<TreeKind, number>>;
  private readonly archetypes: NearArchetype[] = [];
  private readonly drawn = new Map<string, DrawnTile>();
  private filledAt: Vector3 | undefined;
  private readonly shadowUniforms = treeShadowUniforms();
  private readonly shadowMaterial = createTreeShadowMaterial(this.shadowUniforms);

  constructor(
    private readonly trees: MapTrees,
    private readonly groundHeight: (x: number, z: number) => number,
  ) {
    const u = this.uniforms;
    const depth = (map?: DataTexture): MeshDepthMaterial =>
      new MeshDepthMaterial({
        depthPacking: RGBADepthPacking,
        ...(map === undefined ? {} : { map, alphaTest: LEAF_ALPHA_TEST, side: DoubleSide }),
      });
    const maps: Record<TreeKind, DataTexture> = {
      broadleaf: leafMap('broadleaf'),
      conifer: leafMap('conifer'),
    };
    const leaves = (kind: TreeKind): MeshLambertMaterial =>
      withTreeLod(
        new MeshLambertMaterial({
          map: maps[kind],
          vertexColors: true,
          alphaTest: LEAF_ALPHA_TEST,
          side: DoubleSide,
        }),
        u,
        'near',
        true,
      );
    this.materials = {
      far: withTreeLod(new MeshLambertMaterial({ vertexColors: true }), u, 'far'),
      farDepth: withTreeLod(depth(), u, 'far'),
      bark: withTreeLod(new MeshLambertMaterial({ vertexColors: true }), u, 'near'),
      barkDepth: withTreeLod(depth(), u, 'near'),
      leaves: { broadleaf: leaves('broadleaf'), conifer: leaves('conifer') },
      leavesDepth: {
        broadleaf: withTreeLod(depth(maps.broadleaf), u, 'near'),
        conifer: withTreeLod(depth(maps.conifer), u, 'near'),
      },
    };

    this.firstOf = { broadleaf: 0, conifer: TREE_VARIANTS.broadleaf };
    for (const kind of KINDS) {
      for (let v = 0; v < TREE_VARIANTS[kind]; v++) {
        const model = treeModel(kind, v);
        this.archetypes.push({ ...model, kind, meshes: undefined, capacity: 0 });
      }
    }

    this.farGeometry = {
      broadleaf: unitTreeGeometry('broadleaf'),
      conifer: unitTreeGeometry('conifer'),
    };
    this.distantGeometry = {
      broadleaf: unitTreeGeometry('broadleaf', true),
      conifer: unitTreeGeometry('conifer', true),
    };
  }

  private draw(tile: TreeTile): DrawnTile {
    const { trees } = tile;
    const matrices = new Float32Array(trees.length * 16);
    const colours = new Float32Array(trees.length * 3);
    const archetypeOf = new Uint8Array(trees.length);
    const m = new Matrix4();
    const q = new Quaternion();
    const up = new Vector3(0, 1, 0);
    trees.forEach((t, i) => {
      q.setFromAxisAngle(up, t.yawRad);
      m.compose(new Vector3(t.x, t.y, t.z), q, new Vector3(t.crownM, t.heightM, t.crownM));
      m.toArray(matrices, i * 16);
      colours.set(shadeOf(t), i * 3);
      archetypeOf[i] = this.firstOf[t.kind] + treeVariant(t);
    });
    const far: { kind: TreeKind; mesh: InstancedMesh }[] = [];
    for (const kind of KINDS) {
      const ids = trees.flatMap((t, i) => (t.kind === kind ? [i] : []));
      if (ids.length === 0) {
        continue;
      }
      const mesh = new InstancedMesh(this.farGeometry[kind], this.materials.far, ids.length);
      mesh.customDepthMaterial = this.materials.farDepth;
      const colour = new InstancedBufferAttribute(new Float32Array(ids.length * 3), 3);
      mesh.instanceColor = colour;
      ids.forEach((i, k) => {
        mesh.instanceMatrix.array.set(matrices.subarray(i * 16, i * 16 + 16), k * 16);
        colour.array.set(colours.subarray(i * 3, i * 3 + 3), k * 3);
      });
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      mesh.computeBoundingSphere();
      this.group.add(mesh);
      far.push({ kind, mesh });
    }
    let shadows: Mesh | undefined;
    if (trees.length > 0) {
      shadows = createTreeShadows(trees, this.groundHeight, this.shadowMaterial);
      this.group.add(shadows);
    }
    return { tile, matrices, colours, archetypeOf, far, shadows };
  }

  /** Turns the stand-in shadows with the Sun, and leaves out the ground under the shadow map. */
  light(sun: Vec3, craft: Vec3 | undefined, box: ShadowBox | undefined): void {
    this.shadowUniforms.uCast.value.copy(castOf(sun));
    if (craft === undefined || box === undefined) {
      this.shadowUniforms.uBox.value.set(0, 0, 0, 0);
      return;
    }
    const ground = this.groundHeight(craft.x, craft.z);
    this.shadowUniforms.uBox.value.copy(
      shadowBoxOnGround(craft, ground, sun, box.extentM, box.rangeM),
    );
  }

  /** Follows the camera: the split's viewer position, the tiles in view and the near trees. */
  update(camera: Camera): void {
    const eye = this.uniforms.uTreeViewer.value;
    camera.getWorldPosition(eye);
    const wanted = new Set<string>();
    let changed = false;
    for (const key of this.trees.keysAround(eye.x, eye.z, VIEW_M)) {
      const id = `${key.x},${key.y}`;
      wanted.add(id);
      if (changed || this.drawn.has(id)) {
        continue;
      }
      const tile = this.trees.tile(key);
      if (tile !== undefined) {
        this.drawn.set(id, this.draw(tile));
        changed = true;
      }
    }
    for (const [id, d] of this.drawn) {
      if (!wanted.has(id)) {
        for (const { mesh } of d.far) {
          this.group.remove(mesh);
          mesh.dispose();
        }
        if (d.shadows !== undefined) {
          this.group.remove(d.shadows);
          d.shadows.geometry.dispose();
        }
        this.drawn.delete(id);
        continue;
      }
      for (const { kind, mesh } of d.far) {
        const sphere = mesh.boundingSphere;
        const distant =
          sphere !== null && eye.distanceTo(sphere.center) - sphere.radius > DISTANT_M;
        mesh.geometry = (distant ? this.distantGeometry : this.farGeometry)[kind];
      }
    }
    const at = this.filledAt;
    if (
      !changed &&
      at !== undefined &&
      (eye.x - at.x) ** 2 + (eye.z - at.z) ** 2 < REFILL_M * REFILL_M
    ) {
      return;
    }
    this.filledAt = eye.clone();
    this.refill(eye.x, eye.z);
  }

  private refill(x: number, z: number): void {
    const byArchetype: { from: DrawnTile; i: number }[][] = this.archetypes.map(() => []);
    for (const from of this.drawn.values()) {
      for (const i of from.tile.grid.near(x, z, NEAR_M + REFILL_M)) {
        byArchetype[from.archetypeOf[i] ?? 0]?.push({ from, i });
      }
    }
    this.archetypes.forEach((a, k) => {
      const trees = byArchetype[k] ?? [];
      const meshes = this.meshesFor(a, trees.length);
      const matrix = meshes.leaves.instanceMatrix;
      const colour = meshes.leaves.instanceColor;
      trees.forEach(({ from, i }, n) => {
        matrix.array.set(from.matrices.subarray(i * 16, i * 16 + 16), n * 16);
        colour?.array.set(from.colours.subarray(i * 3, i * 3 + 3), n * 3);
      });
      meshes.leaves.count = trees.length;
      meshes.bark.count = trees.length;
      matrix.needsUpdate = true;
      if (colour !== null) {
        colour.needsUpdate = true;
      }
    });
  }

  /** The archetype's near meshes, (re)made to hold at least `count` trees. */
  private meshesFor(
    a: NearArchetype,
    count: number,
  ): { bark: InstancedMesh; leaves: InstancedMesh } {
    if (a.meshes !== undefined && count <= a.capacity) {
      return a.meshes;
    }
    if (a.meshes !== undefined) {
      this.group.remove(a.meshes.bark, a.meshes.leaves);
      a.meshes.bark.dispose();
      a.meshes.leaves.dispose();
    }
    a.capacity = Math.max(64, 2 ** Math.ceil(Math.log2(count * 1.25 + 1)));
    const leaves = new InstancedMesh(a.leaves, this.materials.leaves[a.kind], a.capacity);
    leaves.instanceColor = new InstancedBufferAttribute(new Float32Array(a.capacity * 3), 3);
    leaves.customDepthMaterial = this.materials.leavesDepth[a.kind];
    const bark = new InstancedMesh(a.bark, this.materials.bark, a.capacity);
    bark.instanceMatrix = leaves.instanceMatrix;
    bark.customDepthMaterial = this.materials.barkDepth;
    for (const mesh of [bark, leaves]) {
      mesh.count = 0;
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      // the near trees are round the camera; their instances are not culled one by one
      mesh.frustumCulled = false;
      this.group.add(mesh);
    }
    a.meshes = { bark, leaves };
    return a.meshes;
  }

  dispose(): void {
    for (const child of this.group.children) {
      if (child instanceof InstancedMesh) {
        child.dispose();
      }
    }
    for (const { shadows } of this.drawn.values()) {
      shadows?.geometry.dispose();
    }
    this.shadowMaterial.dispose();
    for (const g of [
      ...Object.values(this.farGeometry),
      ...Object.values(this.distantGeometry),
      ...this.archetypes.flatMap((a) => [a.bark, a.leaves]),
    ]) {
      g.dispose();
    }
    const { leaves, leavesDepth, ...rest } = this.materials;
    const all: Material[] = [
      ...Object.values(rest),
      ...Object.values(leaves),
      ...Object.values(leavesDepth),
    ];
    for (const m of all) {
      if (m instanceof MeshLambertMaterial) {
        m.map?.dispose();
      }
      m.dispose();
    }
  }
}

export interface TreeLayerProps {
  readonly trees: MapTrees;
  /** World height of the ground at (x, z). */
  readonly groundHeight: (x: number, z: number) => number;
  /** The aircraft, on which the Sun's shadow box is centred. */
  readonly craft: Entity;
  /** The Sun's shadow box; undefined without a shadow map. */
  readonly shadowBox: ShadowBox | undefined;
}

export function TreeLayer({ trees, groundHeight, craft, shadowBox }: TreeLayerProps): ReactNode {
  const world = useWorld();
  const view = useMemo(() => new TreeView(trees, groundHeight), [trees, groundHeight]);
  useEffect(() => () => view.dispose(), [view]);
  useFrame(({ camera }) => {
    view.update(camera);
    const sun = getEnvironment(world)?.sky.sun.directionWorld;
    if (sun !== undefined) {
      view.light(sun, world.get(craft, LocalTransform)?.position, shadowBox);
    }
  });
  return <primitive object={view.group} />;
}
