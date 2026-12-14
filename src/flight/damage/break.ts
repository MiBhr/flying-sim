// Break check (damage model spec §3–§4): a part whose root load exceeds its ultimate load breaks,
// and takes everything that hangs on it. Pure.

import { vec3Length } from '../math.js';
import type { PartModel } from './parts.js';
import type { RootLoad, Strength } from './strength.js';

/** Every part hanging on `id`, directly or not, parents before children. */
export function descendants(model: PartModel, id: string): readonly string[] {
  const out: string[] = [];
  const visit = (parent: string): void => {
    for (const p of model.parts) {
      if (p.parent === parent) {
        out.push(p.id);
        visit(p.id);
      }
    }
  };
  visit(id);
  return out;
}

/**
 * The part that breaks this step, with its descendants (parents first, none already broken): of
 * the parts past their ultimate load, the one furthest past it. One failure per step: what it
 * sheds relieves the others, which the next step's loads show (load path relief).
 */
export function breaksThisStep(
  model: PartModel,
  strengths: readonly Strength[],
  roots: readonly RootLoad[],
  broken: ReadonlySet<string>,
): readonly string[] {
  let worst = -1;
  let worstShare = 1;
  model.parts.forEach((p, i) => {
    const s = strengths[i];
    const r = roots[i];
    if (broken.has(p.id) || s === undefined || r === undefined) {
      return;
    }
    const share = Math.max(vec3Length(r.forceN) / s.forceN, vec3Length(r.momentNm) / s.momentNm);
    if (share > worstShare) {
      worstShare = share;
      worst = i;
    }
  });
  const part = model.parts[worst];
  if (part === undefined) {
    return [];
  }
  return [part.id, ...descendants(model, part.id).filter((id) => !broken.has(id))];
}
