// Fly-by-wire flight control system: the stick asks for a load factor and a roll rate, the pedals
// for a sideslip; the computer moves the surfaces until the aircraft answers, within its load
// factor and angle-of-attack limits. Proportional plus integral pitch loop, as published for this
// class of aircraft; the gains are placed from the aircraft's own control power, so they follow
// the airspeed. On its wheels the stick and pedals move the surfaces directly.

import type { FlyByWireData } from '../aircraft-data.js';
import type { Airframe } from '../airframe.js';
import { liftSlopeRatio } from '../elements/compressibility.js';
import type { Subsystem, SubsystemContext } from './subsystem.js';

export interface FlightControlState {
  /** Integrators: the surface angles that hold the present flight, rad. */
  readonly pitchTrimRad: number;
  readonly rollTrimRad: number;
  /** Commands to the surfaces, rad. */
  readonly pitchRad: number;
  readonly rollRad: number;
  readonly yawRad: number;
  readonly leadingEdgeRad: number;
  readonly flapRad: number;
  readonly droopRad: number;
  readonly airbrakeRad: number;
  /** Speedbrake of an aircraft without panels: rudders outboard, flaperons up, rad. */
  readonly brakeRudderRad: number;
  readonly brakeFlaperonRad: number;
  readonly steerRad: number;
}

const DEG = Math.PI / 180;
const G0 = 9.80665;
/** Bandwidths of the pitch-rate, roll-rate and sideslip loops, rad/s (chosen for this model). */
const PITCH_BANDWIDTH = 14;
const ROLL_BANDWIDTH = 6;
const SIDESLIP_BANDWIDTH = 2;
/** Integral over proportional gain, 1/s. */
const PITCH_INTEGRAL = 3;
const ROLL_INTEGRAL = 0.5;
/** Share of the pitch-rate command in the proportional part: less overshoot than with all of it. */
const COMMAND_WEIGHT = 0.3;
/**
 * Bandwidth of the load-factor loop, rad/s, well below that of the pitch rate; its gain is held
 * where the wing answers slowly (low airspeed), where the angle of attack is the limit anyway.
 */
const LOAD_FACTOR_BANDWIDTH = 2;
const LOAD_FACTOR_GAIN_MAX = 4;
/** Dynamic pressure above which the pedals ask for less sideslip, Pa: the fin's load stays. */
const FULL_SIDESLIP_Q = 12_000;
/** The same for the surfaces used as a speedbrake, which are used at higher airspeeds, Pa (assumed). */
const FULL_SPEEDBRAKE_Q = 25_000;
/** Time the law takes to bring those surfaces fully out or in, s (assumed): slow enough for the
 * load factor to be held against the lift the flaperons take away. */
const SPEEDBRAKE_TIME_S = 3;
/** Rate at which the angle-of-attack limiter closes the distance to the limit, 1/s. */
const ALPHA_LIMIT_GAIN = 1.8;
/** Below this airspeed the gains and the load-factor law are those of it, m/s. */
const MIN_SPEED_MS = 50;

const clamp = (v: number, lo: number, hi: number): number => Math.min(hi, Math.max(lo, v));

interface Power {
  /** Angular acceleration per ½ρV² and radian of the surface, at M = 0. */
  readonly perQ: number;
  readonly aspectRatio: number;
  readonly tanSweepHalf: number;
}

/** Control power of the surfaces of `kinds` about one axis, from the strips they move. */
function controlPower(
  airframe: Airframe,
  kind: string,
  arm: (p: { x: number; z: number }) => number,
  inertia: number,
  /** Share of the strip's force that acts about the axis. */
  share: (normal: { x: number }) => number = () => 1,
): Power {
  let sum = 0;
  let aspectRatio = 1;
  let tanSweepHalf = 0;
  for (const s of airframe.strips) {
    for (const c of s.controls) {
      if (c.kind === kind) {
        sum += s.liftSlope * s.areaM2 * c.tau * c.fraction * arm(s.point) * share(s.normal);
        aspectRatio = s.aspectRatio;
        tanSweepHalf = s.tanSweepHalf;
      }
    }
  }
  return { perQ: Math.max(1e-9, sum / inertia), aspectRatio, tanSweepHalf };
}

