// Renderer component of the mig29 aircraft (one renderer per aircraft).

import type { Vec3 } from '@usf/core';
import { type RendererComponent, type RendererProps, useModel } from '@usf/render';
import { useFrameCallback, useWorld } from '@usf/ui';
import { LocalTransform } from '@usf/world';
import { type ReactNode, useEffect, useLayoutEffect, useMemo, useRef } from 'react';
import type { Part } from '../../flight/damage/parts.js';
import { AircraftState } from '../../flight/state.js';
import { setCraftShadows } from '../shadows.js';
import { setCraftFiltering } from '../texture-filtering.js';
import { useAircraftAnimation } from '../use-animation.js';
import { animateAirframe } from './airframe-view.js';
import { animateCockpit } from './cockpit-view.js';
import { createDisplays, type Displays } from './displays.js';
import { flightView, instrumentReadings } from './flight-view.js';
import { AIRCRAFT_ID, bindNodes, MODEL_URL, parseFsim } from './model.js';
import { pointInModel, showLod } from './view.js';

/** Asset id and manifest entry of the visual model. */
export const MODEL_ASSET_ID = AIRCRAFT_ID;
export const MODEL_ASSET = { url: MODEL_URL, type: 'gltf' } as const;

export interface Mig29RendererOptions {
  /** Called once the model is loaded, with `Pt_Cam_Chase` in the model frame (m). */
  readonly onFollowCameraPoint?: (offset: Vec3) => void;
  /** Called once the model is loaded, with `Pt_Eye` and `Pt_Head_Pivot` in the model frame (m). */
  readonly onCockpitPoints?: (points: { readonly eye: Vec3; readonly headPivot: Vec3 }) => void;
  /** The airframe's parts (damage model): a broken part's nodes are hidden. */
  readonly parts?: readonly Part[] | undefined;
}

/**
 * The model at the entity's pose (model origin = centre of mass = entity origin). Checks the
 * file's contract on load (`parseFsim`, `bindNodes`), shows exterior LOD0 and keeps the cockpit's
 * controls and displays live.
 */
export function createMig29Renderer(options: Mig29RendererOptions = {}): RendererComponent {
  const { onFollowCameraPoint, onCockpitPoints, parts } = options;
  // biome-ignore lint/correctness/noComponentHookFactories: called once at startup to build the renderer registry, never during render, so the component identity is stable.
  return function Mig29Renderer({ entity }: RendererProps): ReactNode {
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
    // in an effect, not in the memo above: it changes the model and has something to dispose of
    const displays = useRef<Displays | undefined>(undefined);
    useEffect(() => {
      const created = createDisplays(model.scene, rig.nodes, rig.eye);
      displays.current = created;
      return () => {
        displays.current = undefined;
        created.dispose();
      };
    }, [model, rig]);
    useFrameCallback(() => {
      const state = world.get(entity, AircraftState);
      const pose = world.get(entity, LocalTransform);
      if (state !== undefined && pose !== undefined) {
        const view = flightView(state, pose.rotation);
        animateAirframe(rig.nodes, rig.fsim, state);
        animateCockpit(rig.nodes, rig.fsim, state.cockpit, instrumentReadings(view, new Date()));
        displays.current?.update(view, pose.rotation);
      }
    });
    return <primitive object={model.scene} />;
  };
}
