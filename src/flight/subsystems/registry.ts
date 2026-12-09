// The subsystems of an aircraft, built from its parts (spec §7.3, §7.6). A new engine kind is one
// entry in `ENGINE_FACTORIES`.

import type { Airframe } from '../airframe.js';
import type { EngineKind } from '../fsim.js';
import { createLinkages } from './control-linkage.js';
import { createGear } from './gear.js';
import { createPistonEngine } from './piston-engine.js';
import type { Subsystem } from './subsystem.js';

type EngineFactory = (airframe: Airframe, index: number) => Subsystem<unknown>;

const ENGINE_FACTORIES: Partial<Readonly<Record<EngineKind, EngineFactory>>> = {
  piston_prop: createPistonEngine,
};

/** Order: control linkages, engines (fsim order), landing gear. */
export function createSubsystems(airframe: Airframe): readonly Subsystem<unknown>[] {
  const engines = airframe.engines.map((e) => {
    const factory = ENGINE_FACTORIES[e.fsim.kind];
    if (factory === undefined) {
      throw new Error(`Unsupported engine kind ${e.fsim.kind} (${e.fsim.node})`);
    }
    return factory(airframe, e.index);
  });
  return [...createLinkages(airframe), ...engines, createGear(airframe)];
}
