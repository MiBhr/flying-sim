// Renderer hook: each frame, moves the model's animated nodes from the entity's flight outputs.

import type { ModelHandle } from '@usf/render';
import { useFrameCallback, useWorld } from '@usf/ui';
import type { Entity } from '@usf/world';
import { useMemo } from 'react';
import { parsePhysicsFsim } from '../flight/fsim.js';
import { AircraftState } from '../flight/state.js';
import { animateAircraft, animatedNodes } from './animate.js';

export function useAircraftAnimation(model: ModelHandle, entity: Entity): void {
  const world = useWorld();
  const rig = useMemo(() => {
    const fsim = parsePhysicsFsim(model.extras('Aircraft'));
    return { fsim, nodes: animatedNodes((n) => model.node(n), fsim) };
  }, [model]);
  useFrameCallback(() => {
    const state = world.get(entity, AircraftState);
    if (state !== undefined) {
      animateAircraft(rig.nodes, state.outputs, rig.fsim);
    }
  });
}
