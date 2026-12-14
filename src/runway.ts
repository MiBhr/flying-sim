// A grass strip in its airfield's own frame (src/airfields.ts): a strip of mown grass along −Z,
// as on the grass fields of the biplane era, so the aircraft's movement is easy to see while
// taxiing, taking off and flying low. Lighter than the meadow around it, with darker mowing bands
// (along the strip or across it), white edge markers and, at the home field, a canvas landing T.
// It is drawn only: the physics and the flight model keep the flat ground at GROUND_LEVEL.

export interface RunwaySpec {
  readonly lengthM: number;
  readonly widthM: number;
  /** z of the strip's end behind the ground start, m (the strip runs from here along −Z). */
  readonly nearEndZ: number;
}

/** 800 m × 60 m; the ground start (0, 0) is on the centreline, 60 m from the near end. */
export const RUNWAY: RunwaySpec = { lengthM: 800, widthM: 60, nearEndZ: 60 };

/** How a strip is mown and marked. */
export interface RunwayLook {
  readonly surfaceColour: string;
  readonly bandColour: string;
  /** Width of each mowing band, m; the bands run along the strip or across it. */
  readonly band: { readonly widthM: number; readonly direction: 'along' | 'across' };
  /** White edge markers: size and spacing along each edge, m. */
  readonly edgeMarker: {
    readonly widthM: number;
    readonly lengthM: number;
    readonly insetM: number;
    readonly spacingM: number;
  };
  readonly landingT: boolean;
}

/** The home field: 5 m bands along the strip, boards every 50 m, a landing T. */
export const HOME_LOOK: RunwayLook = {
  surfaceColour: '#7c9a5c',
  bandColour: '#6c8a4f',
  band: { widthM: 5, direction: 'along' },
  edgeMarker: { widthM: 1, lengthM: 3, insetM: 1.5, spacingM: 50 },
  landingT: true,
};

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

/** Landing T of canvas strips, left of the centreline beside the ground start (assumed size). */
const LANDING_T = { centerX: -18, stemNearZ: -10, stemLengthM: 10, barWidthM: 10, stripM: 2 };

export function runwayLayout(spec: RunwaySpec, look: RunwayLook = HOME_LOOK): RunwayLayout {
  const { lengthM, widthM, nearEndZ } = spec;
  const centerZ = nearEndZ - lengthM / 2;
  const surface = { centerX: 0, centerZ, widthM, lengthM };
  const edge = look.edgeMarker;
  const bandM = look.band.widthM;

  const bands: RunwayRect[] = [];
  if (look.band.direction === 'along') {
    for (let i = 1; i * bandM < widthM; i += 2) {
      bands.push({ centerX: -widthM / 2 + (i + 0.5) * bandM, centerZ, widthM: bandM, lengthM });
    }
  } else {
    for (let i = 1; (i + 1) * bandM <= lengthM; i += 2) {
      bands.push({ centerX: 0, centerZ: nearEndZ - (i + 0.5) * bandM, widthM, lengthM: bandM });
    }
  }

  const markers: RunwayMarker[] = [];
  const edgeX = widthM / 2 - edge.insetM - edge.widthM / 2;
  const farEndZ = nearEndZ - lengthM;
  for (let z = nearEndZ - edge.spacingM / 2; z - edge.lengthM / 2 >= farEndZ; z -= edge.spacingM) {
    for (const side of [-1, 1]) {
      markers.push({
        kind: 'edge',
        centerX: side * edgeX,
        centerZ: z,
        widthM: edge.widthM,
        lengthM: edge.lengthM,
      });
    }
  }

  if (!look.landingT) {
    return { surface, bands, markers };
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
