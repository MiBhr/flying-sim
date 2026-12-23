// Draws the trees of the map (src/trees.ts) and of its woods (src/woods.ts) round the camera, at two
// levels of detail (src/tree-lod.ts): near ones in full (src/tree-models.ts: limbs and textured leaf
// cards), one mesh per archetype and part, refilled as the camera moves; far ones as a picture of
// that model on a card (src/tree-impostors.ts), one mesh per tile, so tiles off screen are culled.
// The near ones cast and receive the Sun's shadow; outside its box a soft ellipse stands in for it
// (src/tree-shadows.ts). Lambert materials: foliage has no gloss, and they cost less than
// physically based ones. Tiles come and go as the camera moves, one a frame.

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
  Color,
  DataTexture,
  DoubleSide,
  Group,
  InstancedBufferAttribute,
  type InstancedBufferGeometry,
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
  type ShaderMaterial,
  SRGBColorSpace,
  Vector3,
  type WebGLRenderer,
  type WebGLRenderTarget,
} from 'three';
import { createImpostorMaterial, createImpostors, keptAt, takePictures } from './tree-impostors.js';
import { NEAR_M, onlyNear, REFILL_M, treeLodUniforms } from './tree-lod.js';
import { leafTexture, TREE_VARIANTS, treeModel, treeVariant } from './tree-models.js';
import {
  castOf,
  createTreeShadowMaterial,
  createTreeShadows,
  shadowBoxOnGround,
  treeShadowUniforms,
} from './tree-shadows.js';
import type { Tree, TreeKind, TreeSource, TreeTile } from './trees.js';

/** Single trees are drawn to this distance, m: past it a tree is under a pixel or two. */
const VIEW_M = 5000;
/** The trees of the woods are drawn to this distance, m; past it the ground's own colour does. */
const WOODS_VIEW_M = 2500;
/** The stand-in shadows are drawn to this distance, m. */
const SHADOWS_VIEW_M = 1500;
const KINDS: readonly TreeKind[] = ['broadleaf', 'conifer'];
/** Leaf texels below this alpha are cut out. */
const LEAF_ALPHA_TEST = 0.45;

/** What the models' colours are multiplied by, near and far: duller, as on the photographs. */
const LEAF_TINT: Readonly<Record<TreeKind, Color>> = {
  broadleaf: new Color(0.75, 0.68, 1.6),
  conifer: new Color(1.7, 1.15, 1.9),
};
const BARK_TINT = new Color(0.55, 0.7, 0.8);

/** How bright a tree is among those of its kind. */
const shadeOf = (t: Tree): number => 0.8 + 0.35 * t.shade;

/** From the viewer to the nearest a mesh can be, m. */
function distanceTo(eye: Vector3, mesh: Mesh): number {
  const sphere = mesh.geometry.boundingSphere;
  return sphere === null ? 0 : Math.max(0, eye.distanceTo(sphere.center) - sphere.radius);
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
  readonly bark: MeshLambertMaterial;
  readonly barkDepth: MeshDepthMaterial;
  readonly leaves: Record<TreeKind, MeshLambertMaterial>;
  readonly leavesDepth: Record<TreeKind, MeshDepthMaterial>;
}

/** The trees of one source, and how they are drawn. */
interface Layer {
  readonly source: TreeSource;
  readonly rangeM: number;
  /** Drawn thinner with distance. */
  readonly wood: boolean;
  readonly drawn: Map<string, DrawnTile>;
  /** Made with the pictures, when there is a renderer. */
  farMaterial: ShaderMaterial | undefined;
}

/** A tile's trees as the GPU takes them, and its far meshes. */
interface DrawnTile {
  readonly tile: TreeTile;
  /** Per tree. */
  readonly archetypeOf: Uint8Array;
  readonly far: Mesh<InstancedBufferGeometry> | undefined;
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
  private readonly firstOf: Readonly<Record<TreeKind, number>>;
  private readonly archetypes: NearArchetype[] = [];
  private readonly layers: readonly Layer[];
  private pictures: WebGLRenderTarget | undefined;
  private readonly maps: Readonly<Record<TreeKind, DataTexture>>;
  private filledAt: Vector3 | undefined;
  private readonly shadowUniforms = treeShadowUniforms(SHADOWS_VIEW_M);
  private readonly shadowMaterial = createTreeShadowMaterial(this.shadowUniforms);

