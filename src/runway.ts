// The airfield: a strip of mown grass along −Z (the aircraft's ground-start heading), as on the
// grass fields of the biplane era, so the aircraft's movement is easy to see while taxiing,
// taking off and flying low. Lighter than the meadow around it, with darker mowing bands, white
// edge markers every 50 m and a canvas landing T. It is drawn only: the physics and the flight
// model keep the flat ground at GROUND_LEVEL.

export interface RunwaySpec {
  readonly lengthM: number;
  readonly widthM: number;
  /** z of the strip's end behind the ground start, m (the strip runs from here along −Z). */
  readonly nearEndZ: number;
}

/** 800 m × 60 m; the ground start (0, 0) is on the centreline, 60 m from the near end. */
export const RUNWAY: RunwaySpec = { lengthM: 800, widthM: 60, nearEndZ: 60 };

/** An axis-aligned rectangle on the ground: x across the strip, z along it, m. */
export interface RunwayRect {
  readonly centerX: number;
  readonly centerZ: number;
  readonly widthM: number;
  readonly lengthM: number;
}

export interface RunwayMarker extends RunwayRect {
  readonly kind: 'edge' | 'landing_t';
}

export interface RunwayLayout {
  /** The mown grass. */
  readonly surface: RunwayRect;
  /** The darker of the alternating mowing bands (the lighter ones are the surface itself). */
  readonly bands: readonly RunwayRect[];
  /** White: edge markers and the landing T. */
  readonly markers: readonly RunwayMarker[];
}

const BAND_M = 5;
const EDGE_MARKER = { widthM: 1, lengthM: 3, insetM: 1.5, spacingM: 50 };
/** Landing T of canvas strips, left of the centreline beside the ground start (assumed size). */
const LANDING_T = { centerX: -18, stemNearZ: -10, stemLengthM: 10, barWidthM: 10, stripM: 2 };

export function runwayLayout(spec: RunwaySpec): RunwayLayout {
  const { lengthM, widthM, nearEndZ } = spec;
  const centerZ = nearEndZ - lengthM / 2;
  const surface = { centerX: 0, centerZ, widthM, lengthM };

  const bands: RunwayRect[] = [];
  for (let i = 1; i * BAND_M < widthM; i += 2) {
    bands.push({ centerX: -widthM / 2 + (i + 0.5) * BAND_M, centerZ, widthM: BAND_M, lengthM });
  }

  const markers: RunwayMarker[] = [];
  const edgeX = widthM / 2 - EDGE_MARKER.insetM - EDGE_MARKER.widthM / 2;
  const farEndZ = nearEndZ - lengthM;
  for (
    let z = nearEndZ - EDGE_MARKER.spacingM / 2;
    z - EDGE_MARKER.lengthM / 2 >= farEndZ;
    z -= EDGE_MARKER.spacingM
  ) {
    for (const side of [-1, 1]) {
      markers.push({
        kind: 'edge',
        centerX: side * edgeX,
        centerZ: z,
        widthM: EDGE_MARKER.widthM,
        lengthM: EDGE_MARKER.lengthM,
      });
    }
  }

  // stem along the landing direction (−Z), crossbar at its far end
  const t = LANDING_T;
  markers.push({
    kind: 'landing_t',
    centerX: t.centerX,
    centerZ: t.stemNearZ - t.stemLengthM / 2,
    widthM: t.stripM,
    lengthM: t.stemLengthM,
  });
  markers.push({
    kind: 'landing_t',
    centerX: t.centerX,
    centerZ: t.stemNearZ - t.stemLengthM - t.stripM / 2,
    widthM: t.barWidthM,
    lengthM: t.stripM,
  });

  return { surface, bands, markers };
}
