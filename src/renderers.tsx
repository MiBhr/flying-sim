import type { Vec3 } from '@usf/core';
import type {
  AssetManifest,
  RendererComponent,
  RendererProps,
  RendererRegistry,
} from '@usf/render';
import type { ReactNode } from 'react';
import * as albatros from './aircraft/albatros_b2/renderer.js';
import * as b25 from './aircraft/b25/renderer.js';
import * as bristol from './aircraft/bristol_f2b/renderer.js';
import * as cessna172 from './aircraft/cessna172/renderer.js';
import { createDebrisRenderer } from './aircraft/debris-renderer.js';
import * as f35 from './aircraft/f35/renderer.js';
import * as fa50 from './aircraft/fa50/renderer.js';
import * as fokkerD7 from './aircraft/fokker_d7/renderer.js';
import * as fokker from './aircraft/fokker_ev_stec/renderer.js';
import * as mig29 from './aircraft/mig29/renderer.js';
import * as pzlLos from './aircraft/pzl_los/renderer.js';
import type { AircraftId } from './aircraft-select.js';
import type { CockpitPoints } from './cockpit-camera.js';
import { DEBRIS_KIND } from './flight/damage/debris.js';
import type { Part } from './flight/damage/parts.js';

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
  f35: {
    assetId: f35.MODEL_ASSET_ID,
    asset: f35.MODEL_ASSET,
    create: (hooks) => f35.createF35Renderer(hooks),
  },
  fa50: {
    assetId: fa50.MODEL_ASSET_ID,
    asset: fa50.MODEL_ASSET,
    create: (hooks) => fa50.createFa50Renderer(hooks),
  },
  mig29: {
    assetId: mig29.MODEL_ASSET_ID,
    asset: mig29.MODEL_ASSET,
    create: (hooks) => mig29.createMig29Renderer(hooks),
  },
  cessna172: {
    assetId: cessna172.MODEL_ASSET_ID,
    asset: cessna172.MODEL_ASSET,
    create: (hooks) => cessna172.createCessna172Renderer(hooks),
  },
  b25: {
    assetId: b25.MODEL_ASSET_ID,
    asset: b25.MODEL_ASSET,
    create: (hooks) => b25.createB25Renderer(hooks),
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
    craft: craftOverlay === undefined ? model : withOverlay(model, craftOverlay),
  };
}