  constructor(
    trees: TreeSource,
    woods: TreeSource,
    private readonly groundHeight: (x: number, z: number) => number,
  ) {
    this.layers = [
      { source: trees, rangeM: VIEW_M, wood: false },
      { source: woods, rangeM: WOODS_VIEW_M, wood: true },
    ].map((l) => ({
      ...l,
      drawn: new Map<string, DrawnTile>(),
      farMaterial: undefined,
    }));
    const u = this.uniforms;
    const depth = (map?: DataTexture): MeshDepthMaterial =>
      new MeshDepthMaterial({
        depthPacking: RGBADepthPacking,
        ...(map === undefined ? {} : { map, alphaTest: LEAF_ALPHA_TEST, side: DoubleSide }),
      });
    const maps = { broadleaf: leafMap('broadleaf'), conifer: leafMap('conifer') };
    this.maps = maps;
    const leaves = (kind: TreeKind): MeshLambertMaterial =>
      onlyNear(
        new MeshLambertMaterial({
          map: maps[kind],
          color: LEAF_TINT[kind],
          vertexColors: true,
          alphaTest: LEAF_ALPHA_TEST,
          side: DoubleSide,
        }),
        u,
        true,
      );
    this.materials = {
      bark: onlyNear(new MeshLambertMaterial({ vertexColors: true, color: BARK_TINT }), u),
      barkDepth: onlyNear(depth(), u),
      leaves: { broadleaf: leaves('broadleaf'), conifer: leaves('conifer') },
      leavesDepth: {
        broadleaf: onlyNear(depth(maps.broadleaf), u),
        conifer: onlyNear(depth(maps.conifer), u),
      },
    };

    this.firstOf = { broadleaf: 0, conifer: TREE_VARIANTS.broadleaf };
    for (const kind of KINDS) {
      for (let v = 0; v < TREE_VARIANTS[kind]; v++) {
        const model = treeModel(kind, v);
        this.archetypes.push({ ...model, kind, meshes: undefined, capacity: 0 });
      }
    }
  }

  private draw(tile: TreeTile, layer: Layer, farMaterial: ShaderMaterial): DrawnTile {
    const { trees, casters } = tile;
    const archetypeOf = Uint8Array.from(trees, (t) => this.firstOf[t.kind] + treeVariant(t));
    const { rangeM, wood } = layer;
    const far =
      trees.length > 0
        ? createImpostors(trees, archetypeOf, shadeOf, farMaterial, rangeM, wood)
        : undefined;
    const shadows =
      casters.length > 0
        ? createTreeShadows(casters, this.groundHeight, this.shadowMaterial)
        : undefined;
    for (const mesh of [far, shadows]) {
      if (mesh !== undefined) {
        this.group.add(mesh);
      }
    }
    return { tile, archetypeOf, far, shadows };
  }

