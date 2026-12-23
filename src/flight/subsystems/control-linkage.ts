// Control linkages (spec §7.3): one per control kind. The cockpit sets a target deflection; the
// surfaces move towards it at a rate limit. Signs: roll +1 right wing down, pitch +1 nose up,
// yaw +1 nose right; fsim maps a surface command c to `c · command_sign` of its `positive` sense.

import type { Airframe } from '../airframe.js';
import type { CockpitControls } from '../cockpit.js';
import type { ControlKind, FsimControl } from '../fsim.js';
import type { Subsystem } from './subsystem.js';

export interface LinkageState {
  readonly deflectionsRad: Readonly<Record<string, number>>;
}

const DEG = Math.PI / 180;
const DEFAULT_STICK_RATE_DEG_S = 120;
const DEFAULT_FLAP_RATE_DEG_S = 10;
/** Share of the elevator travel a full trim input moves its neutral (assumed). */
const TRIM_ELEVATOR_SHARE = 0.3;
/** The same for the ailerons and rudders of an aircraft with trim in those axes (assumed). */
const TRIM_ROLL_SHARE = 0.3;
const TRIM_YAW_SHARE = 0.5;

const KINDS: readonly ControlKind[] = [
  'aileron',
  'elevator',
  'rudder',
  'flap',
  'trim_tab',
  'aileron_tab',
  'rudder_tab',
  'flaperon',
  'leading_edge_flap',
  'airbrake',
];

function clamp(v: number, lo: number, hi: number): number {
  return Math.min(hi, Math.max(lo, v));
}

/** Surface command in [−1, 1] (positive = the fsim `positive` sense) → radians within its travel. */
function toRadians(c: FsimControl, command: number): number {
  const s = clamp(command, -1, 1);
  return s >= 0 ? s * c.maxRad : -s * c.minRad;
}

/** Target of a surface that the flight control system moves, from its commands. */
function computedTargetRad(c: FsimControl, outputs: Readonly<Record<string, number>>): number {
  const command = (name: string) => outputs[`command:${name}`] ?? 0;
  const rad =
    c.kind === 'flaperon'
      ? // roll: right trailing edge up, left down for a right roll; droop: both down
        command('droop') - command('brake_flaperon') - command('roll') * c.commandSign
      : c.kind === 'rudder'
        ? // speedbrake: each trailing edge outboard, right (negative) on the right side
          command('rudder') - command('brake_rudder') * Math.sign(c.hinge[0].x)
        : c.kind === 'elevator'
          ? // roll: right trailing edge up, left down for a right roll
            command('elevator') - command('tail_roll') * Math.sign(c.hinge[0].x)
          : command(c.kind);
  return clamp(rad, c.minRad, c.maxRad);
}

function targetRad(
  c: FsimControl,
  cockpit: CockpitControls,
  airframe: Airframe,
  outputs: Readonly<Record<string, number>>,
): number {
  if (airframe.data.flyByWire !== undefined) {
    return computedTargetRad(c, outputs);
  }
  switch (c.kind) {
    case 'aileron':
      return toRadians(
        c,
        -(cockpit.stick.roll + TRIM_ROLL_SHARE * (cockpit.trimRoll ?? 0)) * c.commandSign,
      );
    case 'elevator':
      return toRadians(
        c,
        -(cockpit.stick.pitch + TRIM_ELEVATOR_SHARE * cockpit.trim) * c.commandSign,
      );
    case 'rudder':
      return toRadians(
        c,
        -(cockpit.pedals + TRIM_YAW_SHARE * (cockpit.trimYaw ?? 0)) * c.commandSign,
      );
    case 'trim_tab':
      // the tab trails opposite to the elevator bias it holds
      return toRadians(c, cockpit.trim * c.commandSign);
    case 'aileron_tab':
      return toRadians(c, (cockpit.trimRoll ?? 0) * c.commandSign);
    case 'rudder_tab':
      return toRadians(c, (cockpit.trimYaw ?? 0) * c.commandSign);
    case 'flap': {
      const notch = airframe.data.flaps?.notchesDeg[cockpit.flapNotch] ?? 0;
      return clamp(notch * DEG, c.minRad, c.maxRad);
    }
    default:
      return c.restRad;
  }
}

function createLinkage(airframe: Airframe, kind: ControlKind): Subsystem<LinkageState> {
  const controls = airframe.controls.filter((c) => c.kind === kind);
  const computed = airframe.data.flyByWire?.ratesDegS as
    | Readonly<Partial<Record<ControlKind, number>>>
    | undefined;
  const rateDegS =
    computed?.[kind] ??
    (kind === 'flap'
      ? (airframe.data.linkages?.flapRateDegS ?? DEFAULT_FLAP_RATE_DEG_S)
      : (airframe.data.linkages?.stickRateDegS ?? DEFAULT_STICK_RATE_DEG_S));
  const rate = rateDegS * DEG;
  return {
    id: `linkage_${kind}`,
    init: () => ({
      deflectionsRad: Object.fromEntries(controls.map((c) => [c.node, c.restRad])),
    }),
    update: (state, ctx, dt) => ({
      deflectionsRad: Object.fromEntries(
        controls.map((c) => {
          const now = state.deflectionsRad[c.node] ?? c.restRad;
          const step = clamp(
            targetRad(c, ctx.cockpit, airframe, ctx.outputs) - now,
            -rate * dt,
            rate * dt,
          );
          return [c.node, now + step];
        }),
      ),
    }),
    steady: (_state, ctx) => ({
      deflectionsRad: Object.fromEntries(
        controls.map((c) => [c.node, targetRad(c, ctx.cockpit, airframe, ctx.outputs)]),
      ),
    }),
    outputs: (state) =>
      Object.fromEntries(
        Object.entries(state.deflectionsRad).map(([node, rad]) => [`deflection:${node}`, rad]),
      ),
  };
}

/** One linkage per control kind present on the aircraft, in a fixed kind order. */
export function createLinkages(airframe: Airframe): Subsystem<LinkageState>[] {
  return KINDS.filter((k) => airframe.controls.some((c) => c.kind === k)).map((k) =>
    createLinkage(airframe, k),
  );
}
