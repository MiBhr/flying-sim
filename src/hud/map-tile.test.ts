import { describe, expect, it } from 'vitest';
import { featureTile } from '../feature-tile.test-helpers.js';
import { drawFeatures, type MapContext } from './map-tile.js';

/** Writes down what is drawn. */
function recorder(): { ctx: MapContext; log: string[] } {
  const log: string[] = [];
  let path: string[] = [];
  const ctx: MapContext = {
    fillStyle: '',
    strokeStyle: '',
    lineWidth: 0,
    lineCap: 'butt',
    lineJoin: 'miter',
    beginPath: () => {
      path = [];
    },
    moveTo: (x: number, y: number) => {
      path.push(`M${x},${y}`);
    },
    lineTo: (x: number, y: number) => {
      path.push(`L${x},${y}`);
    },
    closePath: () => {
      path.push('Z');
    },
    fill: () => {
      log.push(`fill ${ctx.fillStyle} ${path.join(' ')}`);
    },
    stroke: () => {
      log.push(`stroke ${ctx.strokeStyle} ${ctx.lineWidth} ${path.join(' ')}`);
    },
  };
  return { ctx, log };
}

describe('drawFeatures', () => {
  it('waters under buildings under roads; lines at their width, none thinner than visible', () => {
    const { ctx, log } = recorder();
    const tile = featureTile({ level: 12, x: 0, y: 0 }, [
      {
        layer: 'roads',
        kind: 'motorway',
        geometry: 'line',
        sizeM: 24,
        points: [
          [-16384, 0],
          [16384, 0],
        ],
      },
      {
        layer: 'roads',
        kind: 'track',
        geometry: 'line',
        sizeM: 3,
        points: [
          [0, -16384],
          [0, 0],
        ],
      },
      {
        layer: 'buildings',
        kind: 'house',
        geometry: 'area',
        sizeM: 8,
        points: [
          [0, 0],
          [0, 8192],
          [8192, 8192],
        ],
      },
      {
        layer: 'water',
        kind: 'water',
        geometry: 'area',
        points: [
          [-16384, -16384],
          [-16384, 0],
          [0, 0],
        ],
      },
    ]);
    drawFeatures(ctx, tile, 400, 200, 8);
    expect(log.map((l) => l.replace(/#\w+ /, ''))).toEqual([
      'fill M0,0 L0,100 L200,100 Z',
      'fill M200,100 L200,150 L300,150 Z',
      'stroke 0.8 M200,0 L200,100',
      'stroke 3 M0,100 L400,100',
    ]);
  });
});
