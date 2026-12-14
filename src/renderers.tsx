import type { Vec3 } from '@usf/core';
import { Collider } from '@usf/physics';
import {
  type AssetManifest,
  Renderable,
  type RendererComponent,
  type RendererProps,
  type RendererRegistry,
} from '@usf/render';
import { useWorld } from '@usf/ui';
import type { ReactNode } from 'react';
import * as albatros from './aircraft/albatros_b2/renderer.js';
import * as bristol from './aircraft/bristol_f2b/renderer.js';
import { createDebrisRenderer } from './aircraft/debris-renderer.js';
import * as fokkerD7 from './aircraft/fokker_d7/renderer.js';
import * as fokker from './aircraft/fokker_ev_stec/renderer.js';
import * as pzlLos from './aircraft/pzl_los/renderer.js';
import type { AircraftId } from './aircraft-select.js';
import { AIRFIELDS } from './airfields.js';
import type { CockpitPoints } from './cockpit-camera.js';
import { DEBRIS_KIND } from './flight/damage/debris.js';
import type { Part } from './flight/damage/parts.js';
import { createRunwayRenderer, GROUND_RENDER_ORDER } from './runway-renderer.js';
import { runwayKind } from './scene.js';
import { SceneryRenderer } from './scenery-renderer.js';

const COLORS: Readonly<Record<string, string>> = {
  ground: '#5f7a4f',
};

/**
 * A box mesh sized from the entity's `Collider` and coloured by its `Renderable.kind`; it receives
 * the Sun's shadow (USF ADR 0017). Drawn before the grass strip, which is a decal on it.
 */
function BoxRenderer({ entity }: RendererProps): ReactNode {
  const world = useWorld();
  const size = world.get(entity, Collider)?.size ?? { x: 1, y: 1, z: 1 };
  const kind = world.get(entity, Renderable)?.kind ?? '';
  return (
    <mesh receiveShadow renderOrder={GROUND_RENDER_ORDER}>
      <boxGeometry args={[size.x, size.y, size.z]} />
      <meshStandardMaterial color={COLORS[kind] ?? '#9aa0a6'} />
    </mesh>
  );
}

export interface RendererHooks {
  /** The craft model's follow camera point (m, model frame), once the model is loaded. */
  readonly onFollowCameraPoint: (offset: Vec3) => void;
  /** The craft model's pilot eye and head pivot (m, model frame), once the model is loaded. */
  readonly onCockpitPoints: (points: CockpitPoints) => void;
  /** The airframe's parts, if it has a damage model: broken parts and their debris are drawn. */
  readonly parts?: readonly Part[] | undefined;
}

interface AircraftModule {
  readonly assetId: string;
  readonly asset: AssetManifest[string];
  readonly create: (hooks: RendererHooks) => RendererComponent;
}

const AIRCRAFT_MODULES: Readonly<Record<AircraftId, AircraftModule>> = {
  fokker_ev_stec: {
    assetId: fokker.MODEL_ASSET_ID,
    asset: fokker.MODEL_ASSET,
    create: (hooks) => fokker.createFokkerRenderer(hooks),
  },
  albatros_b2: {
    assetId: albatros.MODEL_ASSET_ID,
    asset: albatros.MODEL_ASSET,
    create: (hooks) => albatros.createAlbatrosRenderer(hooks),
  },
  fokker_d7: {
    assetId: fokkerD7.MODEL_ASSET_ID,
    asset: fokkerD7.MODEL_ASSET,
    create: (hooks) => fokkerD7.createFokkerD7Renderer(hooks),
  },
  bristol_f2b: {
    assetId: bristol.MODEL_ASSET_ID,
    asset: bristol.MODEL_ASSET,
    create: (hooks) => bristol.createBristolF2BRenderer(hooks),
  },
  pzl_los: {
    assetId: pzlLos.MODEL_ASSET_ID,
    asset: pzlLos.MODEL_ASSET,
    create: (hooks) => pzlLos.createPzlLosRenderer(hooks),
  },
};

/** The asset manifest of one aircraft: only its model is loaded. */
export function assetsFor(aircraft: AircraftId): AssetManifest {
  const m = AIRCRAFT_MODULES[aircraft];
  return { [m.assetId]: m.asset };
}

/** The aircraft's model, and over it in the same frame `Overlay` (e.g. the force vectors). */
function withOverlay(Model: RendererComponent, Overlay: RendererComponent): RendererComponent {
  return function CraftWithOverlay(props: RendererProps): ReactNode {
    return (
      <>
        <Model {...props} />
        <Overlay {...props} />
      </>
    );
  };
}

export function createRenderers(
  aircraft: AircraftId,
  hooks: RendererHooks,
  craftOverlay?: RendererComponent,
): RendererRegistry {
  const module = AIRCRAFT_MODULES[aircraft];
  const model = module.create(hooks);
  return {
    ...(hooks.parts === undefined
      ? {}
      : { [DEBRIS_KIND]: createDebrisRenderer(module.assetId, hooks.parts) }),
    ground: BoxRenderer,
    ...Object.fromEntries(AIRFIELDS.map((a) => [runwayKind(a.id), createRunwayRenderer(a)])),
    scenery: SceneryRenderer,
    craft: craftOverlay === undefined ? model : withOverlay(model, craftOverlay),
  };
}
