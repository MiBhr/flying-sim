// What the HUD says about the damage (damage model spec §8), pure: the lost parts and the parts
// nearest to breaking, by plain names.

import type { Part } from '../flight/damage/parts.js';
import type { DamageState } from '../flight/state.js';

/** A part's side from its centre of mass: left of the centre line (−x) is L. */
function side(part: Part | undefined): string {
  const x = part?.cg.x ?? 0;
  return x < -0.1 ? ' L' : x > 0.1 ? ' R' : '';
}

/** A plain name for part `id` (`Wing_Upper_L` → "upper wing L", `Leg_2` → "tail gear"). */
export function partLabel(id: string, parts: readonly Part[]): string {
  const part = parts.find((p) => p.id === id);
  const wing = /^Wing_(Upper|Lower)_/.exec(id);
  switch (part?.kind) {
    case 'wing':
      return `${wing === null ? '' : `${wing[1]?.toLowerCase()} `}wing${side(part)}`;
    case 'stab_h':
      return `tailplane${side(part)}`;
    case 'stab_v':
      return `fin${side(part)}`;
    case 'prop':
      return `propeller ${(part.engineIndex ?? 0) + 1}`;
    case 'nose':
      // a nose part carries the engine; a nacelle part is named for itself
      return /^Nacelle/.test(id) ? `nacelle${side(part)}` : 'engine mount';
    case 'gear':
      return `undercarriage${side(part)}`;
    case 'leg': {
      const s = side(part);
      if (s !== '') {
        return `gear${s}`;
      }
      return part.cg.z > 0 ? 'tail gear' : 'nose gear';
    }
    case 'root':
      return 'fuselage';
    default:
      return id;
  }
}

export interface DamageView {
  /** The lost parts, in the order they broke, comma separated; '' if none. */
  readonly lost: string;
  /** The parts nearest to breaking: their load as a percentage of their strength. */
  readonly nearest: readonly { readonly label: string; readonly percent: number }[];
}

export function damageView(damage: DamageState, parts: readonly Part[]): DamageView {
  return {
    lost: damage.broken.map((id) => partLabel(id, parts)).join(', '),
    nearest: damage.loadShare.map((e) => ({
      label: partLabel(e.id, parts),
      percent: Math.round(e.share * 100),
    })),
  };
}
