import { Mesh, MeshStandardMaterial, Object3D } from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { loadAirframe } from '../../flight/airframes.test-helpers.js';
import { readGlb } from '../../flight/glb.js';
import { initialState } from '../../flight/model.js';
import type { AircraftStateData } from '../../flight/state.js';
import { modelPath, readPublicFile } from '../../flight/test-files.test-helpers.js';
import { animateCockpit, instrumentPosition, slatOpening } from './cockpit-view.js';
import { ballPosition, instrumentReadings, manifoldPressureCmHg } from './flight-view.js';
import { type Fsim, type NodeName, parseFsim, REQUIRED_NODES } from './model.js';

const DEG = Math.PI / 180;
const LEVEL = { x: 0, y: 0, z: 0, w: 1 };
const HALF_PAST_THREE = new Date(2026, 0, 1, 15, 30, 0);
const LOS = await loadAirframe('pzl_los');

const flying = (change: Partial<AircraftStateData['outputs']> = {}): AircraftStateData => {
  const s = initialState(LOS, 'air');
  return {
    ...s,
    outputs: {
      ...s.outputs,
      altitudeM: 1000,
      iasMs: 80,
      tasMs: 84,
      rpm: [1125, 0],
      gearExtension: 0,
      ...change,
    },
    subsystems: {
      ...s.subsystems,
      engine_1: { ...(s.subsystems.engine_1 as object), mode: 'running', fuelUsedKg: 94.5 },
      engine_2: { ...(s.subsystems.engine_2 as object), mode: 'off' },
    },
  };
};

let fsim: Fsim;
let ranges: Map<string, { min: number; max: number }>;
beforeAll(async () => {
  const glb = readGlb(await readPublicFile(modelPath('pzl_los')));
  fsim = parseFsim(glb.json.nodes.find((n) => n.name === 'Aircraft')?.extras ?? {});
  const listed = (
    fsim.cockpit as unknown as { controls: { node: string; min: number; max: number }[] }
  ).controls;
  ranges = new Map(listed.map((c) => [c.node, c]));
});

describe('pzl_los instrument readings', () => {
  it('gives a value for every instrument of the model', () => {
    const r = instrumentReadings(flying(), LEVEL, 0, HALF_PAST_THREE);
    for (const i of fsim.cockpit.instruments) {
      expect(Number.isFinite(r[i.quantity]), `${i.node}: ${i.quantity}`).toBe(true);
    }
  });

  it('uses the metric units of the Polish dials, and the crankshaft’s rpm', () => {
    const r = instrumentReadings(flying(), LEVEL, 0, HALF_PAST_THREE);
    expect(r.airspeed_kmh).toBeCloseTo(288, 6);
    expect(r.altitude_m).toBe(1000);
    expect(r.engine_rpm_1).toBeCloseTo(2250, 6);
    expect(r.clock_hours).toBeCloseTo(3.5, 9);
    // a tenth of the 1,246 l burnt
    expect(r.fuel_l).toBeCloseTo(1121.4, 1);
    expect(r.fuel_pressure_2).toBe(0);
    expect(r.air_temperature_c).toBeCloseTo(8.5, 1);
  });

  it('manifold pressure: full to the rated altitude, less above, the outside air’s when stopped', () => {
    expect(manifoldPressureCmHg(true, 1, 0)).toBeCloseTo(97, 6);
    expect(manifoldPressureCmHg(true, 1, 5000)).toBeLessThan(75);
    expect(manifoldPressureCmHg(true, 0, 0)).toBeLessThan(45);
    expect(manifoldPressureCmHg(false, 1, 0)).toBeCloseTo(76, 1);
  });

  it('the ball falls to the low side in a sideslip and is centred without side force', () => {
    const load = (x: number) => [
      { id: 'body', forceBodyN: { x, y: 80_000, z: 0 }, torqueBodyNm: { x: 0, y: 0, z: 0 } },
    ];
    expect(ballPosition(load(0))).toBeCloseTo(0, 9);
    expect(ballPosition(load(-8_000))).toBeGreaterThan(0.2);
    expect(ballPosition(load(80_000))).toBe(-1);
    expect(ballPosition([])).toBe(0);
  });
});

