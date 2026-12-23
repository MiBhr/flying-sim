// Flight data of the MiG-29 9-12A (two Klimov RD-33): only what the geometry in `extras.fsim`
// cannot give. Most of it is read from the charts of the type's own aerodynamics textbook; every
// value names its source, and what no public source gives is marked "assumed", with the reason.

import type { AircraftFlightData, TurbofanData } from '../../flight/aircraft-data.js';

const BOOK =
  '"Practical aerodynamics of the MiG-29" (Soviet Air Force textbook, in Russian; scan on airwar.ru, page numbers of the book)';

/** Kilograms-force of both engines together → N of one. */
const perEngine = (rows: readonly (readonly [number, number])[]) =>
  rows.map(([mach, kgf]) => [mach, (kgf * 9.80665) / 2] as const);

/** Installed thrust of the pair at full dry power and full afterburner, kgf. */
const INSTALLED: NonNullable<TurbofanData['installed']> = [
  {
    altitudeM: 0,
    dry: perEngine([
      [0.15, 7600],
      [0.4, 8000],
      [0.6, 8800],
      [0.8, 9600],
      [0.9, 9900],
      [1, 9200],
    ]),
    max: perEngine([
      [0.08, 13_300],
      [0.25, 13_650],
      [0.5, 15_350],
      [0.75, 17_900],
      [0.9, 19_900],
      [1, 21_100],
      [1.2, 22_800],
    ]),
  },
  {
    altitudeM: 5000,
    dry: perEngine([
      [0.15, 3900],
      [0.4, 4100],
      [0.6, 4800],
      [0.8, 5700],
      [0.92, 6050],
      [1, 5700],
    ]),
    max: perEngine([
      [0.15, 6900],
      [0.5, 9150],
      [0.75, 10_900],
      [1, 13_200],
      [1.25, 16_100],
      [1.5, 19_000],
      [1.75, 21_600],
    ]),
  },
  {
    altitudeM: 11_000,
    dry: perEngine([
      [0.4, 1700],
      [0.7, 2000],
      [1, 2650],
    ]),
    max: perEngine([
      [0.4, 3400],
      [0.75, 4700],
      [1, 6350],
      [1.25, 8200],
      [1.5, 11_000],
      [1.75, 13_400],
      [2, 14_500],
      [2.35, 14_600],
    ]),
  },
  {
    altitudeM: 15_000,
    // the chart's 14 500 m, scaled with the air pressure
    dry: perEngine([
      [0.4, 924],
      [0.7, 1063],
      [1, 1340],
    ]),
    max: perEngine([
      [0.67, 2200],
      [1, 3100],
      [1.25, 4350],
      [1.5, 5650],
      [2, 7950],
      [2.35, 9050],
    ]),
  },
];

const RD33: TurbofanData = {
  kind: 'turbofan_afterburning',
  dryThrustN: 49_400,
  maxThrustN: 81_400,
  throttleRatio: 1.05,
  dryTsfc: 2.09e-5,
  maxTsfc: 5.22e-5,
  fuelKg: 1650,
  captureAreaM2: 0.45,
  rpmRated: 11_000,
  rotatingInertiaKgM2: 5,
  idleSpeed: 0.7,
  idleThrust: 0.036,
  spoolUpS: 4,
  militaryLever: 0.8,
  start: { starterSpeed: 0.25, lightSpeed: 0.18, timeoutS: 60 },
  installed: INSTALLED,
  source: `airwar.ru, "MiG-29": 8300 kgf (81.4 kN) with afterburner, 5040 kgf (49.4 kN) dry, 180 kgf at idle on the bench; thrust in flight from the installed-thrust charts of ${BOOK}, p. 150 and 151, read off to about 3 %; consumption 75 and 188 kg/(kN·h) from Wikipedia, "Klimov RD-33"; half of the 3300 kg of internal fuel (${BOOK}, p. 12). Throttle ratio unused with the charts. Assumed, as no figure was found: fan speed, spool inertia, idle speed, acceleration and starting speeds, typical of the class; capture area measured on the model`,
};

