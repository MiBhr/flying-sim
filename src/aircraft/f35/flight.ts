// Flight data of the Lockheed Martin F-35A (Pratt & Whitney F135-PW-100): only what the geometry in
// `extras.fsim` cannot give. Every value names its source; what no public source gives is marked
// "assumed", with the reason. Links: docs/prompts/aircraft/f35.md, "Sources".

import type { AircraftFlightData } from '../../flight/aircraft-data.js';

const CARD = 'Lockheed Martin, F-35A product card (FG15-1280)';
const USAF = 'US Air Force fact sheet, F-35A Lightning II';
const DEMO = 'US Air Force F-35A demonstration manoeuvre package (published by the FAA)';

export const FLIGHT_DATA: AircraftFlightData = {
  id: 'f35',
  airfoils: {
    Wing: {
      alpha0Deg: -0.5,
      clMax: 1.2,
      cd0: 0.0055,
      stallWidthDeg: 12,
      cmAc: -0.01,
      source:
        'assumed: thin section of 6 % (Virginia Tech F-35A study) with slight camber; skin friction 2·Cf at a Reynolds number of 5·10⁷ with a 10 % form factor; gentle stall of a swept wing under the vortices of the chine and the intake edges',
    },
    Stab_H: {
      alpha0Deg: 0,
      clMax: 1.0,
      cd0: 0.0055,
      stallWidthDeg: 8,
      cmAc: 0,
      source: 'assumed: symmetric thin section, all-moving',
    },
    Stab_V: {
      alpha0Deg: 0,
      clMax: 1.0,
      cd0: 0.0055,
      stallWidthDeg: 8,
      cmAc: 0,
      source: 'assumed: symmetric thin section',
    },
  },
  bodies: [
    {
      name: 'fuselage',
      point: { x: 0, y: 0, z: 0 },
      cdAM2: 0.4,
      sideCdAM2: 9,
      source:
        'component build-up (Raymer): 104 m² wetted area measured on the model × Cf 0.0025 × form factor 1.2, plus nozzle, gaps and interference (assumed 0.09 m²); side ~18 m² × CD 0.5 (assumed)',
    },
  ],
  slenderBodies: [
    {
      name: 'forebody',
      point: { x: 0, y: 0, z: -5.4 },
      areaM2: 2.6,
      kp: 2,
      kv: 0,
      sideways: true,
      source:
        'slender-body theory: C_N 2·sin α·cos α on the section reached ahead of the intakes, 2.6 m² on the model, at the middle of its growth',
    },
    {
      name: 'intake_shoulders',
      point: { x: 0, y: 0, z: -2.6 },
      areaM2: 2.4,
      kp: 0.8,
      kv: 3.1,
      sideways: false,
      source:
        'Polhamus, NASA TN D-3767: Kp ≈ πA/2 for a slender plan (A ≈ 0.5), Kv ≈ π; plan area and centre of the sharp shoulders of the intakes and the wing root extensions ahead of the wing, measured on the model',
    },
    {
      name: 'aft_body',
      point: { x: 0, y: 0, z: 3.4 },
      areaM2: 7.6,
      kp: 0,
      kv: 1.2,
      sideways: false,
      source:
        'crossflow drag of a slender body (Allen and Perkins, NACA Report 1048): coefficient 1.2 on the plan area of the wide tail body and its booms behind the wing, measured on the model',
    },
  ],
  extraDrag: [
    {
      name: 'landing_gear',
      point: { x: 0, y: -1.2, z: -0.9 },
      cdAM2: 0.9,
      tag: 'gear',
      source: 'assumed: three legs with wheels, open doors and wells, extended',
    },
  ],
  engines: [
    {
      kind: 'turbofan_afterburning',
      dryThrustN: 125_000,
      maxThrustN: 191_000,
      throttleRatio: 1.08,
      dryTsfc: 1.98e-5,
      maxTsfc: 5.4e-5,
      fuelKg: 8278,
      captureAreaM2: 0.85,
      rpmRated: 9000,
      rotatingInertiaKgM2: 14,
      idleSpeed: 0.65,
      idleThrust: 0.05,
      spoolUpS: 4.5,
      militaryLever: 0.8,
      start: { starterSpeed: 0.25, lightSpeed: 0.18, timeoutS: 60 },
      source: `${USAF}: 43 000 lbf (191 kN) with afterburner; 28 000 lbf (125 kN) dry from Wikipedia, "Pratt & Whitney F135" (the ${CARD} prints rounded 40 000 and 25 000 lbf); internal fuel 8278 kg from the ${CARD}; capture area 2 × 0.425 m² measured on the model. Assumed, as no figure is public: consumption 0.70 and 1.9 lb/(lbf·h), throttle ratio 1.08, spool speed and inertia, idle, acceleration and starting speeds, typical of the class`,
    },
  ],
  compressibility: {
    mDragDivergence: 0.93,
    maxAreaM2: 5.0,
    lengthM: 15.7,
    waveDragEfficiency: 2.0,
    sweepLeDeg: 34,
    clMaxLoss: 0.3,
    source:
      'Raymer, Aircraft Design §12.5: E_WD 1.8 to 2.2 for a supersonic fighter; largest section 5.85 m² (body 4.5, wing 1.35) on the model less 0.85 m² of intakes; drag divergence of a 6 % section at 34° sweep. Loss of maximum lift assumed',
  },
  flyByWire: {
    maxG: 9,
    minG: -3,
    gearDownMaxG: 3,
    alphaMaxDeg: 35,
    alphaMinDeg: -10,
    rollRateDegS: 220,
    sideslipMaxDeg: 8,
    droopDeg: 20,
    droopOutKmh: [440, 690],
    droopClMax: 0.35,
    leadingEdgeClMax: 0.45,
    steerMaxDeg: 60,
    steerFadeKmh: [30, 160],
    ratesDegS: { elevator: 60, flaperon: 80, rudder: 100, leading_edge_flap: 30, airbrake: 30 },
    speedBrake: { rudderDeg: 30, flaperonDeg: 18 },
    source: `${CARD}: +9 g; angle of attack to 35°, the highest the ${DEMO} uses in level flight and in lift-limited turns; the airframe's own limit is 50° (flight tests, 2012), not modelled: the rudders of the model lose their hold there.  No speedbrake panel: "an all-around deflection of various control surfaces" (Air & Space Forces Magazine, "JSF Fly-by-Wire"). Assumed, as nothing is public: negative load factor, roll rate, sideslip, surface rates, flaperon droop and its speeds, share of the rudders and flaperons in the braking, nose-wheel steering; leading-edge schedule after the F-16 (NASA TP-1538)`,
  },
  linkages: {
    throttleRatePerS: 0.5,
    springCentred: { keyRatePerS: 1.6, returnRatePerS: 4 },
  },
  gear: {
    brakes: true,
    tailWheelSteering: false,
    retractTimeS: 6,
    source: 'photographs: retractable tricycle gear; brakes and retraction time assumed',
  },
  structure: {
    limitLoadFactor: 9,
    source: `${CARD}: 9 g`,
  },
  cruiseKmh: 850,
  published: [
    {
      kind: 'vmax',
      kmh: 1699,
      altitudeM: 11_000,
      massKg: 17_539,
      config: { gearDown: false, flapsDeg: 0 },
      source: `${CARD}: Mach 1.6 with full internal weapons load, which is 1699 km/h at 11 000 m. Height and mass not stated: the tropopause and half the internal fuel assumed`,
    },
    {
      kind: 'climb_rate',
      ms: 203,
      altitudeM: 0,
      massKg: 27_000,
      source:
        'aerocorner.com, "Lockheed Martin F-35 Lightning II": 40 000 ft/min (weak source, no official figure); height and mass not stated: sea level and maximum take-off mass assumed. The model, with the published thrust, climbs about 15 % faster than this at 27 000 kg and about 26 % faster with full internal fuel only (21 678 kg); not calibrated to this figure',
    },
    {
      kind: 'ceiling',
      altitudeM: 15_240,
      massKg: 17_539,
      source: `${USAF}: ceiling above 50 000 ft; mass assumed`,
    },
  ],
  calibration: { cd0: 1, clMax: 1, power: 1, propEfficiency: 1 },
};

/** Level flight at high angle of attack in the display (the model is checked against it). */
export const SLOW_PASS = {
  alphaDeg: [30, 35],
  speedKcas: [110, 120],
  massKg: 18_000,
  source: `${DEMO}: level at 30° to 35° angle of attack at about 110 to 120 KCAS; mass from 12 000 to 14 500 lb of fuel at the start, some of it burnt`,
} as const;