describe('pzl_los instrumentPosition', () => {
  const dial = (wraps: boolean) => ({
    node: 'x',
    quantity: 'q',
    axis: 'Z' as const,
    wraps,
    scale: [
      { value: 0, angle_deg: 0 },
      { value: 10, angle_deg: -360 },
    ],
  });
  it('stops at the end of the scale, or goes round', () => {
    expect(instrumentPosition(dial(false), 12)).toBeCloseTo(-360 * DEG, 9);
    expect(instrumentPosition(dial(true), 12)).toBeCloseTo(-72 * DEG, 9);
    expect(instrumentPosition(dial(true), -2)).toBeCloseTo(-288 * DEG, 9);
  });
});

describe('pzl_los animateCockpit', () => {
  const nodes = Object.fromEntries(
    REQUIRED_NODES.map((n) => [
      n,
      n.startsWith('Lamp_') ? new Mesh(undefined, new MeshStandardMaterial()) : new Object3D(),
    ]),
  ) as Record<NodeName, Object3D>;
  const show = (s: AircraftStateData) =>
    animateCockpit(nodes, fsim, s, instrumentReadings(s, LEVEL, 0, HALF_PAST_THREE));

  it('moves the levers within the ranges of the model file, the throttles open aft', () => {
    const s = flying();
    show({
      ...s,
      cockpit: {
        ...s.cockpit,
        stick: { pitch: 1, roll: 1 },
        pedals: 1,
        throttle: [1, 0],
        rpmLever: [0, 1],
        magnetos: [true, false],
        flapNotch: 3,
        trim: -1,
        trimYaw: -1,
        gearLever: 'up',
      },
    });
    const at = (n: NodeName, axis: 'x' | 'y' = 'x') => nodes[n].rotation[axis] / DEG;
    expect(at('Ctl_Yoke')).toBeCloseTo(ranges.get('Ctl_Yoke')?.max ?? 0, 6);
    expect(at('Ctl_Yoke_Wheel', 'y')).toBeCloseTo(ranges.get('Ctl_Yoke_Wheel')?.min ?? 0, 6);
    expect(at('Ctl_Rudder_Pedals', 'y')).toBeCloseTo(ranges.get('Ctl_Rudder_Pedals')?.max ?? 0, 6);
    for (const n of [
      'Ctl_Throttle_1',
      'Ctl_Throttle_Nose_1',
      'Ctl_Prop_1',
      'Ctl_Mixture_2',
      'Ctl_Flaps',
      'Ctl_Gear',
      'Ctl_Trim_Elevator',
      'Ctl_Trim_Rudder',
    ] as const) {
      expect(at(n), n).toBeCloseTo(ranges.get(n)?.max ?? 0, 6);
    }
    expect(at('Ctl_Throttle_2')).toBeCloseTo(0, 9);
    show(s);
    expect(at('Ctl_Yoke')).toBeCloseTo(0, 9);
  });

  it('draws the slats out near the stall and shuts them again', () => {
    expect(slatOpening(2 * DEG, 80)).toBe(0);
    expect(slatOpening(20 * DEG, 40)).toBe(1);
    expect(slatOpening(20 * DEG, 0)).toBe(0);
    show(flying({ alphaRad: 20 * DEG }));
    expect(nodes.Slat_Outer_R.position.z).toBeCloseTo(-0.085, 9);
    show(flying({ alphaRad: 0 }));
    expect(nodes.Slat_Outer_R.position.z).toBeCloseTo(0, 9);
  });

  it('turns the automatic tab against the elevator', () => {
    show(flying({ deflectionsRad: { Elevator_R: 0.2 } }));
    expect(nodes.Tab_Elevator_R.rotation.x).toBeCloseTo(-0.1, 9);
  });

  it('turns the direction indicator’s card about its upright axis', () => {
    const s = flying();
    animateCockpit(nodes, fsim, s, { heading_deg: 90 });
    expect(nodes.Instr_Gyro_Card.rotation.y).toBeCloseTo(-90 * DEG, 6);
    expect(nodes.Instr_Gyro_Card.rotation.z).toBe(0);
  });

  it('the green lamps are lit only with the gear down', () => {
    const glow = () =>
      ((nodes.Lamp_Gear_L as Mesh).material as MeshStandardMaterial).emissiveIntensity *
      ((nodes.Lamp_Gear_L as Mesh).material as MeshStandardMaterial).emissive.r;
    show(flying({ gearExtension: 1 }));
    expect(glow()).toBeGreaterThan(0.5);
    show(flying({ gearExtension: 0.5 }));
    expect(glow()).toBe(0);
  });
});
