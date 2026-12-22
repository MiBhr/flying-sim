// What the controls indicator shows (pure: no rendering): the stick seen from above (forward up,
// right to the right), where the stick keys hold it, the pedals, the throttles and the trim.

import type { CockpitControls } from '../flight/cockpit.js';
import { jetThrottleText } from './engine-readout.js';

export interface Point {
  /** [−1, 1], +1 right. */
  readonly x: number;
  /** [−1, 1], +1 forward (nose down). */
  readonly y: number;
}

export interface ControlsView {
  readonly stick: Point;
  /** Where the stick keys hold the stick, when a stick axis has moved it away from there. */
  readonly held: Point | undefined;
  /** [−1, 1], +1 right pedal forward. */
  readonly pedals: number;
  /** Per engine, [0, 1]. */
  readonly throttle: readonly number[];
  /** [−1, 1], +1 nose up; only with a trim device. */
  readonly trim: number | undefined;
  readonly stickText: string;
  readonly pedalsText: string;
  /** Per engine, joined. */
  readonly throttleText: string;
  /** Only with a trim device. */
  readonly trimText: string | undefined;
}

/** A deflection below this share counts as centred in the text, so it does not flicker. */
const CENTRED = 0.005;

function share(value: number, negative: string, positive: string): string | undefined {
  if (Math.abs(value) < CENTRED) {
    return undefined;
  }
  return `${value < 0 ? negative : positive} ${Math.round(Math.abs(value) * 100)} %`;
}

function above(s: { readonly pitch: number; readonly roll: number }): Point {
  // stick back (pitch +1) is towards the pilot: down on the indicator
  return { x: s.roll, y: 0 - s.pitch };
}

/** `militaryLever`: a jet's lever position of full dry thrust, afterburner above it. */
export function controlsView(
  cockpit: CockpitControls,
  hasTrim: boolean,
  militaryLever?: number,
): ControlsView {
  const { stick, stickHeld } = cockpit;
  const apart =
    Math.abs(stick.pitch - stickHeld.pitch) > CENTRED ||
    Math.abs(stick.roll - stickHeld.roll) > CENTRED;
  const words = [share(stick.pitch, 'fwd', 'back'), share(stick.roll, 'left', 'right')].filter(
    (w) => w !== undefined,
  );
  return {
    stick: above(stick),
    held: apart ? above(stickHeld) : undefined,
    pedals: cockpit.pedals,
    throttle: cockpit.throttle,
    trim: hasTrim ? cockpit.trim : undefined,
    stickText: words.length === 0 ? 'centred' : words.join(' · '),
    pedalsText: share(cockpit.pedals, 'left', 'right') ?? 'centred',
    throttleText: cockpit.throttle
      .map((t) =>
        militaryLever === undefined
          ? `${Math.round(t * 100)} %`
          : jetThrottleText(t, militaryLever),
      )
      .join(' · '),
    trimText: hasTrim ? (share(cockpit.trim, 'nose down', 'nose up') ?? 'neutral') : undefined,
  };
}
