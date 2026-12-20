// A feature tile of USF terrain put together by hand, for tests.

import type { FeatureForm, FeatureLayerId, FeatureSet, FeatureTile, TileKey } from '@usf/terrain';

export interface HandFeature {
  readonly layer: FeatureLayerId;
  readonly kind: string;
  readonly geometry: 'line' | 'area' | 'point';
  readonly form?: FeatureForm;
  readonly sizeM?: number;
  /** One ring or line, in tile units (−16384 … 16384, x east, y south). */
  readonly points: readonly (readonly [number, number])[];
}

export function featureTile(key: TileKey, features: readonly HandFeature[]): FeatureTile {
  const kinds = [...new Set(features.map((f) => f.kind))];
  const layers: Partial<Record<FeatureLayerId, FeatureSet>> = {};
  for (const layer of new Set(features.map((f) => f.layer))) {
    const own = features.filter((f) => f.layer === layer);
    const pointStart = [0];
    for (const f of own) {
      pointStart.push((pointStart.at(-1) ?? 0) + f.points.length);
    }
    const points = own.flatMap((f) => f.points);
    layers[layer] = {
      count: own.length,
      kind: Uint8Array.from(own, (f) => kinds.indexOf(f.kind)),
      geometry: Uint8Array.from(own, (f) => ({ line: 1, area: 2, point: 3 })[f.geometry]),
      form: Uint8Array.from(own, (f) => f.form ?? 0),
      sizeM: Float32Array.from(own, (f) => f.sizeM ?? 0),
      ringStart: Uint32Array.from({ length: own.length + 1 }, (_, i) => i),
      pointStart: Uint32Array.from(pointStart),
      x: Int16Array.from(points, (p) => p[0]),
      y: Int16Array.from(points, (p) => p[1]),
    };
  }
  return { key, kinds, layers };
}
