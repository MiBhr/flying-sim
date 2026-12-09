// Landing gear (spec §6.5, §7.3): down_locked ⇄ retracting / extending ⇄ up_locked, with the
// extension fraction continuous. Fixed gear is always down_locked. Leg forces come from the
// gear-leg element, and only while down_locked.

import type { Airframe } from '../airframe.js';
import type { Subsystem } from './subsystem.js';

export type GearMode = 'down_locked' | 'retracting' | 'up_locked' | 'extending';

export interface GearState {
  readonly mode: GearMode;
  /** 1 down, 0 up. */
  readonly extension: number;
}

export const GEAR_DOWN: GearState = { mode: 'down_locked', extension: 1 };
export const GEAR_UP: GearState = { mode: 'up_locked', extension: 0 };

export function createGear(airframe: Airframe): Subsystem<GearState> {
  const time = airframe.data.gear.retractTimeS;
  return {
    id: 'gear',
    init: () => GEAR_DOWN,
    update: (s, ctx, dt) => {
      if (time === undefined) {
        return GEAR_DOWN;
      }
      const step = dt / time;
      if (ctx.cockpit.gearLever === 'up') {
        const extension = Math.max(0, s.extension - step);
        // tolerance: a whole number of steps of float dt lands a hair off 0
        return extension <= 1e-9 ? GEAR_UP : { mode: 'retracting', extension };
      }
      const extension = Math.min(1, s.extension + step);
      return extension >= 1 - 1e-9 ? GEAR_DOWN : { mode: 'extending', extension };
    },
    steady: (_s, ctx) =>
      time !== undefined && ctx.cockpit.gearLever === 'up' ? GEAR_UP : GEAR_DOWN,
    outputs: (s) => ({ gearExtension: s.extension }),
  };
}
