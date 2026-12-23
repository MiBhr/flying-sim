import { Object3D, Quaternion, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { loadFiles } from '../flight/airframes.test-helpers.js';
import { EMPTY_OUTPUTS, type FlightOutputs } from '../flight/state.js';
import { animateAircraft, animatedNodes } from './animate.js';

const { fsim } = await loadFiles('fokker_d7');

function nodesFor(names: readonly string[]): Record<string, Object3D> {
  return Object.fromEntries(names.map((n) => [n, new Object3D()]));
}

const aileron = fsim.controls.find((c) => c.kind === 'aileron');
const engine = fsim.engines[0];
if (aileron === undefined || engine === undefined || engine.disc === undefined) {
  throw new Error('fixture');
}
const names = [aileron.node, engine.node, engine.disc, `${engine.node}_Mesh`];

describe('animateAircraft', () => {
  it('aileron output 0.2 rad turns its pivot 0.2 rad about local X from its rest pose', () => {
    const nodes = nodesFor(names);
    const pivot = nodes[aileron.node];
    if (pivot === undefined) {
      throw new Error('pivot');
    }
    const rest = new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), 0.3);
    pivot.quaternion.copy(rest);
    const outputs: FlightOutputs = { ...EMPTY_OUTPUTS, deflectionsRad: { [aileron.node]: 0.2 } };
    animateAircraft(nodes, outputs, fsim);
    animateAircraft(nodes, outputs, fsim); // not cumulative
    const expected = rest
      .clone()
      .multiply(new Quaternion().setFromAxisAngle(new Vector3(1, 0, 0), 0.2));
    expect(pivot.quaternion.angleTo(expected)).toBeLessThan(1e-6);
  });

  it('propeller disc shows above 300 rpm and the blades hide', () => {
    const nodes = nodesFor(names);
    const disc = nodes[engine.disc ?? ''];
    const blades = nodes[`${engine.node}_Mesh`];
    animateAircraft(nodes, { ...EMPTY_OUTPUTS, rpm: [250], shaftAngleRad: [1] }, fsim);
    expect(disc?.visible).toBe(false);
    expect(blades?.visible).toBe(true);
    animateAircraft(nodes, { ...EMPTY_OUTPUTS, rpm: [1200], shaftAngleRad: [1] }, fsim);
    expect(disc?.visible).toBe(true);
    expect(blades?.visible).toBe(false);
  });

  it('propeller turns about local Z by spinSign × shaft angle', () => {
    const nodes = nodesFor(names);
    animateAircraft(nodes, { ...EMPTY_OUTPUTS, rpm: [100], shaftAngleRad: [0.7] }, fsim);
    const expected = new Quaternion().setFromAxisAngle(new Vector3(0, 0, 1), engine.spinSign * 0.7);
    expect(nodes[engine.node]?.quaternion.angleTo(expected)).toBeLessThan(1e-6);
  });
});

describe('animateAircraft, jet', async () => {
  const jet = (await loadFiles('fa50')).fsim;
  const lookup = new Map<string, Object3D>();
  const nodes = animatedNodes((n) => {
    const node = lookup.get(n) ?? new Object3D();
    lookup.set(n, node);
    return node;
  }, jet);
  const angle = (n: string) => 2 * Math.acos(Math.min(1, Math.abs(nodes[n]?.quaternion.w ?? 0)));
  const DEG = Math.PI / 180;

  it('gear up: legs folded, doors shut; down: legs out, doors open before them', () => {
    animateAircraft(nodes, { ...EMPTY_OUTPUTS, gearExtension: 0 }, jet);
    expect(angle('Gear_Door_Main_R')).toBeCloseTo(0, 6);
    expect(angle('Gear_Nose')).toBeGreaterThan(80 * DEG);
    animateAircraft(nodes, { ...EMPTY_OUTPUTS, gearExtension: 0.25 }, jet);
    expect(angle('Gear_Door_Main_R')).toBeCloseTo(66 * DEG, 3);
    expect(angle('Gear_Nose')).toBeGreaterThan(50 * DEG);
    animateAircraft(nodes, { ...EMPTY_OUTPUTS, gearExtension: 1 }, jet);
    expect(angle('Gear_Nose')).toBeCloseTo(0, 6);
  });

  it('the afterburner shows its flame, the nozzle opens, the nose wheel steers', () => {
    animateAircraft(nodes, { ...EMPTY_OUTPUTS, afterburner: [0], nozzle: [0] }, jet);
    expect(nodes.Afterburner_Flame_Mesh?.visible).toBe(false);
    expect(angle('Nozzle_Petal_05')).toBeCloseTo(0, 6);
    animateAircraft(nodes, { ...EMPTY_OUTPUTS, afterburner: [1], nozzle: [1], steerRad: 0.3 }, jet);
    expect(nodes.Afterburner_Flame_Mesh?.visible).toBe(true);
    expect(nodes.Afterburner_Flame_Mesh?.scale.z).toBeCloseTo(1, 9);
    expect(angle('Nozzle_Petal_05')).toBeCloseTo(10.5 * DEG, 3);
    // to the right: negative about the leg's upward axis
    expect(nodes.Nose_Steer?.quaternion.x).toBeLessThan(0);
    expect(angle('Nose_Steer')).toBeCloseTo(0.3, 6);
  });
});

describe('animateAircraft, sliding legs and doors that shut again (b25)', async () => {
  const bomber = (await loadFiles('b25')).fsim;
  const lookup = new Map<string, Object3D>();
  const nodes = animatedNodes((n) => {
    const node = lookup.get(n) ?? new Object3D();
    lookup.set(n, node);
    return node;
  }, bomber);
  const angle = (n: string) => 2 * Math.acos(Math.min(1, Math.abs(nodes[n]?.quaternion.w ?? 0)));

  it('the wheel well doors open for the legs and shut behind them, down as well as up', () => {
    const at = (gearExtension: number) => {
      animateAircraft(nodes, { ...EMPTY_OUTPUTS, gearExtension }, bomber);
      return angle('Gear_Door_Wheel_R');
    };
    expect(at(0)).toBeCloseTo(0, 6);
    expect(at(0.5)).toBeGreaterThan(1.5);
    expect(at(1)).toBeCloseTo(0, 6);
  });

  it('a compressed leg slides up by its compression, from its rest place and not cumulatively', () => {
    const oleo = nodes.Gear_Oleo_Main_R;
    const i = bomber.gear.legs.findIndex((l) => l.oleo?.node === 'Gear_Oleo_Main_R');
    const y0 = oleo?.position.y ?? Number.NaN;
    const gearCompressionM = bomber.gear.legs.map((_, k) => (k === i ? 0.12 : 0));
    const outputs = { ...EMPTY_OUTPUTS, gearExtension: 1, gearCompressionM };
    animateAircraft(nodes, outputs, bomber);
    animateAircraft(nodes, outputs, bomber);
    expect((oleo?.position.y ?? 0) - y0).toBeCloseTo(0.12, 6);
  });
});
