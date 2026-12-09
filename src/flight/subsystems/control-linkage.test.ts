import { describe, expect, it } from 'vitest';
import { loadAirframe } from '../airframes.test-helpers.js';
import { isa } from '../atmosphere.js';
import { type CockpitControls, initialCockpit } from '../cockpit.js';
import { createLinkages, type LinkageState } from './control-linkage.js';
import type { Subsystem, SubsystemContext } from './subsystem.js';

const D7 = await loadAirframe('fokker_d7');
const LOS = await loadAirframe('pzl_los');
const DEG = Math.PI / 180;

function context(cockpit: CockpitControls): SubsystemContext {
  return {
    cockpit,
    kinematics: {
      velocityBody: { x: 0, y: 0, z: -50 },
      omegaBody: { x: 0, y: 0, z: 0 },
      altitudeM: 1000,
    },
    air: isa(1000),
    airspeedMs: 50,
    outputs: {},
  };
}

function run(
  linkage: Subsystem<LinkageState>,
  state: LinkageState,
  cockpit: CockpitControls,
  seconds: number,
): LinkageState {
  let s = state;
  const steps = Math.round(seconds * 600);
  for (let i = 0; i < steps; i++) {
    s = linkage.update(s, context(cockpit), 1 / 600);
  }
  return s;
}

function linkageOf(airframe: typeof D7, kind: string): Subsystem<LinkageState> {
  const l = createLinkages(airframe).find((x) => x.id === `linkage_${kind}`);
  if (l === undefined) {
    throw new Error(kind);
  }
  return l;
}

describe('control linkages', () => {
  const cockpit = initialCockpit(LOS, 'air');

  it('roll +1: right aileron trailing edge up to min, left down to max, at 120°/s', () => {
    const ail = linkageOf(LOS, 'aileron');
    const held = { ...cockpit, stick: { pitch: 0, roll: 1 } };
    const after = run(ail, ail.init(LOS), held, 0.1);
    expect(after.deflectionsRad.Aileron_R).toBeCloseTo(-12 * DEG, 9);
    expect(after.deflectionsRad.Aileron_L).toBeCloseTo(12 * DEG, 9);
    const end = run(ail, after, held, 1);
    expect(end.deflectionsRad.Aileron_R).toBeCloseTo(-28 * DEG, 6);
    expect(end.deflectionsRad.Aileron_L).toBeCloseTo(14 * DEG, 6);
    expect(ail.outputs?.(end)['deflection:Aileron_R']).toBeCloseTo(-28 * DEG, 6);
  });

  it('pitch +1: elevators trailing edge up; yaw +1: rudder trailing edge right (negative)', () => {
    const elev = linkageOf(D7, 'elevator');
    const rud = linkageOf(D7, 'rudder');
    const c = { ...initialCockpit(D7, 'air'), stick: { pitch: 1, roll: 0 }, pedals: 1 };
    const e = run(elev, elev.init(D7), c, 1);
    expect(e.deflectionsRad.Elevator_R).toBeCloseTo(-25 * DEG, 6);
    expect(e.deflectionsRad.Elevator_L).toBeCloseTo(-25 * DEG, 6);
    expect(run(rud, rud.init(D7), c, 1).deflectionsRad.Rudder).toBeCloseTo(-30 * DEG, 6);
  });

  it('flaps follow the notch at the flap rate', () => {
    const flap = linkageOf(LOS, 'flap');
    const c = { ...cockpit, flapNotch: 3 };
    const s = run(flap, flap.init(LOS), c, 1);
    expect(s.deflectionsRad.Flap_Inner_R).toBeCloseTo(8 * DEG, 9);
    expect(run(flap, s, c, 20).deflectionsRad.Flap_Outer_L).toBeCloseTo(60 * DEG, 6);
  });

  it('nose-up trim biases the elevator up and the tab down', () => {
    const elev = linkageOf(LOS, 'elevator');
    const tab = linkageOf(LOS, 'trim_tab');
    const c = { ...cockpit, trim: 1 };
    expect(run(elev, elev.init(LOS), c, 2).deflectionsRad.Elevator_R).toBeLessThan(0);
    expect(run(tab, tab.init(LOS), c, 2).deflectionsRad.Trim_Elevator_R).toBeGreaterThan(0);
  });

  it('fokker_d7 has no flap or trim linkage', () => {
    expect(createLinkages(D7).map((l) => l.id)).toEqual([
      'linkage_aileron',
      'linkage_elevator',
      'linkage_rudder',
    ]);
  });
});
