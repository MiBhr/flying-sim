// Renderer of a piece of debris (damage model spec §7): the part's nodes of the aircraft model,
// placed so that the part's centre of mass sits at the entity's origin.

import { type RendererComponent, type RendererProps, useModel } from '@usf/render';
import { useWorld } from '@usf/ui';
import { type ReactNode, useMemo } from 'react';
import { Debris } from '../flight/damage/debris.js';
import { PART_NODE_GROUPS } from '../flight/damage/part-meshes.js';
import type { Part } from '../flight/damage/parts.js';
import { parsePhysicsFsim } from '../flight/fsim.js';
import { partNodes } from './part-nodes.js';
import { setCraftShadows } from './shadows.js';

/** The debris renderer of one aircraft model (`assetId`), whose parts are `parts`. */
export function createDebrisRenderer(assetId: string, parts: readonly Part[]): RendererComponent {
  // biome-ignore lint/correctness/noComponentHookFactories: called once at startup to build the renderer registry, never during render, so the component identity is stable.
  return function DebrisRenderer({ entity }: RendererProps): ReactNode {
    const world = useWorld();
    const partId = world.get(entity, Debris)?.partId ?? '';
    // its own clone of the model: every node but the part's is hidden
    const model = useModel(assetId);
    const cg = useMemo(() => {
      const keep = new Set(partNodes(model, parts).get(partId) ?? []);
      // the first level of detail, as the aircraft shows it (glTF extras `lod`, `hidden`)
      model.scene.traverse((object) => {
        const extras = object.userData as { lod?: unknown; hidden?: unknown };
        object.visible =
          !(typeof extras.lod === 'number' && extras.lod !== 0) && extras.hidden !== true;
      });
      for (const child of model.node('Aircraft')?.children ?? []) {
        if (!PART_NODE_GROUPS.includes(child.name)) {
          child.visible = false;
        }
      }
      for (const group of PART_NODE_GROUPS) {
        for (const child of model.node(group)?.children ?? []) {
          if (!keep.has(child)) {
            child.visible = false;
          }
        }
      }
      // a still propeller: its blades, not the spinning disc
      for (const e of parsePhysicsFsim(model.extras('Aircraft')).engines) {
        const disc = e.disc === undefined ? undefined : model.node(e.disc);
        if (disc !== undefined) {
          disc.visible = false;
        }
      }
      setCraftShadows(model.scene);
      return parts.find((p) => p.id === partId)?.cg ?? { x: 0, y: 0, z: 0 };
    }, [model, partId]);
    return (
      <group position={[-cg.x, -cg.y, -cg.z]}>
        <primitive object={model.scene} />
      </group>
    );
  };
}
