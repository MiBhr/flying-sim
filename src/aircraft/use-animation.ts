// Renderer hook: each frame, moves the model's animated nodes from the entity's flight outputs,
// and shows the damage (spec damage §7): a broken part's nodes are hidden and the model follows
// the centre of mass of what is left.

import type { ModelHandle } from '@usf/render';
import { useFrameCallback, useWorld } from '@usf/ui';
import type { Entity } from '@usf/world';
import { useMemo, useRef } from 'react';
import type { Part } from '../flight/damage/parts.js';
import { parsePhysicsFsim } from '../flight/fsim.js';
import { AircraftState } from '../flight/state.js';
import { animateAircraft, animatedNodes } from './animate.js';
import { partNodes } from './part-nodes.js';
import { createPropDisc } from './prop-disc.js';

export function useAircraftAnimation(
  model: ModelHandle,
  entity: Entity,
  parts?: readonly Part[],
): void {
  const world = useWorld();
  const rig = useMemo(() => {
    const fsim = parsePhysicsFsim(model.extras('Aircraft'));
    const nodes = animatedNodes((n) => model.node(n), fsim);
    return {
      fsim,
      nodes,
      // the spinning propellers drawn as the eye sees them (see prop-disc.ts)
      props: fsim.engines.map((e) => {
        const disc = e.disc === undefined ? undefined : nodes[e.disc];
        const blades = nodes[`${e.node}_Mesh`];
        return disc === undefined || blades === undefined
          ? undefined
          : createPropDisc(disc, blades, e.blades, e.spinSign);
      }),
      byPart: parts === undefined ? new Map() : partNodes(model, parts),
    };
  }, [model, parts]);
  const shown = useRef<{ key: string; visible: Map<object, boolean> }>({
    key: '',
    visible: new Map(),
  });
  useFrameCallback(() => {
    const state = world.get(entity, AircraftState);
    if (state === undefined) {
      return;
    }
    animateAircraft(rig.nodes, state.outputs, rig.fsim, rig.props);
    const { broken, cgShiftBody } = state.damage;
    // the model origin is the whole aircraft's centre of mass; the body follows what is left
    model.scene.position.set(-cgShiftBody.x, -cgShiftBody.y, -cgShiftBody.z);
    const key = broken.join(',');
    if (key === shown.current.key) {
      return;
    }
    // restore what the last damage hid, then hide the parts broken now (a reset hides none)
    for (const [node, visible] of shown.current.visible) {
      (node as { visible: boolean }).visible = visible;
    }
    const hidden = new Map<object, boolean>();
    for (const id of broken) {
      for (const node of rig.byPart.get(id) ?? []) {
        hidden.set(node, node.visible);
        node.visible = false;
      }
    }
    shown.current = { key, visible: hidden };
  });
}