export const FLIGHT_DATA: AircraftFlightData = {
  id: 'mig29',
  airfoils: {
    Wing: {
      alpha0Deg: -0.6,
      clMax: 1.05,
      cd0: 0.0055,
      stallWidthDeg: 14,
      cmAc: -0.01,
      source: `${BOOK}: lift coefficient of the aircraft 0.04 at zero angle of attack, 1.42 at 24° with the leading-edge flaps out, still rising at 26°; section maximum fitted to them and to the 210 to 220 km/h of the smallest airspeed. Assumed: skin friction 2·Cf at a Reynolds number of 5·10⁷ with a 10 % form factor`,
    },
    Stab_H: {
      alpha0Deg: 0,
      clMax: 1.0,
      cd0: 0.0055,
      stallWidthDeg: 12,
      cmAc: 0,
      source: 'assumed: symmetric thin section, all-moving',
    },
    Stab_V: {
      alpha0Deg: 0,
      clMax: 1.0,
      cd0: 0.0055,
      stallWidthDeg: 12,
      cmAc: 0,
      source: 'assumed: symmetric thin section',
    },
  },
  bodies: [
    {
      name: 'fuselage',
      point: { x: 0, y: 0, z: 0 },
      cdAM2: 0.63,
      sideCdAM2: 9,
      source: `${BOOK}: zero-lift drag coefficient 0.0245 on 38 m², of which the strips of the wing and tail give 0.30 m²; side ~18 m² × CD 0.5 (assumed)`,
    },
  ],
  slenderBodies: [
    {
      name: 'forebody',
      point: { x: 0, y: -0.1, z: -6.2 },
      areaM2: 1.2,
      kp: 2,
      kv: 0,
      sideways: true,
      source:
        'slender-body theory: C_N 2·sin α·cos α on the section reached ahead of the root extensions, 1.2 m² on the model, at the middle of its growth',
    },
    {
      name: 'root_extensions',
      point: { x: 0, y: 0.1, z: -1.4 },
      areaM2: 4.71,
      kp: 0.9,
      kv: 3.1,
      sideways: false,
      source: `Polhamus, NASA TN D-3767: Kp ≈ πA/2 for a slender plan, Kv ≈ π; area 4.71 m² and sweep 73.5° from ${BOOK}, p. 10; centre of the area on the model`,
    },
  ],
  extraDrag: [
    {
      name: 'landing_gear',
      point: { x: 0, y: -1.2, z: -0.4 },
      cdAM2: 1.14,
      tag: 'gear',
      source: `${BOOK}: drag coefficient of the extended undercarriage 0.03 on 38 m²`,
    },
    {
      name: 'launch_rails',
      point: { x: 0, y: -0.3, z: 0.6 },
      cdAM2: 0.08,
      source: `assumed: six empty underwing rails, twice the 0.04 m² that two rails with their missiles add in the drag charts of ${BOOK}, p. 150, at Mach 0.8`,
    },
  ],
  engines: [RD33, RD33],
  compressibility: {
    mDragDivergence: 0.88,
    maxAreaM2: 2.9,
    lengthM: 16.2,
    waveDragEfficiency: 2.0,
    sweepLeDeg: 42,
    clMaxLoss: 0.33,
    dragRise: [
      [0.85, 0],
      [0.9, 0.0015],
      [0.97, 0.0115],
      [1.05, 0.0235],
      [1.12, 0.028],
      [1.2, 0.028],
      [1.4, 0.0265],
      [1.7, 0.0225],
      [2, 0.02],
      [2.35, 0.019],
    ],
    source: `${BOOK}: zero-lift drag coefficient over the Mach number less the subsonic 0.0245, with 0.001 to 0.0055 more from Mach 0.97 up for the six launch rails, which is what the drag charts of p. 151 (two rails with missiles) have over it, less the subsonic share above; largest lift coefficient allowed 1.5 below Mach 0.85 and 1.0 above it. The shape figures (area, length) are measured on the model and unused with the chart`,
  },
  flyByWire: {
    maxG: 9,
    minG: -2.5,
    gearDownMaxG: 3,
    alphaMaxDeg: 26,
    alphaMinDeg: -10,
    rollRateDegS: 160,
    sideslipMaxDeg: 6,
    droopDeg: 0,
    droopOutKmh: [440, 690],
    droopClMax: 0,
    leadingEdgeClMax: 0.35,
    steerMaxDeg: 31,
    steerFadeKmh: [20, 120],
    ratesDegS: { elevator: 38, flaperon: 50, rudder: 50, leading_edge_flap: 20, airbrake: 30 },
    highMach: { mach: 0.85, maxG: 7, minG: -1.5, alphaMaxDeg: 15 },
    leadingEdgeSwitch: { downAlphaDeg: 9, upAlphaDeg: 7, maxMach: 0.8 },
    aileronNeutralDeg: -5,
    aileronFade: { alphaDeg: [18, 24], toDeg: 5 },
    tailRollDeg: 5,
    source: `${BOOK}: load factors +9/−2.5 to Mach 0.85 and +7/−1.5 above it (p. 148); angle of attack 26° and 15° (limiter SOS-3); leading-edge flaps out at 9°, in at 7°, up to Mach 0.8 (p. 16); ailerons ±20° about 5° up, held to 5° of travel above 24° of angle of attack; tailplane halves ±5° for roll with the leading-edge flaps in (p. 11, 18); surface rates 38°/s tailplane, 41 to 60°/s ailerons, 39 to 62°/s rudders (p. 97 to 135); nose wheel ±31° for taxiing and ±8° for take-off and landing. The real aircraft is not fly-by-wire: rods and hydraulic boosters with a stick gearing changed by airspeed and height (ARU-29-2), dampers (SAU-451), a stability augmenter at high angle of attack and a limiter that pushes the stick. The law here stands for them all: the stick asks for a load factor inside the same limits. Assumed, as no figure was found: roll rate, sideslip, load factor with the gear down, speeds of the leading-edge flaps and airbrakes, the speeds over which the steering fades`,
  },
  brakeChute: {
    attachNode: 'Pt_Chute',
    areaM2: 17,
    cd: 1,
    openingS: 1.5,
    weakLinkN: 82_000,
    source: `${BOOK}: 17 m², a weak link that parts at 320 km/h; the drag coefficient from the landing rolls of 750 m with and 1470 m without the parachute at 12 900 kg from 255 km/h (p. 13), the rest of the braking taken as the same in both; the link's strength is its pull at 320 km/h at sea level. Time to open assumed`,
  },
  linkages: {
    throttleRatePerS: 0.5,
    springCentred: { keyRatePerS: 1.6, returnRatePerS: 4 },
  },
  gear: {
    brakes: true,
    tailWheelSteering: false,
    retractTimeS: 6,
    source: `${BOOK}: retractable tricycle gear, brakes on every main wheel; retraction time assumed`,
  },
  flaps: {
    notchesDeg: [0, 25],
    clMaxIncrement: 0.3,
    cmIncrement: -0.2,
    source: `${BOOK}, p. 10: plain flaps, 25°, 2.84 m², which add 0.2 to the lift coefficient at 8° to 10°; the section's moment fitted to the tailplane angles of the approach (6° of nose-down incidence at 360 km/h, 12° at 300, across the axis); increase of the section maximum assumed`,
  },
  structure: {
    limitLoadFactor: 9,
    source: `${BOOK}, p. 12 and 148: 9 g, ultimate factor 1.5`,
  },
  cruiseKmh: 800,
  published: [
    {
      kind: 'vmax',
      kmh: 2450,
      altitudeM: 11_000,
      massKg: 13_000,
      config: { gearDown: false, flapsDeg: 0 },
      source: `${BOOK}, p. 12: 2450 km/h at height, Mach 2.35 being the limit; height and mass of the thrust charts (p. 151) taken, whose curves of thrust and drag cross there at Mach 2.3`,
    },
    {
      kind: 'climb_rate',
      ms: 334,
      altitudeM: 0,
      massKg: 13_000,
      source: `${BOOK}: energy climb rate at Mach 0.92 at sea level with full afterburner, two R-60 and two pylons aboard; clean at 12 800 kg the chart has 350 m/s`,
    },
    {
      kind: 'ceiling',
      altitudeM: 17_500,
      massKg: 12_725,
      source: `${BOOK}, p. 12: practical ceiling with half the fuel`,
    },
    {
      kind: 'takeoff_roll',
      m: 260,
      massKg: 14_300,
      source: `${BOOK}, p. 13 and 294: 600 m at full dry power, 340 to 380 m less with the afterburner`,
    },
  ],
  calibration: { cd0: 1, clMax: 1, power: 1, propEfficiency: 1 },
};
