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
import * as fokker from './aircraft/fokker_ev_stec/renderer.js';
import * as pzlLos from './aircraft/pzl_los/renderer.js';
import type { AircraftId } from './aircraft-select.js';
import type { CockpitPoints } from './cockpit-camera.js';

const COLORS: Readonly<Record<string, string>> = {
  ground: '#5f7a4f',
};

/** A box mesh sized from the entity's `Collider` and coloured by its `Renderable.kind`. */
function BoxRenderer({ entity }: RendererProps): ReactNode {
  const world = useWorld();
  const size = world.get(entity, Collider)?.size ?? { x: 1, y: 1, z: 1 };
  const kind = world.get(entity, Renderable)?.kind ?? '';
  return (
    <mesh>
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

export function createRenderers(aircraft: AircraftId, hooks: RendererHooks): RendererRegistry {
  return {
    ground: BoxRenderer,
    craft: AIRCRAFT_MODULES[aircraft].create(hooks),
  };
}
