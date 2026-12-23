// Brake parachute: streamed from the tail, it fills within `openingS` and pulls at its attachment
// along the airflow with the drag of its canopy. The line has a weak link: opened too fast, the
// load parts it and the parachute is lost. Nothing else limits its use.

import type { Vec3 } from '@usf/core';
import type { BrakeChuteData } from '../aircraft-data.js';
import type { Airframe } from '../airframe.js';
import { vec3Length, vec3Scale } from '../math.js';
import type { Subsystem, SubsystemContext } from './subsystem.js';

export interface BrakeChuteState {
  readonly mode: 'stowed' | 'open' | 'gone';
  /** Share of the open canopy's drag area, [0, 1]. */
  readonly fill: number;
}

export function createBrakeChute(airframe: Airframe): Subsystem<BrakeChuteState> {
  const d = airframe.data.brakeChute as BrakeChuteData;
  const point = airframe.nodes.get(d.attachNode);
  if (point === undefined) {
    throw new Error(`brake chute: node ${d.attachNode} not found`);
  }
  const pull = (fill: number, ctx: SubsystemContext): Vec3 => {
    const v = ctx.kinematics.velocityBody;
    const area = d.cd * d.areaM2 * fill;
    return vec3Scale(v, -0.5 * ctx.air.densityKgM3 * vec3Length(v) * area);
  };
  return {
    id: 'brake_chute',
    init: () => ({ mode: 'stowed', fill: 0 }),
    update: (s, ctx, dt) => {
      if (s.mode === 'gone' || ctx.cockpit.brakeChute === 'dropped') {
        return { mode: 'gone', fill: 0 };
      }
      if (s.mode === 'stowed' && ctx.cockpit.brakeChute !== 'streamed') {
        return s;
      }
      const fill = Math.min(1, s.fill + dt / d.openingS);
      return vec3Length(pull(fill, ctx)) > d.weakLinkN
        ? { mode: 'gone', fill: 0 }
        : { mode: 'open', fill };
    },
    loads: (s, ctx) => (s.fill === 0 ? [] : [{ force: pull(s.fill, ctx), point }]),
  };
}
