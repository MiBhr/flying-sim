// Light from the sky and the ground (src/sky-light.ts), besides the Sun and USF's even ambient light:
//   a hemisphere light    for everything: the shade of a roof is bluer and brighter than that of a
//                         wall, and the Sun's shadows are not black;
//   an environment map    for the reflections on the physically based materials, which are the
//                         aircraft's and their debris': filtered by three's PMREMGenerator, and made
//                         again only when the Sun or the light has moved on.
//
// The map is given to those materials one by one, not to `scene.environment`: from there three's
// Lambert materials (ground, buildings, trees: most of the screen) read it as well, for a diffuse
// light that the hemisphere light gives for nothing (4.4 of 23 ms a frame on an Intel Iris Plus 655).
// For the same reason the materials take only their reflections from it, not their diffuse light.

import { useFrame, useThree } from '@react-three/fiber';
import { getEnvironment } from '@usf/environment';
import { useWorld } from '@usf/ui';
import { type ReactNode, useEffect, useMemo } from 'react';
import {
  BackSide,
  Color,
  HemisphereLight,
  Material,
  Mesh,
  type MeshStandardMaterial,
  type Object3D,
  PMREMGenerator,
  Scene,
  ShaderChunk,
  ShaderMaterial,
  SphereGeometry,
  Vector3,
  type WebGLProgramParametersWithUniforms,
  type WebGLRenderer,
  type WebGLRenderTarget,
} from 'three';
import { looksDifferent, type SkyLook, surroundings } from './sky-light.js';

/** Strength of the reflections: a little below the sky's own, as an aircraft hides some of it. */
const REFLECTION = 0.8;
/**
 * Hemisphere light per unit of radiance of the surroundings: with USF's even ambient light the sky
 * then gives about a third of the light of the Sun, as on a day of scattered cumulus.
 */
const SKY_LIGHT = 1.3;
/** Frames between two looks for materials without the map (a model just loaded, debris). */
const LOOK_EVERY = 30;
/** Side of a cube face, px: the sky is smooth, and the sharpest glass is small. */
const SIZE = 128;

const VERTEX = /* glsl */ `
varying vec3 vDirection;
void main() {
  vDirection = position;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`;

const FRAGMENT = /* glsl */ `
uniform vec3 uZenith;
uniform vec3 uHorizon;
uniform vec3 uGround;
uniform vec3 uGlow;
uniform vec3 uSun;
varying vec3 vDirection;
void main() {
  vec3 d = normalize(vDirection);
  vec3 sky = mix(uHorizon, uZenith, pow(clamp(d.y, 0.0, 1.0), 0.55));
  sky += uGlow * pow(max(dot(d, uSun), 0.0), 48.0);
  // distant ground takes on the haze of the horizon
  vec3 ground = mix(uHorizon * 0.45, uGround, smoothstep(0.0, 0.25, -d.y));
  gl_FragColor = vec4(mix(ground, sky, smoothstep(-0.02, 0.02, d.y)), 1.0);
}
`;

