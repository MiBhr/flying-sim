import { Mesh, MeshStandardMaterial, Object3D } from 'three';
import { beforeAll, describe, expect, it } from 'vitest';
import { loadAirframe } from '../../flight/airframes.test-helpers.js';
import { readGlb } from '../../flight/glb.js';
import { initialState } from '../../flight/model.js';
import type { AircraftStateData } from '../../flight/state.js';
import { modelPath, readPublicFile } from '../../flight/test-files.test-helpers.js';
import { animateCockpit, instrumentPosition } from './cockpit-view.js';
import { blowerGear, instrumentReadings, manifoldPressureInHg } from './flight-view.js';
import { type Fsim, type NodeName, parseFsim, REQUIRED_NODES } from './model.js';

const DEG = Math.PI / 180;
const LEVEL = { x: 0, y: 0, z: 0, w: 1 };
const NOON = new Date(2026, 0, 1, 15, 30, 0);
const B25 = await loadAirframe('b25');

const flying = (change: Partial<AircraftStateData['outputs']> = {}): AircraftStateData => {
  const s = initialState(B25, 'air');
  return {
    ...s,
    outputs: { ...s.outputs, altitudeM: 304.8, iasMs: 89.408, gearExtension: 0, ...change },
    subsystems: {
      ...s.subsystems,
      engine_1: { ...(s.subsystems.engine_1 as object), mode: 'running', fuelUsedKg: 90 },
      engine_2: { ...(s.subsystems.engine_2 as object), mode: 'off' },
    },
  };
};

let fsim: Fsim;
beforeAll(async () => {
  const glb = readGlb(await readPublicFile(modelPath('b25')));
  fsim = parseFsim(glb.json.nodes.find((n) => n.name === 'Aircraft')?.extras ?? {});
});

describe('b25 instrument readings', () => {
  it('gives a value for every instrument of the model', () => {
    const r = instrumentReadings(flying(), LEVEL, 0, NOON);
    for (const i of fsim.cockpit.instruments) {
      expect(Number.isFinite(r[i.quantity]), `${i.node}: ${i.quantity}`).toBe(true);
    }
  });

  it('uses the units of the American dials', () => {
    const r = instrumentReadings(flying(), LEVEL, 0, NOON);
    expect(r.airspeed_mph).toBeCloseTo(200, 6);
    expect(r.altitude_ft).toBeCloseTo(1000, 6);
    expect(r.clock_hours).toBeCloseTo(3.5, 9);
    // 1,302 lb of the 2,604 less 198 lb burnt, at 6 lb a gallon
    expect(r.fuel_main_gal_1).toBeCloseTo(184, 0);
    expect(r.fuel_pressure_psi_2).toBe(0);
  });

  it('manifold pressure: 44 inHg at full throttle to the blower’s height, less above, ambient stopped', () => {
    expect(manifoldPressureInHg(true, 1, 0)).toBeCloseTo(44.3, 1);
    expect(manifoldPressureInHg(true, 1, 6000)).toBeLessThan(40);
    expect(manifoldPressureInHg(true, 0, 0)).toBeLessThan(15);
    expect(manifoldPressureInHg(false, 1, 0)).toBeCloseTo(29.9, 1);
    expect([blowerGear(0), blowerGear(4500)]).toEqual([0, 1]);
  });
});

describe('b25 instrumentPosition', () => {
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

describe('b25 animateCockpit', () => {
  const nodes = Object.fromEntries(
    REQUIRED_NODES.map((n) => [
      n,
      n.startsWith('Lamp_') ? new Mesh(undefined, new MeshStandardMaterial()) : new Object3D(),
    ]),
  ) as Record<NodeName, Object3D>;
  const show = (s: AircraftStateData) =>
    animateCockpit(nodes, fsim, s, instrumentReadings(s, LEVEL, 0, NOON));

  it('moves both columns, the levers and the trim wheels, and comes back', () => {
    const s = flying();
    const moved: AircraftStateData = {
      ...s,
      cockpit: {
        ...s.cockpit,
        stick: { pitch: 1, roll: 1 },
        throttle: [0, 1],
        feathered: [true, false],
        trimRoll: 0.5,
        gearLever: 'up',
      },
    };
    show(moved);
    expect(nodes.Ctl_Yoke.rotation.x).toBeCloseTo(13 * DEG, 9);
    expect(nodes.Ctl_Yoke_Wheel_Copilot.rotation.y).toBeCloseTo(-90 * DEG, 9);
    expect(nodes.Ctl_Throttle_1.rotation.x).toBeLessThan(-0.5);
    expect(nodes.Ctl_Throttle_2.rotation.x).toBeCloseTo(0, 9);
    expect(nodes.Ctl_Gear.rotation.x).toBeGreaterThan(0.5);
    expect(nodes.Ctl_Trim_Aileron.rotation.x).toBeCloseTo(-180 * DEG, 9);
    show(moved);
    const pressed = nodes.Ctl_Feather_1.position.z;
    expect(pressed).toBeCloseTo(-0.008, 9);
    show(s);
    expect(nodes.Ctl_Feather_1.position.z).toBe(0);
    expect(nodes.Ctl_Yoke.rotation.x).toBeCloseTo(0, 9);
  });

  it('the green lamps are lit only with the gear down', () => {
    const glow = () =>
      ((nodes.Lamp_Gear_N as Mesh).material as MeshStandardMaterial).emissiveIntensity *
      ((nodes.Lamp_Gear_N as Mesh).material as MeshStandardMaterial).emissive.r;
    show(flying({ gearExtension: 1 }));
    expect(glow()).toBeGreaterThan(0.5);
    show(flying({ gearExtension: 0.5 }));
    expect(glow()).toBe(0);
  });
});