  /** The far trees' pictures and materials, made at the first frame. */
  private prepare(renderer: WebGLRenderer): void {
    if (this.pictures !== undefined) {
      return;
    }
    this.pictures = takePictures(
      renderer,
      this.archetypes.map((a) => ({
        ...a,
        leafMap: this.maps[a.kind],
        barkTint: BARK_TINT,
        leafTint: LEAF_TINT[a.kind],
      })),
    );
    for (const layer of this.layers) {
      layer.farMaterial = createImpostorMaterial(
        this.pictures.texture,
        this.archetypes.length,
        this.uniforms,
        layer.wood,
      );
    }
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
  update(camera: Camera, renderer: WebGLRenderer): void {
    this.prepare(renderer);
    const eye = this.uniforms.uTreeViewer.value;
    camera.getWorldPosition(eye);
    let changed = false;
    for (const layer of this.layers) {
      const wanted = new Set<string>();
      for (const key of layer.source.keysAround(eye.x, eye.z, layer.rangeM)) {
        const id = `${key.x},${key.y}`;
        wanted.add(id);
        if (changed || layer.drawn.has(id) || layer.farMaterial === undefined) {
          continue;
        }
        const tile = layer.source.tile(key);
        if (tile !== undefined) {
          layer.drawn.set(id, this.draw(tile, layer, layer.farMaterial));
          changed = tile.trees.length > 0;
        }
      }
      for (const [id, d] of layer.drawn) {
        if (!wanted.has(id)) {
          for (const mesh of [d.far, d.shadows]) {
            if (mesh !== undefined) {
              this.group.remove(mesh);
              mesh.geometry.dispose();
            }
          }
          layer.drawn.delete(id);
          continue;
        }
        if (d.far !== undefined && layer.wood) {
          // the rest are past the distance they are drawn to, wherever they stand in the tile
          d.far.geometry.instanceCount = Math.ceil(
            d.tile.trees.length * keptAt(distanceTo(eye, d.far)),
          );
        }
        if (d.shadows !== undefined) {
          d.shadows.visible = distanceTo(eye, d.shadows) < SHADOWS_VIEW_M;
        }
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
    const byArchetype: Tree[][] = this.archetypes.map(() => []);
    for (const { drawn } of this.layers) {
      for (const { tile, archetypeOf } of drawn.values()) {
        for (const i of tile.grid.near(x, z, NEAR_M + REFILL_M)) {
          const tree = tile.trees[i];
          if (tree !== undefined) {
            byArchetype[archetypeOf[i] ?? 0]?.push(tree);
          }
        }
      }
    }
    const m = new Matrix4();
    const q = new Quaternion();
    const up = new Vector3(0, 1, 0);
    const foot = new Vector3();
    const size = new Vector3();
    const colour = new Color();
    this.archetypes.forEach((a, k) => {
      const trees = byArchetype[k] ?? [];
      const { bark, leaves } = this.meshesFor(a, trees.length);
      trees.forEach((t, n) => {
        q.setFromAxisAngle(up, t.yawRad);
        m.compose(foot.set(t.x, t.y, t.z), q, size.set(t.crownM, t.heightM, t.crownM));
        leaves.setMatrixAt(n, m);
        leaves.setColorAt(n, colour.setScalar(shadeOf(t)));
      });
      leaves.count = trees.length;
      bark.count = trees.length;
      leaves.instanceMatrix.needsUpdate = true;
      if (leaves.instanceColor !== null) {
        leaves.instanceColor.needsUpdate = true;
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
    for (const { drawn, farMaterial } of this.layers) {
      for (const { far, shadows } of drawn.values()) {
        far?.geometry.dispose();
        shadows?.geometry.dispose();
      }
      farMaterial?.dispose();
    }
    this.shadowMaterial.dispose();
    this.pictures?.dispose();
    for (const g of this.archetypes.flatMap((a) => [a.bark, a.leaves])) {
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
  readonly trees: TreeSource;
  readonly woods: TreeSource;
  /** World height of the ground at (x, z). */
  readonly groundHeight: (x: number, z: number) => number;
  /** The aircraft, on which the Sun's shadow box is centred. */
  readonly craft: Entity;
  /** The Sun's shadow box; undefined without a shadow map. */
  readonly shadowBox: ShadowBox | undefined;
}

export function TreeLayer(props: TreeLayerProps): ReactNode {
  const { trees, woods, groundHeight, craft, shadowBox } = props;
  const world = useWorld();
  const view = useMemo(
    () => new TreeView(trees, woods, groundHeight),
    [trees, woods, groundHeight],
  );
  useEffect(() => () => view.dispose(), [view]);
  useFrame(({ camera, gl }) => {
    view.update(camera, gl);
    const sun = getEnvironment(world)?.sky.sun.directionWorld;
    if (sun !== undefined) {
      view.light(sun, world.get(craft, LocalTransform)?.position, shadowBox);
    }
  });
  return <primitive object={view.group} />;
}