/** Leaves the diffuse light out of a material's environment map. */
function reflectionsOnly(shader: WebGLProgramParametersWithUniforms): void {
  shader.fragmentShader = shader.fragmentShader.replace(
    '#include <lights_fragment_maps>',
    ShaderChunk.lights_fragment_maps.replace(/iblIrradiance \+= getIBLIrradiance\([^;]*;/, ''),
  );
}

/** For the materials below: ambient occlusion from the model file dims the light of sky and ground. */
const OCCLUSION = /* glsl */ `
reflectedLight.indirectDiffuse *= vColor.r;
reflectedLight.indirectSpecular *= vColor.r;
`;

/**
 * The same for a material whose vertex colours hold ambient occlusion (its generator says so:
 * `extras.color0`): they must not dim the Sun, so they are taken off the colour.
 */
function reflectionsAndOcclusion(shader: WebGLProgramParametersWithUniforms): void {
  reflectionsOnly(shader);
  shader.fragmentShader = shader.fragmentShader
    .replace('#include <color_fragment>', '')
    .replace('#include <aomap_fragment>', `#include <aomap_fragment>${OCCLUSION}`);
}

function hasOcclusion(m: Material): boolean {
  return (m as MeshStandardMaterial).vertexColors && m.userData.color0 === 'occlusion';
}

function isStandard(m: Material): m is MeshStandardMaterial {
  return (m as { isMeshStandardMaterial?: boolean }).isMeshStandardMaterial === true;
}

class SkyLightView {
  readonly light = new HemisphereLight(0xffffff, 0x000000, 0);
  private readonly uniforms = {
    uZenith: { value: new Vector3() },
    uHorizon: { value: new Vector3() },
    uGround: { value: new Vector3() },
    uGlow: { value: new Vector3() },
    uSun: { value: new Vector3(0, 1, 0) },
  };
  private readonly scene = new Scene();
  private readonly geometry = new SphereGeometry(10, 32, 16);
  private readonly material = new ShaderMaterial({
    uniforms: this.uniforms,
    vertexShader: VERTEX,
    fragmentShader: FRAGMENT,
    side: BackSide,
    depthWrite: false,
    toneMapped: false,
  });
  private readonly generator: PMREMGenerator;
  private readonly lit = new Set<MeshStandardMaterial>();
  private target: WebGLRenderTarget | undefined;
  private made: SkyLook | undefined;
  private frames = 0;

  constructor(renderer: WebGLRenderer) {
    this.generator = new PMREMGenerator(renderer);
    this.scene.add(new Mesh(this.geometry, this.material));
  }

  update(look: SkyLook, view: Object3D): void {
    if (looksDifferent(this.made, look)) {
      this.make(look);
      this.made = look;
    }
    if (this.frames++ % LOOK_EVERY === 0) {
      this.findMaterials(view);
    }
  }

  private make(look: SkyLook): void {
    const s = surroundings(look);
    const { uZenith, uHorizon, uGround, uGlow, uSun } = this.uniforms;
    uZenith.value.fromArray(s.zenith);
    uHorizon.value.fromArray(s.horizon);
    uGround.value.fromArray(s.ground);
    uGlow.value.fromArray(s.glow);
    uSun.value.copy(look.sun);
    // the sky's mean lies between its zenith and its horizon
    this.light.color.setRGB(...s.zenith).lerp(new Color().setRGB(...s.horizon), 0.45);
    this.light.groundColor.setRGB(...s.ground);
    this.light.intensity = SKY_LIGHT;

    const old = this.target;
    this.target = this.generator.fromScene(this.scene, 0, 0.1, 100, { size: SIZE });
    for (const m of this.lit) {
      m.envMap = this.target.texture;
    }
    old?.dispose();
  }

  private findMaterials(view: Object3D): void {
    const map = this.target?.texture;
    if (map === undefined) {
      return;
    }
    view.traverse((o) => {
      const material = (o as Partial<Mesh>).material;
      for (const m of Array.isArray(material) ? material : [material]) {
        if (m === undefined || !isStandard(m) || this.lit.has(m)) {
          continue;
        }
        this.lit.add(m);
        m.envMap = map;
        m.envMapIntensity = REFLECTION;
        // a material with a shader of its own (the propeller disc) keeps it
        if (m.onBeforeCompile === Material.prototype.onBeforeCompile) {
          m.onBeforeCompile = hasOcclusion(m) ? reflectionsAndOcclusion : reflectionsOnly;
        }
        m.needsUpdate = true;
      }
    });
  }

  /** Frees the GPU's side; `update` makes everything again (React may mount a component twice). */
  dispose(): void {
    for (const m of this.lit) {
      m.envMap = null;
      m.needsUpdate = true;
    }
    this.lit.clear();
    this.target?.dispose();
    this.target = undefined;
    this.made = undefined;
    this.frames = 0;
    this.generator.dispose();
    this.geometry.dispose();
    this.material.dispose();
    this.light.dispose();
  }
}

/** Lights the view from the sky and the ground; a child of `SimulationView`. */
export function SkyEnvironment(): ReactNode {
  const world = useWorld();
  const gl = useThree((state) => state.gl);
  const scene = useThree((state) => state.scene);
  const view = useMemo(() => new SkyLightView(gl), [gl]);
  useEffect(() => () => view.dispose(), [view]);
  useFrame(() => {
    const sky = getEnvironment(world)?.sky;
    if (sky !== undefined) {
      const { dayFactor, twilightFactor, nightFactor } = sky;
      view.update({ dayFactor, twilightFactor, nightFactor, sun: sky.sun.directionWorld }, scene);
    }
  });
  return <primitive object={view.light} />;
}
