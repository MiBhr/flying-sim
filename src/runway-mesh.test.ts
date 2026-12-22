import { describe, expect, it } from 'vitest';
import { FIELD } from './home.js';
import { RunwayFollower, type RunwayTerrain, runwayGrid } from './runway-mesh.js';

const grid = () => runwayGrid(FIELD);

/** A slope rising to the east; `level` is what is resident. */
function terrain(level: number): RunwayTerrain {
  return {
    tileset: { simulationLevel: 11 },
    peekAt: ({ x }: { x: number }) => ({
      level,
      heightAboveGroundM: -0.01 * x,
      normal: { x: -0.01, y: 1, z: 0 },
    }),
  } as unknown as RunwayTerrain;
}

describe('runway grid', () => {
  it('has the mapped length and width, and the start point on its centreline 30 m in', () => {
    const g = grid();
    expect(g.lengthM).toBeCloseTo(FIELD.runwayLengthM, -1);
    let nearest = { d: Number.POSITIVE_INFINITY, s: 0, t: 0 };
    for (let k = 0; k < g.rows * g.columns; k++) {
      const d = Math.hypot(g.positions[3 * k] as number, g.positions[3 * k + 2] as number);
      if (d < nearest.d) {
        nearest = { d, s: g.along[2 * k] as number, t: g.along[2 * k + 1] as number };
      }
    }
    expect(nearest.d).toBeLessThan(3);
    expect(Math.abs(nearest.s - 30)).toBeLessThan(4);
    expect(Math.abs(nearest.t)).toBeLessThan(3);
  });

  it('its triangles face up', () => {
    const g = grid();
    const p = (v: number) => [g.positions[3 * v] as number, g.positions[3 * v + 2] as number];
    const [a, b, c] = [0, 1, 2].map((i) => p(g.indices[i] as number)) as [
      number[],
      number[],
      number[],
    ];
    const [ax, az] = a as [number, number];
    const [bx, bz] = b as [number, number];
    const [cx, cz] = c as [number, number];
    // y of (b − a) × (c − a)
    expect((bz - az) * (cx - ax) - (bx - ax) * (cz - az)).toBeGreaterThan(0);
  });
});

describe('RunwayFollower', () => {
  it('lies just above the ground, and is done once the ground is at its finest', () => {
    const g = grid();
    const f = new RunwayFollower(g, terrain(11));
    expect(f.follow(g.rows)).toBe(true);
    expect(f.done).toBe(true);
    expect(g.positions[1]).toBeCloseTo(0.01 * (g.positions[0] as number) + 0.02, 3);
  });

  it('keeps looking while only coarse ground is there', () => {
    const g = grid();
    const f = new RunwayFollower(g, terrain(7));
    f.follow(g.rows);
    expect(f.done).toBe(false);
    expect(f.follow(g.rows)).toBe(false);
  });
});
