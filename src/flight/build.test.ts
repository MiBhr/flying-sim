import { describe, expect, it } from 'vitest';
import { FLIGHT_DATA } from '../aircraft/flight-data.js';
import type { Airframe } from './airframe.js';
import { buildAirframe, datcomLiftSlope, flapTau, oswaldFactor } from './build.js';
import { stripAlpha } from './elements/strip.js';
import { parseAircraftFiles } from './load.js';
import { collidersPath, modelPath, readPublicFile } from './test-files.test-helpers.js';

async function airframeOf(id: 'fokker_d7' | 'pzl_los', rigged = true): Promise<Airframe> {
  const files = parseAircraftFiles(
    await readPublicFile(modelPath(id)),
    await readPublicFile(collidersPath(id)),
  );
  const data = FLIGHT_DATA[id];
  if (data === undefined) {
    throw new Error(id);
  }
  const { rigging: _, ...unrigged } = data;
  return buildAirframe(files, rigged ? data : unrigged);
}

const AIRFRAMES = {
  fokker_d7: await airframeOf('fokker_d7'),
  pzl_los: await airframeOf('pzl_los'),
};

describe('empirical helpers', () => {
  it('DATCOM lift slope, A = 6, unswept: 4.528 per rad', () => {
    expect(datcomLiftSlope(6, 0)).toBeCloseTo(4.528, 2);
  });
  it('Oswald factor, A = 6: 0.869', () => {
    expect(oswaldFactor(6)).toBeCloseTo(0.869, 2);
  });
  it('flap effectiveness, 25 % chord: 0.609', () => {
    expect(flapTau(0.25)).toBeCloseTo(0.609, 3);
  });
});

describe.each(['fokker_d7', 'pzl_los'] as const)('strips of %s', (id) => {
  const airframe = AIRFRAMES[id];

  it.each(airframe.fsim.surfaces.map((s) => [s.name, s] as const))(
    '%s: strip areas sum to the panel area and centre on its aerodynamic centre',
    (_name, surface) => {
      const strips = airframe.strips.filter((s) => s.surface === surface.name);
      expect(strips).toHaveLength(4);
      const area = strips.reduce((sum, s) => sum + s.areaM2, 0);
      expect(Math.abs(area - surface.areaM2) / surface.areaM2).toBeLessThan(1e-9);
      const mean = (axis: 'x' | 'y' | 'z'): number =>
        strips.reduce((sum, s) => sum + s.point[axis] * s.areaM2, 0) / area;
      expect(Math.abs(mean('x') - surface.ac.x)).toBeLessThan(0.03 * surface.spanM);
      expect(Math.abs(mean('y') - surface.ac.y)).toBeLessThan(0.03 * surface.spanM);
      expect(Math.abs(mean('z') - surface.ac.z)).toBeLessThan(0.02);
    },
  );

  it('every strip has unit normal ⟂ span and a positive lift slope', () => {
    for (const s of airframe.strips) {
      expect(Math.hypot(s.normal.x, s.normal.y, s.normal.z)).toBeCloseTo(1, 9);
      expect(
        s.normal.x * s.spanDir.x + s.normal.y * s.spanDir.y + s.normal.z * s.spanDir.z,
      ).toBeCloseTo(0, 9);
      expect(s.liftSlope).toBeGreaterThan(1);
    }
  });
});

describe('orientation', () => {
  it('pzl_los fins both have normal +X; wing normals lean inboard with dihedral', async () => {
    // the geometry, before the rigging turns the fins and wings
    const strips = (await airframeOf('pzl_los', false)).strips;
    for (const s of strips.filter((s) => s.kind === 'stab_v')) {
      expect(s.normal.x).toBeCloseTo(1, 9);
    }
    expect(strips.find((s) => s.surface === 'Wing_R')?.normal.x).toBeLessThan(0);
    expect(strips.find((s) => s.surface === 'Wing_L')?.normal.x).toBeGreaterThan(0);
  });

  it('positive incidence tilts the chord leading edge up', () => {
    const strip = AIRFRAMES.fokker_d7.strips.find((s) => s.surface === 'Wing_Lower_R');
    expect(strip?.chordDir.y).toBeGreaterThan(0);
    expect(strip?.chordDir.z).toBeLessThan(0);
  });
});

describe('controls and pairs', () => {
  it('fokker_d7: the upper right aileron covers only outboard strips of its wing', () => {
    const strips = AIRFRAMES.fokker_d7.strips.filter((s) => s.surface === 'Wing_Upper_R');
    const covered = strips.map((s) => s.controls.some((c) => c.control === 'Aileron_Upper_R'));
    expect(covered[0]).toBe(false);
    expect(covered[covered.length - 1]).toBe(true);
    for (const s of strips) {
      for (const c of s.controls) {
        expect(c.fraction).toBeGreaterThan(0);
        expect(c.fraction).toBeLessThanOrEqual(1 + 1e-9);
      }
    }
  });

  it('fokker_d7: upper and lower wings of one side form a biplane pair; pzl_los has none', () => {
    const d7 = AIRFRAMES.fokker_d7.strips.find((s) => s.surface === 'Wing_Upper_L');
    expect(d7?.biplanePartner).toBe('Wing_Lower_L');
    expect(AIRFRAMES.pzl_los.strips.some((s) => s.biplanePartner !== undefined)).toBe(false);
  });

  it('pzl_los: slats mark outer-wing strips only', () => {
    const wing = AIRFRAMES.pzl_los.strips.filter((s) => s.surface === 'Wing_R');
    expect(wing.some((s) => s.slatted)).toBe(true);
    expect(wing[0]?.slatted).toBe(false);
  });

  it('bodies come from the flight data, gear drag tagged', () => {
    expect(AIRFRAMES.pzl_los.bodies.some((b) => b.gearTag)).toBe(true);
    expect(AIRFRAMES.fokker_d7.bodies.length).toBe(3);
  });
});

describe('rigging', () => {
  it('fokker_d7: stabilizer incidence, wing incidence difference and fin offset turn the panels', async () => {
    const files = parseAircraftFiles(
      await readPublicFile(modelPath('fokker_d7')),
      await readPublicFile(collidersPath('fokker_d7')),
    );
    const data = FLIGHT_DATA.fokker_d7;
    if (data === undefined) {
      throw new Error('fokker_d7');
    }
    const { rigging: _, ...unrigged } = data;
    const plain = buildAirframe(files, unrigged);
    const rigged = buildAirframe(files, {
      ...data,
      rigging: {
        stabilizerIncidenceDeg: 2,
        wingIncidenceDifferenceDeg: 1,
        finOffsetDeg: 1.5,
        source: 'test',
      },
    });
    const v = { x: 0, y: 0, z: -50 };
    const deg = (rad: number) => (rad * 180) / Math.PI;
    plain.strips.forEach((s, i) => {
      const r = rigged.strips[i];
      if (r === undefined) {
        throw new Error('strip');
      }
      const d = deg(stripAlpha(r, v) - stripAlpha(s, v));
      const expected =
        s.kind === 'stab_h'
          ? 2
          : s.kind === 'wing'
            ? s.side < 0
              ? 0.5
              : s.side > 0
                ? -0.5
                : 0
            : s.kind === 'stab_v'
              ? 1.5
              : 0;
      expect(d).toBeCloseTo(expected, 6);
    });
  });
});
