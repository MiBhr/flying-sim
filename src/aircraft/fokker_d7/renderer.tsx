// Renderer component of the fokker_d7 aircraft (one renderer per aircraft).

import type { Vec3 } from '@usf/core';
import { type RendererComponent, type RendererProps, useModel } from '@usf/render';
import { type ReactNode, useLayoutEffect, useMemo } from 'react';
import type { Part } from '../../flight/damage/parts.js';
import { setCraftShadows } from '../shadows.js';
import { setCraftFiltering } from '../texture-filtering.js';
import { useAircraftAnimation } from '../use-animation.js';
import { AIRCRAFT_ID, bindNodes, MODEL_URL, parseFsim } from './model.js';
import { pointInModel, showLod } from './view.js';

/** Asset id and manifest entry of the visual model. */
export const MODEL_ASSET_ID = AIRCRAFT_ID;
export const MODEL_ASSET = { url: MODEL_URL, type: 'gltf' } as const;

export interface FokkerD7RendererOptions {
  /** Called once the model is loaded, with `Pt_Cam_Chase` in the model frame (m). */
  readonly onFollowCameraPoint?: (offset: Vec3) => void;
  /** Called once the model is loaded, with `Pt_Eye` and `Pt_Head_Pivot` in the model frame (m). */
  readonly onCockpitPoints?: (points: { readonly eye: Vec3; readonly headPivot: Vec3 }) => void;
  /** The airframe's parts (damage model): a broken part's nodes are hidden. */
  readonly parts?: readonly Part[] | undefined;
}

/**
 * The model at the entity's pose (model origin = centre of mass = entity origin). Checks the
 * file's contract on load (`parseFsim`, `bindNodes`) and shows exterior LOD0.
 */
export function createFokkerD7Renderer(options: FokkerD7RendererOptions = {}): RendererComponent {
  const { onFollowCameraPoint, onCockpitPoints, parts } = options;
  // biome-ignore lint/correctness/noComponentHookFactories: called once at startup to build the renderer registry, never during render, so the component identity is stable.
  return function FokkerD7Renderer({ entity }: RendererProps): ReactNode {
    const model = useModel(MODEL_ASSET_ID);
    useAircraftAnimation(model, entity, parts);
    const points = useMemo(() => {
      parseFsim(model.extras('Aircraft'));
      const nodes = bindNodes(model.node);
      showLod(model.scene, 0);
      setCraftShadows(model.scene);
      setCraftFiltering(model.scene);
      return {
        chase: pointInModel(model.scene, nodes.Pt_Cam_Chase, 'Pt_Cam_Chase'),
        eye: pointInModel(model.scene, nodes.Pt_Eye, 'Pt_Eye'),
        headPivot: pointInModel(model.scene, nodes.Pt_Head_Pivot, 'Pt_Head_Pivot'),
      };
    }, [model]);
    useLayoutEffect(() => {
      onFollowCameraPoint?.(points.chase);
      onCockpitPoints?.({ eye: points.eye, headPivot: points.headPivot });
    }, [points]);
    return <primitive object={model.scene} />;
  };
}
