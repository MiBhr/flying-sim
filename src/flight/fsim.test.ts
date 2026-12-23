import { describe, expect, it } from 'vitest';
import { parsePhysicsFsim } from './fsim.js';
import { readGlb } from './glb.js';
import { AIRCRAFT_IDS, modelPath, readPublicFile } from './test-files.test-helpers.js';

async function rootExtras(id: string): Promise<Record<string, unknown>> {
  const glb = readGlb(await readPublicFile(modelPath(id)));
  const root = glb.json.nodes.find((n) => n.extras?.fsim !== undefined);
  return { ...(root?.extras ?? {}) };
}

function withFsim(
  extras: Record<string, unknown>,
  change: (doc: Record<string, unknown>) => void,
): unknown {
  const doc = JSON.parse(String(extras.fsim)) as Record<string, unknown>;
  change(doc);
  return { fsim: JSON.stringify(doc) };
}

describe('parsePhysicsFsim', () => {
  it.each(AIRCRAFT_IDS)('parses %s', async (id) => {
    const fsim = parsePhysicsFsim(await rootExtras(id));
    expect(fsim.id).toBe(id);
    expect(fsim.surfaces.length).toBeGreaterThanOrEqual(5);
    expect(fsim.engines.length).toBeGreaterThanOrEqual(1);
    expect(fsim.gear.legs.length).toBeGreaterThanOrEqual(3);
  });

  it('fokker_d7: four wing panels, gap, incidence in radians', async () => {
    const fsim = parsePhysicsFsim(await rootExtras('fokker_d7'));
    expect(fsim.surfaces.filter((s) => s.kind === 'wing')).toHaveLength(4);
    expect(fsim.dimensions.gapM).toBeCloseTo(1.429549, 6);
    const upperR = fsim.surfaces.find((s) => s.name === 'Wing_Upper_R');
    expect(upperR?.incidenceRad).toBeCloseTo((1.6 * Math.PI) / 180, 9);
    expect(fsim.gear.legs.find((l) => l.contact === 'Pt_Gear_Contact_Tail')?.kind).toBe('skid');
  });

  it('pzl_los: two engines, retractable gear, slats, twin fins', async () => {
    const fsim = parsePhysicsFsim(await rootExtras('pzl_los'));
    expect(fsim.engines).toHaveLength(2);
    expect(fsim.gear.retractable).toBe(true);
    expect(fsim.gear.legs[0]?.retract?.retractedRad).toBeCloseTo((-106 * Math.PI) / 180, 9);
    expect(fsim.slats?.nodes).toHaveLength(4);
    expect(fsim.surfaces.filter((s) => s.kind === 'stab_v')).toHaveLength(2);
    expect(fsim.controls.some((c) => c.kind === 'trim_tab')).toBe(true);
  });

  it('names the missing field', async () => {
    const extras = await rootExtras('pzl_los');
    const broken = withFsim(extras, (doc) => {
      const mass = doc.mass as { inertia_kgm2: Record<string, unknown> };
      delete mass.inertia_kgm2.Ixz;
    });
    expect(() => parsePhysicsFsim(broken)).toThrow(/fsim\.mass\.inertia_kgm2\.Ixz/);
  });

  it('rejects another domain', async () => {
    const extras = await rootExtras('pzl_los');
    const boat = withFsim(extras, (doc) => {
      doc.domain = 'boat';
    });
    expect(() => parsePhysicsFsim(boat)).toThrow(/fsim\.domain/);
  });
});
