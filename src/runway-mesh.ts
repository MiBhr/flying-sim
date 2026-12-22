// The surface of the home field's runway as a grid laid on the terrain (drawn by
// src/runway-surface.tsx): its place, and its heights, which are the terrain's own and follow it as
// finer tiles arrive.

import type { Terrain } from '@usf/terrain';
import type { Field } from './home.js';
import { locationToWorld } from './terrain.js';

/** Grid step along and across the runway, m: well under the terrain's triangles (about 38 m). */
const ALONG_M = 5;
const ACROSS_M = 5;
/** Above the ground, m: hides the difference between this grid's triangles and the terrain's. */
const LIFT_M = 0.02;

export interface RunwayGrid {
  readonly lengthM: number;
  readonly widthM: number;
  /** Vertices along and across. */
  readonly rows: number;
  readonly columns: number;
  /** World positions; y is filled by `follow`. */
  readonly positions: Float32Array;
  readonly normals: Float32Array;
  /** Per vertex: metres along the runway from the start end, and to the right of its centreline. */
  readonly along: Float32Array;
  readonly indices: Uint32Array;
}

export function runwayGrid(field: Pick<Field, 'runway' | 'surface'>): RunwayGrid {
  const { start, far } = field.runway;
  const a = locationToWorld(start.latitudeDeg, start.longitudeDeg);
  const b = locationToWorld(far.latitudeDeg, far.longitudeDeg);
  const lengthM = Math.hypot(b.x - a.x, b.z - a.z);
  const { widthM } = field.surface;
  const ux = (b.x - a.x) / lengthM;
  const uz = (b.z - a.z) / lengthM;
  const rows = Math.ceil(lengthM / ALONG_M) + 1;
  const columns = Math.ceil(widthM / ACROSS_M) + 1;
  const positions = new Float32Array(rows * columns * 3);
  const normals = new Float32Array(rows * columns * 3);
  const along = new Float32Array(rows * columns * 2);
  for (let i = 0; i < rows; i++) {
    const s = (i / (rows - 1)) * lengthM;
    for (let j = 0; j < columns; j++) {
      const t = (j / (columns - 1) - 0.5) * widthM;
      const k = i * columns + j;
      // right of the direction (ux, uz), seen from above with north at −z, is (−uz, ux)
      positions[3 * k] = a.x + ux * s - uz * t;
      positions[3 * k + 2] = a.z + uz * s + ux * t;
      normals[3 * k + 1] = 1;
      along[2 * k] = s;
      along[2 * k + 1] = t;
    }
  }
  const indices = new Uint32Array((rows - 1) * (columns - 1) * 6);
  let n = 0;
  for (let i = 0; i + 1 < rows; i++) {
    for (let j = 0; j + 1 < columns; j++) {
      const k = i * columns + j;
      const up = k + columns;
      for (const v of [k, k + 1, up + 1, k, up + 1, up]) {
        indices[n++] = v;
      }
    }
  }
  return { lengthM, widthM, rows, columns, positions, normals, along, indices };
}

/** What the runway needs of the terrain. */
export type RunwayTerrain = Pick<Terrain, 'peekAt' | 'tileset'>;

/** Lays the grid on the terrain, some rows at a time, until every row is at the finest level. */
export class RunwayFollower {
  private readonly pending: number[];

  constructor(
    private readonly grid: RunwayGrid,
    private readonly terrain: RunwayTerrain,
  ) {
    this.pending = Array.from({ length: grid.rows }, (_, i) => i);
  }

  get done(): boolean {
    return this.pending.length === 0;
  }

  /** Looks at the next `rows` unfinished rows; true when a height has changed. */
  follow(rows: number): boolean {
    const { columns, positions, normals } = this.grid;
    let changed = false;
    for (let n = Math.min(rows, this.pending.length); n > 0; n--) {
      const row = this.pending.shift() as number;
      let final = true;
      for (let j = 0; j < columns; j++) {
        const at = 3 * (row * columns + j);
        const s = this.terrain.peekAt({
          x: positions[at] as number,
          y: 0,
          z: positions[at + 2] as number,
        });
        final &&= s !== undefined && s.level >= this.terrain.tileset.simulationLevel;
        if (s === undefined) {
          continue;
        }
        const y = Math.fround(LIFT_M - s.heightAboveGroundM);
        if (positions[at + 1] !== y) {
          positions[at + 1] = y;
          normals[at] = s.normal.x;
          normals[at + 1] = s.normal.y;
          normals[at + 2] = s.normal.z;
          changed = true;
        }
      }
      if (!final) {
        this.pending.push(row);
      }
    }
    return changed;
  }
}
