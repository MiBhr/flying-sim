import { Object3D, Quaternion, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { loadFiles } from '../flight/airframes.test-helpers.js';
import { EMPTY_OUTPUTS, type FlightOutputs } from '../flight/state.js';
import { animateAircraft } from './animate.js';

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
