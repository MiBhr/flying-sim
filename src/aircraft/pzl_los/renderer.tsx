// Renderer component of the pzl_los aircraft (one renderer per aircraft).

import type { Vec3 } from '@usf/core';
import { RigidBody } from '@usf/physics';
import { type RendererComponent, type RendererProps, useModel } from '@usf/render';
import { useFrameCallback, useWorld } from '@usf/ui';
import { LocalTransform } from '@usf/world';
import { type ReactNode, useLayoutEffect, useMemo } from 'react';
import type { Part } from '../../flight/damage/parts.js';
import { AircraftState } from '../../flight/state.js';
import { setCraftShadows } from '../shadows.js';
import { setCraftFiltering } from '../texture-filtering.js';
import { useAircraftAnimation } from '../use-animation.js';
import { animateCockpit } from './cockpit-view.js';
import { instrumentReadings } from './flight-view.js';
import { AIRCRAFT_ID, bindNodes, MODEL_URL, parseFsim } from './model.js';
import { pointInModel, showLod } from './view.js';

/** Asset id and manifest entry of the visual model. */
export const MODEL_ASSET_ID = AIRCRAFT_ID;
export const MODEL_ASSET = { url: MODEL_URL, type: 'gltf' } as const;

export interface PzlLosRendererOptions {
  /** Called once the model is loaded, with `Pt_Cam_Chase` in the model frame (m). */
  readonly onFollowCameraPoint?: (offset: Vec3) => void;
  /** Called once the model is loaded, with `Pt_Eye` and `Pt_Head_Pivot` in the model frame (m). */
  readonly onCockpitPoints?: (points: { readonly eye: Vec3; readonly headPivot: Vec3 }) => void;
  /** The airframe's parts (damage model): a broken part's nodes are hidden. */
  readonly parts?: readonly Part[] | undefined;
}

/**
 * The model at the entity's pose (model origin = centre of mass = entity origin). Checks the
 * file's contract on load (`parseFsim`, `bindNodes`), shows exterior LOD0 and keeps the
 * pilot's controls and instruments, the slats and the automatic tab live.
 */
export function createPzlLosRenderer(options: PzlLosRendererOptions = {}): RendererComponent {
  const { onFollowCameraPoint, onCockpitPoints, parts } = options;
  // biome-ignore lint/correctness/noComponentHookFactories: called once at startup to build the renderer registry, never during render, so the component identity is stable.
  return function PzlLosRenderer({ entity }: RendererProps): ReactNode {
    const world = useWorld();
    const model = useModel(MODEL_ASSET_ID);
    useAircraftAnimation(model, entity, parts);
    const rig = useMemo(() => {
      const fsim = parseFsim(model.extras('Aircraft'));
      const nodes = bindNodes(model.node);
      showLod(model.scene, 0);
      setCraftShadows(model.scene);
      setCraftFiltering(model.scene);
      const eye = pointInModel(model.scene, nodes.Pt_Eye, 'Pt_Eye');
      return {
        fsim,
        nodes,
        chase: pointInModel(model.scene, nodes.Pt_Cam_Chase, 'Pt_Cam_Chase'),
        eye,
        headPivot: pointInModel(model.scene, nodes.Pt_Head_Pivot, 'Pt_Head_Pivot'),
      };
    }, [model]);
    useLayoutEffect(() => {
      onFollowCameraPoint?.(rig.chase);
      onCockpitPoints?.({ eye: rig.eye, headPivot: rig.headPivot });
    }, [rig]);
    useFrameCallback(() => {
      const state = world.get(entity, AircraftState);
      const pose = world.get(entity, LocalTransform);
      const body = world.get(entity, RigidBody);
      if (state !== undefined && pose !== undefined) {
        const readings = instrumentReadings(
          state,
          pose.rotation,
          body?.angularVelocity.y ?? 0,
          new Date(),
        );
        animateCockpit(rig.nodes, rig.fsim, state, readings);
      }
    });
    return <primitive object={model.scene} />;
  };
}