/** Travel of the surfaces of a kind: the smaller one of each side. */
function travel(airframe: Airframe, kind: string): readonly [number, number] {
  const cs = airframe.controls.filter((c) => c.kind === kind);
  return cs.length === 0
    ? [0, 0]
    : [Math.max(...cs.map((c) => c.minRad)), Math.min(...cs.map((c) => c.maxRad))];
}

/** Width in Mach number over which `highMach` limits replace the others (assumed). */
const LIMIT_BLEND_MACH = 0.03;

/** Leading-edge flap schedule of the F-16 (NASA TP-1538): 1.38·α − 9.05·q/p + 1.45, deg. */
export function leadingEdgeDeg(alphaDeg: number, qOverP: number): number {
  return 1.38 * alphaDeg - 9.05 * qOverP + 1.45;
}

export function createFlightControl(airframe: Airframe): Subsystem<FlightControlState> {
  const d = airframe.data.flyByWire as FlyByWireData;
  const [ixx, , , , iyy, , , , izz] = airframe.inertiaBody;
  const pitch = controlPower(airframe, 'elevator', (p) => Math.abs(p.z), ixx);
  const roll = controlPower(airframe, 'flaperon', (p) => Math.abs(p.x), izz);
  const yaw = controlPower(
    airframe,
    'rudder',
    (p) => Math.abs(p.z),
    iyy,
    (n) => n.x,
  );
  // the wing's lift per ½ρV² and radian over the mass, and the fin's hold on the nose in a sideslip
  // less the forebody's push, over the inertia
  const wing = airframe.strips.filter((s) => s.kind === 'wing');
  const lift: Power = {
    perQ: wing.reduce((sum, s) => sum + s.liftSlope * s.areaM2, 0) / airframe.massKg,
    aspectRatio: wing[0]?.aspectRatio ?? 1,
    tanSweepHalf: wing[0]?.tanSweepHalf ?? 0,
  };
  // flaperon angle that holds a roll rate against the damping of the surfaces, times V (both grow
  // with ½ρV² alike): the integrator is left with asymmetries only and nothing coasts on
  const rollHold =
    airframe.strips.reduce((sum, s) => sum + s.liftSlope * s.areaM2 * s.point.x ** 2, 0) /
    izz /
    roll.perQ;
  const weathercock =
    (airframe.strips
      .filter((s) => s.kind === 'stab_v')
      .reduce((sum, s) => sum + s.liftSlope * s.areaM2 * s.point.z * s.normal.x ** 2, 0) +
      airframe.slenderBodies
        .filter((b) => b.sideways)
        .reduce((sum, b) => sum + b.kp * b.areaM2 * b.point.z, 0)) /
    iyy;
  // What the surfaces used as a speedbrake do besides braking, per radian and ½ρV²: lift, and the
  // elevator angle that cancels their pitching moment. The law feeds both forward.
  const brakeEffect = (kind: string, angle: (p: { x: number }) => number) => {
    let up = 0;
    let noseUp = 0;
    for (const s of airframe.strips) {
      for (const c of s.controls) {
        if (c.kind === kind) {
          const f = s.liftSlope * s.areaM2 * c.tau * c.fraction * angle(s.point) * s.normal.y;
          up += f;
          noseUp -= f * s.point.z;
        }
      }
    }
    const elevatorPerRad = noseUp / ixx / pitch.perQ;
    // the elevator's own lift: its moment over its arm
    const tail = airframe.strips.filter((s) => s.kind === 'stab_h');
    const arm = tail.reduce((sum, s) => sum + s.point.z, 0) / Math.max(1, tail.length);
    return { elevatorPerRad, alphaPerRad: -(up + noseUp / arm) / (lift.perQ * airframe.massKg) };
  };
  const brakeRudder = brakeEffect('rudder', (p) => -Math.sign(p.x));
  const brakeFlaperon = brakeEffect('flaperon', () => -1);
  const elevator = travel(airframe, 'elevator');
  const flaperon = travel(airframe, 'flaperon');
  const aileronNeutral = (d.aileronNeutralDeg ?? 0) * DEG;
  const tailRoll = (d.tailRollDeg ?? 0) * DEG;
  const tailRollPower = controlPower(airframe, 'elevator', (p) => Math.abs(p.x), izz);
  const rollTravel = Math.min(flaperon[1] - aileronNeutral, aileronNeutral - flaperon[0]);
  const rudder = travel(airframe, 'rudder');
  const leading = travel(airframe, 'leading_edge_flap');
  const airbrake = travel(airframe, 'airbrake');

  /** Stick pitch [−1, 1] → elevator angle, rad (positive trailing edge down: nose down). */
  const direct = (stick: number): number =>
    stick >= 0 ? stick * elevator[0] : -stick * elevator[1];

  const schedules = (ctx: SubsystemContext, leadingDown: boolean) => {
    const v = ctx.kinematics.velocityBody;
    const q = 0.5 * ctx.air.densityKgM3 * ctx.airspeedMs ** 2;
    const alpha = ctx.airspeedMs < 1 ? 0 : Math.atan2(-v.y, -v.z);
    const ias = ctx.airspeedMs * Math.sqrt(ctx.air.densityKgM3 / 1.225) * 3.6;
    const [full, out] = d.droopOutKmh;
    const down = ctx.cockpit.gearLever === 'down' ? clamp((out - ias) / (out - full), 0, 1) : 0;
    const [slow, fast] = d.steerFadeKmh;
    const brake = ctx.cockpit.airbrake ?? 0;
    // surfaces used as a brake: their load stays what it is at this dynamic pressure
    const brakeShare = brake * Math.min(1, FULL_SPEEDBRAKE_Q / Math.max(q, 1));
    const mach = ctx.airspeedMs / ctx.air.speedOfSoundMs;
    const notch = airframe.data.flaps?.notchesDeg[ctx.cockpit.flapNotch] ?? 0;
    const sw = d.leadingEdgeSwitch;
    const leadingEdgeRad =
      sw === undefined
        ? clamp(leadingEdgeDeg(alpha / DEG, q / ctx.air.pressurePa) * DEG, leading[0], leading[1])
        : notch > 0 ||
            (mach <= sw.maxMach && alpha / DEG >= (leadingDown ? sw.upAlphaDeg : sw.downAlphaDeg))
          ? leading[1]
          : leading[0];
    const steerShare = clamp((fast - ctx.airspeedMs * 3.6) / (fast - slow), 0.05, 1);
    return {
      alpha,
      q,
      leadingEdgeRad,
      flapRad: notch * DEG,
      droopRad: clamp(down * d.droopDeg * DEG, 0, flaperon[1]),
      airbrakeRad: brake * airbrake[1],
      brakeRudderRad: brakeShare * (d.speedBrake?.rudderDeg ?? 0) * DEG,
      brakeFlaperonRad: brakeShare * (d.speedBrake?.flaperonDeg ?? 0) * DEG,
      steerRad: ctx.cockpit.pedals * d.steerMaxDeg * DEG * steerShare,
    };
  };

  return {
    id: 'flight_control',
    init: () => ({
      pitchTrimRad: 0,
      rollTrimRad: 0,
      pitchRad: 0,
      rollRad: 0,
      yawRad: 0,
      leadingEdgeRad: 0,
      flapRad: 0,
      droopRad: 0,
      airbrakeRad: 0,
      brakeRudderRad: 0,
      brakeFlaperonRad: 0,
      steerRad: 0,
    }),
    update: (s, ctx, dt) => {
      const { alpha, q, ...targets } = schedules(ctx, s.leadingEdgeRad > 0);
      const eased = (from: number, to: number, fullDeg: number) => {
        const step = (fullDeg * DEG * dt) / SPEEDBRAKE_TIME_S;
        return clamp(to, from - step, from + step);
      };
      const scheduled = {
        ...targets,
        brakeRudderRad: eased(
          s.brakeRudderRad,
          targets.brakeRudderRad,
          d.speedBrake?.rudderDeg ?? 0,
        ),
        brakeFlaperonRad: eased(
          s.brakeFlaperonRad,
          targets.brakeFlaperonRad,
          d.speedBrake?.flaperonDeg ?? 0,
        ),
      };
      const { stick, pedals } = ctx.cockpit;
      const motion = ctx.motion;
      if (motion === undefined || motion.onGround) {
        const pitchRad = direct(stick.pitch);
        return {
          ...scheduled,
          // the airborne law takes over from where the stick has the surfaces
          pitchTrimRad: pitchRad,
          rollTrimRad: 0,
          pitchRad,
          rollRad: stick.roll * rollTravel,
          yawRad: -pedals * rudder[1],
        };
      }
      const mach = ctx.airspeedMs / ctx.air.speedOfSoundMs;
      const speed = Math.max(ctx.airspeedMs, MIN_SPEED_MS);
      const qLaw = Math.max(q, 0.5 * ctx.air.densityKgM3 * MIN_SPEED_MS ** 2);
      const power = (p: Power) =>
        qLaw * p.perQ * liftSlopeRatio(mach, p.aspectRatio, p.tanSweepHalf);

      // pitch: load factor command → pitch rate that gives it, limited in angle of attack
      const up = motion.upBody;
      const n = motion.specificForceBody.y / G0;
      const hold = Math.sqrt(Math.max(0, 1 - up.z * up.z));
      const fast =
        d.highMach === undefined
          ? 0
          : clamp((mach - d.highMach.mach) / LIMIT_BLEND_MACH + 0.5, 0, 1);
      const limitAt = (low: number, high: number | undefined) => low + fast * ((high ?? low) - low);
      const maxG =
        ctx.cockpit.gearLever === 'down' ? d.gearDownMaxG : limitAt(d.maxG, d.highMach?.maxG);
      const minG = limitAt(d.minG, d.highMach?.minG);
      const alphaMaxDeg = limitAt(d.alphaMaxDeg, d.highMach?.alphaMaxDeg);
      const asked =
        stick.pitch >= 0 ? hold + stick.pitch * (maxG - hold) : hold + stick.pitch * (hold - minG);
      const gOverV = G0 / speed;
      const turning = gOverV * (n - up.y);
      // the load factor follows the rate of the angle of attack: ṅ = Lα·(V/g)·α̇
      const liftRate = power(lift) / speed;
      const gain = Math.min(LOAD_FACTOR_GAIN_MAX, LOAD_FACTOR_BANDWIDTH / liftRate);
      const wanted = turning + gOverV * gain * (asked - n);
      const rateMax = ALPHA_LIMIT_GAIN * (alphaMaxDeg * DEG - alpha) + turning;
      const rateMin = ALPHA_LIMIT_GAIN * (d.alphaMinDeg * DEG - alpha) + turning;
      const rate = ctx.kinematics.omegaBody.x;
      // the angle of attack that makes up for the lift the speedbrake surfaces take, as they move
      const makeUp =
        ((scheduled.brakeRudderRad - s.brakeRudderRad) * brakeRudder.alphaPerRad +
          (scheduled.brakeFlaperonRad - s.brakeFlaperonRad) * brakeFlaperon.alphaPerRad) /
        dt;
      const command = Math.min(rateMax, Math.max(rateMin, wanted + makeUp));
      const pitchError = command - rate;
      const pitchGain = PITCH_BANDWIDTH / power(pitch);
      const pitchTrimRad = clamp(
        s.pitchTrimRad - pitchGain * PITCH_INTEGRAL * pitchError * dt,
        elevator[0],
        elevator[1],
      );
      const pitchRad = clamp(
        pitchTrimRad -
          pitchGain * (pitchError - (1 - COMMAND_WEIGHT) * command) +
          scheduled.brakeRudderRad * brakeRudder.elevatorPerRad +
          scheduled.brakeFlaperonRad * brakeFlaperon.elevatorPerRad,
        elevator[0],
        elevator[1],
      );

      // roll: rate command (+ right wing down); positive angle: right trailing edge up
      const rollRate = -ctx.kinematics.omegaBody.z;
      const rollAsked = stick.roll * d.rollRateDegS * DEG;
      const rollError = rollAsked - rollRate;
      const tailShare = s.leadingEdgeRad > 0 ? 0 : tailRoll / rollTravel;
      const rollPower = power(roll) + tailShare * power(tailRollPower);
      const rollGain = ROLL_BANDWIDTH / rollPower;
      const fade = d.aileronFade;
      const limit =
        fade === undefined
          ? rollTravel
          : rollTravel +
            (fade.toDeg * DEG - rollTravel) *
              clamp((alpha / DEG - fade.alphaDeg[0]) / (fade.alphaDeg[1] - fade.alphaDeg[0]), 0, 1);
      const rollTrimRad = clamp(
        s.rollTrimRad + rollGain * ROLL_INTEGRAL * rollError * dt,
        -limit,
        limit,
      );
      const rollRad = clamp(
        rollTrimRad +
          rollGain * rollError +
          ((rollAsked * rollHold) / speed) * (power(roll) / rollPower),
        -limit,
        limit,
      );

      // yaw: sideslip command, with the yaw rate of the turn and of a roll about the flight path
      // (positive rudder: trailing edge left, nose left)
      const v = ctx.kinematics.velocityBody;
      const beta = Math.asin(clamp(v.x / speed, -1, 1));
      const yawRate = -ctx.kinematics.omegaBody.y;
      const coordinated =
        (motion.specificForceBody.x - G0 * up.x) / speed + rollRate * Math.sin(alpha);
      // nose right of the flight path for the right pedal: a negative sideslip
      const slip = pedals * d.sideslipMaxDeg * DEG * Math.min(1, FULL_SIDESLIP_Q / qLaw);
      const yawAcceleration =
        qLaw * weathercock * slip +
        SIDESLIP_BANDWIDTH ** 2 * (beta + slip) +
        2 * SIDESLIP_BANDWIDTH * (coordinated - yawRate);
      const yawRad = clamp(-yawAcceleration / power(yaw), rudder[0], rudder[1]);
      return { ...scheduled, pitchTrimRad, rollTrimRad, pitchRad, rollRad, yawRad };
    },
    // the trim solver looks for the elevator angle itself, given as the stick's direct travel
    steady: (_s, ctx) => {
      const { alpha: _alpha, q: _q, ...scheduled } = schedules(ctx, false);
      const pitchRad = direct(ctx.cockpit.stick.pitch);
      return {
        ...scheduled,
        pitchTrimRad: pitchRad,
        rollTrimRad: 0,
        pitchRad,
        rollRad: 0,
        yawRad: 0,
      };
    },
    outputs: (s) => ({
      'command:elevator': s.pitchRad,
      'command:roll': s.rollRad,
      'command:tail_roll': s.leadingEdgeRad > 0 ? 0 : (s.rollRad / rollTravel) * tailRoll,
      'command:rudder': s.yawRad,
      'command:leading_edge_flap': s.leadingEdgeRad,
      'command:flap': s.flapRad,
      'command:droop': s.droopRad + aileronNeutral,
      'command:airbrake': s.airbrakeRad,
      'command:brake_rudder': s.brakeRudderRad,
      'command:brake_flaperon': s.brakeFlaperonRad,
      steerRad: s.steerRad,
    }),
  };
}
