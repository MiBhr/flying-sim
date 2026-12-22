// Flight data of the KAI FA-50GF (General Electric F404-GE-102): only what the geometry in
// `extras.fsim` cannot give. Every value names its source; what no public source gives is marked
// "assumed", with the reason.

import type { AircraftFlightData } from '../../flight/aircraft-data.js';

const EN = 'en.wikipedia.org/wiki/KAI_T-50_Golden_Eagle, Specifications (T-50)';
const CARD = 'Lockheed Martin, TF-50N product card';
const GE = 'GE Aerospace, F404 family data sheet';

export const FLIGHT_DATA: AircraftFlightData = {
  id: 'fa50',
  airfoils: {
    Wing: {
      alpha0Deg: -0.6,
      clMax: 1.15,
      cd0: 0.0055,
      stallWidthDeg: 9,
      cmAc: -0.01,
      source:
        'assumed: thin section of 5.7 % at the root (side view of the kit sheet) to 4.5 % at the tip with slight camber; skin friction 2·Cf at a Reynolds number of 5·10⁷ with a 10 % form factor; gentle stall of a swept wing with strakes',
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
      cdAM2: 0.25,
      sideCdAM2: 7,
      source:
        'component build-up (Raymer): 62 m² wetted area measured on the model × Cf 0.0025 × form factor 1.15, plus nozzle, gaps and interference (assumed 0.07 m²); side ~14 m² × CD 0.5 (assumed)',
    },
  ],
  slenderBodies: [
    {
      name: 'forebody',
      point: { x: 0, y: -0.1, z: -4.6 },
      areaM2: 1.3,
      kp: 2,
      kv: 0,
      sideways: true,
      source:
        'slender-body theory: C_N 2·sin α·cos α on the section reached ahead of the wing, 1.3 m² on the model, at the middle of its growth',
    },
    {
      name: 'strakes',
      point: { x: 0, y: 0, z: -2.1 },
      areaM2: 1.6,
      kp: 0.8,
      kv: 3.1,
      sideways: false,
      source:
        'Polhamus, NASA TN D-3767: Kp ≈ πA/2 for a slender plan (A ≈ 0.5), Kv ≈ π; area and centre of the strakes read off the model ahead of the wing',
    },
  ],
  extraDrag: [
    {
      name: 'landing_gear',
      point: { x: 0, y: -1.2, z: -0.9 },
      cdAM2: 0.55,
      tag: 'gear',
      source: 'assumed: three legs with wheels, open doors and wells, extended',
    },
  ],
  engines: [
    {
      kind: 'turbofan_afterburning',
      dryThrustN: 53_070,
      maxThrustN: 78_700,
      throttleRatio: 1.07,
      dryTsfc: 2.29e-5,
      maxTsfc: 4.93e-5,
      fuelKg: 2191,
      captureAreaM2: 0.4,
      rpmRated: 13_270,
      rotatingInertiaKgM2: 4,
      idleSpeed: 0.65,
      idleThrust: 0.05,
      spoolUpS: 4,
      militaryLever: 0.8,
      start: { starterSpeed: 0.25, lightSpeed: 0.18, timeoutS: 60 },
      source: `${EN}: 53.07 kN dry, 78.7 kN with afterburner (${GE}: 78.7 kN); internal fuel 2191 kg from the ${CARD} (4830 lb). Assumed: consumption 0.81 and 1.74 lb/(lbf·h), typical of the F404; throttle ratio 1.07; fan speed, spool inertia, idle, acceleration and starting speeds typical of the class`,
    },
  ],
  compressibility: {
    mDragDivergence: 0.92,
    maxAreaM2: 2.1,
    lengthM: 13.14,
    waveDragEfficiency: 2.0,
    sweepLeDeg: 35,
    clMaxLoss: 0.3,
    source:
      'Raymer, Aircraft Design §12.5: E_WD 1.8 to 2.2 for a supersonic fighter; largest section 2.0 m² of body and 0.5 m² of wing on the model less 0.4 m² of intakes; drag divergence of a 5 % section at 35° sweep. Loss of maximum lift assumed',
  },
  flyByWire: {
    maxG: 8,
    minG: -3,
    gearDownMaxG: 3,
    alphaMaxDeg: 25,
    alphaMinDeg: -10,
    rollRateDegS: 220,
    sideslipMaxDeg: 8,
    droopDeg: 20,
    droopOutKmh: [440, 690],
    droopClMax: 0.35,
    leadingEdgeClMax: 0.45,
    steerMaxDeg: 32,
    steerFadeKmh: [40, 180],
    ratesDegS: { elevator: 60, flaperon: 80, rudder: 120, leading_edge_flap: 25, airbrake: 30 },
    source: `${EN}: load factors +8 and −3. Law: KSAS papers on the T-50 (JAKO200616049040857, JAKO201609636669765) describe relaxed stability, proportional plus integral pitch control with angle-of-attack feedback, an angle-of-attack limiter and flaps scheduled with angle of attack and Mach number, but print no gains. Assumed after the F-16 (NASA TP-1538), whose maker shared the design: surface rates, leading-edge schedule, 25° limit, flaperon droop and its speeds; roll rate, sideslip and steering assumed`,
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
    limitLoadFactor: 8,
    source: `${EN} and ${CARD}: +8 g`,
  },
  cruiseKmh: 800,
  published: [
    {
      kind: 'vmax',
      kmh: 1637,
      altitudeM: 9150,
      massKg: 8861,
      config: { gearDown: false, flapsDeg: 0 },
      source: `${EN}: Mach 1.5 at 9150 m, which is 1637 km/h there. The 1840 km/h printed beside it is Mach 1.5 at sea level. Mass not stated: clean with full internal fuel assumed`,
    },
    {
      kind: 'climb_rate',
      ms: 198,
      altitudeM: 0,
      massKg: 10_722,
      source: `${EN}: 39 000 ft/min; height and mass not stated: sea level and the maximum take-off mass of the same table (10 722 kg) assumed, which the published thrust fits`,
    },
    {
      kind: 'ceiling',
      altitudeM: 14_630,
      massKg: 8861,
      source: `${EN}: service ceiling 48 000 ft; mass assumed`,
    },
  ],
  calibration: { cd0: 1.17, clMax: 1, power: 1, propEfficiency: 1 },
};
