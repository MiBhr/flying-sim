// Builds the immutable `Airframe` from the aircraft's files and flight data (spec §6). All
// geometry → aerodynamics derivation lives here, once, at load.

import { type Vec3, vec3Add } from '@usf/core';
import { type AircraftFlightData, airfoilFor, validateFlightData } from './aircraft-data.js';
import type {
  Airbrake,
  Airframe,
  BodyElement,
  DownwashLink,
  EngineElement,
  GearLegElement,
  Strip,
  StripControl,
} from './airframe.js';
import { gearUpHull, withDrawnPoints } from './damage/part-meshes.js';
import { buildParts, cornerHull } from './damage/parts.js';
import { corners } from './damage/primitive.js';
import type { FuselageSection } from './elements/fuselage-flow.js';
import { landingLoadN } from './elements/gear-leg.js';
import type { FsimControl, FsimGearLeg, FsimPhysics, FsimSurface } from './fsim.js';
import { inertiaTensor } from './inertia.js';
import type { LoadedAircraftFiles } from './load.js';
import { FORWARD, vec3Dot, vec3Normalize, vec3Scale, vec3Sub } from './math.js';

export const STRIPS_PER_PANEL = 4;

const TAB_KINDS = ['trim_tab', 'aileron_tab', 'rudder_tab'] as const;

const DEG = Math.PI / 180;

/** DATCOM finite-wing lift slope at M = 0, κ = 1 (per rad): `2πA / (2 + √(A²(1 + tan²Λc/2) + 4))`. */
export function datcomLiftSlope(aspectRatio: number, tanSweepHalfChord: number): number {
  const a = aspectRatio;
  return (2 * Math.PI * a) / (2 + Math.sqrt(a * a * (1 + tanSweepHalfChord ** 2) + 4));
}

/**
 * Oswald span efficiency, clamped to [0.5, 0.95]: Raymer's straight-wing estimate, from 30° of
 * leading-edge sweep his swept-wing one ("Aircraft Design", eq. 12.49 and 12.50).
 */
export function oswaldFactor(aspectRatio: number, sweepLeRad = 0): number {
  const base = 1 - 0.045 * aspectRatio ** 0.68;
  const e =
    sweepLeRad > 30 * DEG ? 4.61 * base * Math.cos(sweepLeRad) ** 0.15 - 3.1 : 1.78 * base - 0.64;
  return Math.min(0.95, Math.max(0.5, e));
}

/** Thin-airfoil flap effectiveness τ for a control of chord ratio `cf`. */
export function flapTau(chordRatio: number): number {
  const cf = Math.min(1, Math.max(0, chordRatio));
  const theta = Math.acos(2 * cf - 1);
  return 1 - (theta - Math.sin(theta)) / Math.PI;
}

interface PanelGeometry {
  readonly outboard: Vec3;
  readonly sweepOffset: Vec3;
  readonly root: Vec3;
  readonly baseNormal: Vec3;
  readonly side: -1 | 0 | 1;
  readonly aspectRatio: number;
  readonly taper: number;
  readonly tanSweepHalf: number;
}

/** A fin that leans to its side, one of a pair (`dihedral_deg` other than 90). */
function isCanted(s: FsimSurface): boolean {
  return s.kind === 'stab_v' && Math.abs(s.dihedralRad - Math.PI / 2) > 0.1 * DEG;
}

function panelGeometry(s: FsimSurface): PanelGeometry {
  const side = (Math.sign(s.ac.x) || 0) as -1 | 0 | 1;
  let outboard: Vec3;
  let baseNormal: Vec3;
  if (s.kind === 'stab_v') {
    // a fin of a pair may lean outboard; dihedral 90° is upright
    const g = isCanted(s) ? s.dihedralRad : Math.PI / 2;
    const c = isCanted(s) ? side * Math.cos(g) : 0;
    outboard = { x: c, y: Math.sin(g), z: 0 };
    // positive `trailing_edge_left` deflection pushes the fin's air left, the force right (+X)
    baseNormal = { x: Math.sin(g), y: 0 - c, z: 0 };
  } else {
    if (side === 0) {
      throw new Error(
        `build: horizontal panel ${s.name} has its aerodynamic centre on the centreline`,
      );
    }
    const g = s.dihedralRad;
    outboard = { x: side * Math.cos(g), y: Math.sin(g), z: 0 };
    baseNormal = { x: -side * Math.sin(g), y: Math.cos(g), z: 0 };
  }
  const taper = s.tipChordM / s.rootChordM;
  // full-wing aspect ratio of the panel and its mirror image (for a fin: the end-plate image)
  const aspectRatio = (2 * s.spanM) ** 2 / (2 * s.areaM2);
  const tanQuarter = Math.tan(s.sweepLeRad) - (1 - taper) / (aspectRatio * (1 + taper));
  const tanSweepHalf = Math.tan(s.sweepLeRad) - (2 * (1 - taper)) / (aspectRatio * (1 + taper));
  const etaMac = (1 + 2 * taper) / (3 * (1 + taper));
  const sweepOffset = { x: 0, y: 0, z: tanQuarter };
  const root = vec3Sub(
    s.ac,
    vec3Scale(
      {
        x: outboard.x + sweepOffset.x,
        y: outboard.y + sweepOffset.y,
        z: outboard.z + sweepOffset.z,
      },
      etaMac * s.spanM,
    ),
  );
  return { outboard, sweepOffset, root, baseNormal, side, aspectRatio, taper, tanSweepHalf };
}

function pointAt(g: PanelGeometry, spanM: number, eta: number): Vec3 {
  const d = eta * spanM;
  return {
    x: g.root.x + d * (g.outboard.x + g.sweepOffset.x),
    y: g.root.y + d * (g.outboard.y + g.sweepOffset.y),
    z: g.root.z + d * (g.outboard.z + g.sweepOffset.z),
  };
}

/** Spanwise station η (0 root, 1 tip) of a point projected on the panel's outboard direction. */
function etaOf(g: PanelGeometry, spanM: number, p: Vec3): number {
  return vec3Dot(vec3Sub(p, g.root), g.outboard) / spanM;
}

/**
 * Prandtl's biplane interference factor σ for gap/span ratio `gOverB`: each wing of an equal-span
 * pair has its induced drag raised by `1 + σ`. Fit `σ = (1 − 0.66 G/b) / (1.055 + 3.7 G/b)`
 * (Prandtl, NACA TR 116, as fitted in Durand, "Aerodynamic Theory" vol. II).
 */
export function biplaneSigma(gOverB: number): number {
  const r = Math.max(0, gOverB);
  return Math.max(0, (1 - 0.66 * r) / (1.055 + 3.7 * r));
}

function biplanePartners(surfaces: readonly FsimSurface[]): ReadonlyMap<string, string> {
  const partners = new Map<string, string>();
  const wings = surfaces.filter((s) => s.kind === 'wing');
  for (const a of wings) {
    for (const b of wings) {
      if (a !== b && Math.sign(a.ac.x) === Math.sign(b.ac.x) && Math.abs(a.ac.y - b.ac.y) > 0.3) {
        partners.set(a.name, b.name);
      }
    }
  }
  return partners;
}

/** Lift of a panel beside a body over that of the panel alone, at r/s = 0, 0.2, 0.4, 0.6, 0.8, 1. */
const PANEL_WITH_BODY = [1, 1.16, 1.35, 1.55, 1.77, 2];

/** `PANEL_WITH_BODY` at the body radius over the semi-span `rs`. */
function panelWithBody(rs: number): number {
  const x = Math.min(1, Math.max(0, rs)) * (PANEL_WITH_BODY.length - 1);
  const i = Math.min(PANEL_WITH_BODY.length - 2, Math.floor(x));
  const a = PANEL_WITH_BODY[i] ?? 1;
  return a + ((PANEL_WITH_BODY[i + 1] ?? a) - a) * (x - i);
}

/**
 * The lift a panel and the body beside it have together over that of the panel alone, as one strip
 * on the body (W. C. Pitts, J. N. Nielsen and G. E. Kaattari, NACA Report 1307, slender-body
 * values): (1 + r/s)² for the angle of attack, `PANEL_WITH_BODY` for the deflection of an
 * all-moving panel. Only for files whose panels leave out the surface inside the fuselage. Its
 * skin drag is the fuselage's.
 */
function carryOver(
  s: FsimSurface,
  g: PanelGeometry,
  allMoving: FsimControl | undefined,
  lifting: Pick<Strip, 'chordDir' | 'normal' | 'liftSlope' | 'oswald' | 'aspectRatio' | 'airfoil'>,
): Strip {
  const inside = Math.abs(g.root.x);
  const rs = inside / (inside + s.spanM);
  const extra = (1 + rs) ** 2 - 1;
  const eta = -inside / 2 / s.spanM;
  return {
    ...lifting,
    surface: 'Fuselage',
    carriedFrom: s.name,
    kind: s.kind,
    side: g.side,
    point: pointAt(g, s.spanM, eta),
    spanDir: g.outboard,
    areaM2: extra * s.areaM2,
    chordM: s.rootChordM,
    tanSweepHalf: g.tanSweepHalf,
    airfoil: { ...lifting.airfoil, cd0: 0 },
    controls:
      allMoving === undefined
        ? []
        : [
            {
              control: allMoving.node,
              kind: allMoving.kind,
              tau: (panelWithBody(rs) - 1) / extra,
              fraction: 1,
              chordRatio: 1,
              clMaxPerRad: 0,
            },
          ],
    slatted: false,
    slatClMaxIncrement: 0,
  };
}

function buildStrips(
  fsim: FsimPhysics,
  data: AircraftFlightData,
  nodes: ReadonlyMap<string, Vec3>,
): Strip[] {
  const partners = biplanePartners(fsim.surfaces);
  const slatPoints = (fsim.slats?.nodes ?? [])
    .map((n) => nodes.get(n))
    .filter((p): p is Vec3 => p !== undefined);
  const strips: Strip[] = [];
  for (const s of fsim.surfaces) {
    const g = panelGeometry(s);
    const af = airfoilFor(data, s.name);
    if (af === undefined) {
      throw new Error(`build: no airfoil for ${s.name}`);
    }
    const partnerSurface = fsim.surfaces.find((p) => p.name === partners.get(s.name));
    const gapM =
      fsim.dimensions.gapM ?? (partnerSurface ? Math.abs(partnerSurface.ac.y - s.ac.y) : 0);
    // biplane: the mutual interference acts as a lower effective aspect ratio A / (1 + σ), which
    // raises the induced drag by 1 + σ and lowers the lift slope (Munk/Prandtl, spec §6.2)
    const sigma = partnerSurface ? biplaneSigma(gapM / fsim.dimensions.spanM) : 0;
    // panels that leave out the wing inside the fuselage: the whole wing's aspect ratio, and the
    // part inside carried by strips of its own (below)
    const grossM2 = s.kind === 'wing' ? fsim.dimensions.wingAreaGrossM2 : undefined;
    const planform = grossM2 === undefined ? g.aspectRatio : fsim.dimensions.spanM ** 2 / grossM2;
    const aspectRatio = planform / (1 + sigma);
    const liftSlope = datcomLiftSlope(aspectRatio, g.tanSweepHalf);
    const oswald = oswaldFactor(planform, s.sweepLeRad);
    const raw = Array.from({ length: STRIPS_PER_PANEL }, (_, i) => {
      const eta = (i + 0.5) / STRIPS_PER_PANEL;
      const chord = s.rootChordM + (s.tipChordM - s.rootChordM) * eta;
      return { i, eta, chord, area: (chord * s.spanM) / STRIPS_PER_PANEL };
    });
    const scale = s.areaM2 / raw.reduce((sum, r) => sum + r.area, 0);
    // trim tabs act through the bias of the linkage (spec §7.7): no strip effect of their own
    const controls = fsim.controls.filter(
      (c) => c.surface === s.name && !(TAB_KINDS as readonly string[]).includes(c.kind),
    );
    const clMaxPerRad = (c: (typeof controls)[number]): number => {
      const full =
        c.kind === 'flap'
          ? data.flaps && { clMax: data.flaps.clMaxIncrement, rad: c.maxRad }
          : c.kind === 'flaperon'
            ? data.flyByWire && {
                clMax: data.flyByWire.droopClMax,
                rad: data.flyByWire.droopDeg * DEG,
              }
            : c.kind === 'leading_edge_flap'
              ? data.flyByWire && { clMax: data.flyByWire.leadingEdgeClMax, rad: c.maxRad }
              : undefined;
      return full === undefined || full.rad <= 0 ? 0 : full.clMax / full.rad;
    };
    const slatEta = slatPoints
      .filter((p) => Math.sign(p.x) === g.side && s.kind === 'wing')
      .map((p) => etaOf(g, s.spanM, p));
    const slatFrom = slatEta.length === 0 ? Number.POSITIVE_INFINITY : Math.min(...slatEta);
    const inc = s.incidenceRad + riggingIncidenceDeg(data, s.kind, g.side) * DEG;
    const chordDir = vec3Normalize({
      x: Math.cos(inc) * FORWARD.x + Math.sin(inc) * g.baseNormal.x,
      y: Math.cos(inc) * FORWARD.y + Math.sin(inc) * g.baseNormal.y,
      z: Math.cos(inc) * FORWARD.z + Math.sin(inc) * g.baseNormal.z,
    });
    const normal = vec3Normalize({
      x: -Math.sin(inc) * FORWARD.x + Math.cos(inc) * g.baseNormal.x,
      y: -Math.sin(inc) * FORWARD.y + Math.cos(inc) * g.baseNormal.y,
      z: -Math.sin(inc) * FORWARD.z + Math.cos(inc) * g.baseNormal.z,
    });
    const partner = partners.get(s.name);
    const section = {
      alpha0Rad: af.alpha0Deg * DEG,
      clMax: af.clMax * data.calibration.clMax,
      cd0: af.cd0 * data.calibration.cd0,
      stallWidthRad: af.stallWidthDeg * DEG,
      cmAc: af.cmAc,
    };
    if (fsim.dimensions.wingAreaGrossM2 !== undefined && s.kind !== 'stab_v') {
      const allMoving = controls.find((c) => c.kind === 'elevator' && c.chordRatio >= 1);
      strips.push(
        carryOver(s, g, allMoving, {
          chordDir,
          normal,
          liftSlope,
          oswald,
          aspectRatio,
          airfoil: section,
        }),
      );
    }
    for (const r of raw) {
      const lo = r.i / STRIPS_PER_PANEL;
      const hi = (r.i + 1) / STRIPS_PER_PANEL;
      const stripControls: StripControl[] = [];
      for (const c of controls) {
        const e0 = etaOf(g, s.spanM, c.hinge[0]);
        const e1 = etaOf(g, s.spanM, c.hinge[1]);
        const overlap = Math.min(hi, Math.max(e0, e1)) - Math.max(lo, Math.min(e0, e1));
        if (overlap > 1e-6) {
          stripControls.push({
            control: c.node,
            kind: c.kind,
            tau: flapTau(c.chordRatio),
            fraction: Math.min(1, overlap / (hi - lo)),
            chordRatio: c.chordRatio,
            clMaxPerRad: clMaxPerRad(c),
            ...(c.kind === 'flap' && data.flaps?.cmIncrement !== undefined && c.maxRad > 0
              ? { cmPerRad: data.flaps.cmIncrement / c.maxRad }
              : {}),
          });
        }
      }
      strips.push({
        surface: s.name,
        kind: s.kind,
        side: g.side,
        point: pointAt(g, s.spanM, r.eta),
        chordDir,
        normal,
        spanDir: g.outboard,
        areaM2: r.area * scale,
        chordM: r.chord,
        liftSlope,
        oswald,
        aspectRatio,
        tanSweepHalf: g.tanSweepHalf,
        airfoil: section,
        controls: stripControls,
        slatted: hi > slatFrom,
        slatClMaxIncrement: hi > slatFrom ? (data.slats?.clMaxIncrement ?? 0) : 0,
        ...(partner === undefined ? {} : { biplanePartner: partner }),
      });
    }
  }
  return strips;
}

function buildBodies(data: AircraftFlightData): BodyElement[] {
  const k = data.calibration.cd0;
  return [
    ...data.bodies.map((b) => ({
      name: b.name,
      point: b.point,
      cdAM2: b.cdAM2 * k,
      sideCdAM2: b.sideCdAM2,
      gearTag: false,
    })),
    ...data.extraDrag.map((e) => ({
      name: e.name,
      point: e.point,
      cdAM2: e.cdAM2 * k,
      sideCdAM2: e.cdAM2,
      gearTag: e.tag === 'gear',
    })),
  ];
}

function buildAirbrakes(fsim: FsimPhysics): Airbrake[] {
  return fsim.controls
    .filter((c) => c.kind === 'airbrake')
    .map((c) => ({
      control: c.node,
      point: vec3Scale(vec3Add(c.hinge[0], c.hinge[1]), 0.5),
      areaM2: c.areaM2,
    }));
}

function nodePoint(nodes: ReadonlyMap<string, Vec3>, name: string): Vec3 {
  const p = nodes.get(name);
  if (p === undefined) {
    throw new Error(`build: node ${name} not found`);
  }
  return p;
}

const AXIS: Readonly<Record<string, Vec3>> = {
  '-Z': { x: 0, y: 0, z: -1 },
  Z: { x: 0, y: 0, z: 1 },
  '-X': { x: -1, y: 0, z: 0 },
  X: { x: 1, y: 0, z: 0 },
  '-Y': { x: 0, y: -1, z: 0 },
  Y: { x: 0, y: 1, z: 0 },
};

function axisVector(axis: string, what: string): Vec3 {
  const v = AXIS[axis];
  if (v === undefined) {
    throw new Error(`build: ${what} axis ${axis} is not one of ${Object.keys(AXIS).join(', ')}`);
  }
  return v;
}

function buildEngines(
  fsim: FsimPhysics,
  data: AircraftFlightData,
  nodes: ReadonlyMap<string, Vec3>,
): EngineElement[] {
  return fsim.engines.map((e, index) => {
    const d = data.engines[index];
    if (d === undefined) {
      throw new Error(`build: no flight data for engine ${index + 1}`);
    }
    return {
      index,
      fsim: e,
      data: d,
      thrustPoint: nodePoint(nodes, e.thrustPoint),
      thrustDir: axisVector(e.thrustDir, `${e.node} thrust`),
      spinAxis: axisVector(e.spinAxis, `${e.node} spin`),
      diameterM: e.propDiameterM,
    };
  });
}

const G0 = 9.80665;
const GEAR_DAMPING_RATIO = 0.6;
/** Sink speed a landing gear absorbs at its limit load when the flight data gives none, m/s. */
const DEFAULT_DESIGN_SINK_MS = 3;
/** Ultimate load over limit load (the usual airworthiness safety factor). */
const GEAR_ULTIMATE_FACTOR = 1.5;
/**
 * Deflection a tyre gives before its rim bottoms, over the wheel radius (assumed: a low-pressure
 * tyre deflects about half its section, the section being about 30 % of the wheel radius).
 */
const TYRE_DEFLECTION_FRACTION = 0.15;

/** Travel of a leg, m: its strut plus its tyre (a skid has none) acting as one spring. */
function legTravelM(l: FsimGearLeg): number {
  return l.strutTravelM + (l.kind === 'skid' ? 0 : TYRE_DEFLECTION_FRACTION * l.radiusM);
}

/**
 * Static load per leg from the lever arms about the centre of mass (along the body axis): the
 * main pair shares `W·l_other / (l_other + l_main)` equally, the nose or tail leg takes the rest.
 * Stiffness compresses each strut to half its travel under its static load; damping ratio 0.6.
 */
/**
 * Pitch (rad, + nose up) at which the main wheels and the nose or tail leg all touch level ground
 * with every strut at half travel (its static compression).
 */
export function restPitch(
  legs: readonly {
    readonly travelM: number;
    readonly contact: Vec3;
    readonly isMain: boolean;
  }[],
): number {
  const bottom = (group: typeof legs, p: number) =>
    group.reduce(
      (s, x) => s + x.contact.y * Math.cos(p) - x.contact.z * Math.sin(p) + 0.5 * x.travelM,
      0,
    ) / group.length;
  const mains = legs.filter((x) => x.isMain);
  const others = legs.filter((x) => !x.isMain);
  const f = (p: number) => bottom(mains, p) - bottom(others, p);
  let lo = -0.6;
  let hi = 0.6;
  for (let i = 0; i < 60; i++) {
    const mid = 0.5 * (lo + hi);
    if (Math.sign(f(mid)) === Math.sign(f(lo))) {
      lo = mid;
    } else {
      hi = mid;
    }
  }
  return 0.5 * (lo + hi);
}

/** Ground-adjustable incidence added to a panel by the rigging, deg. */
function riggingIncidenceDeg(data: AircraftFlightData, kind: string, side: number): number {
  const r = data.rigging;
  if (kind === 'stab_h') {
    return r?.stabilizerIncidenceDeg ?? 0;
  }
  if (kind === 'wing') {
    return -0.5 * side * (r?.wingIncidenceDifferenceDeg ?? 0);
  }
  if (kind === 'stab_v') {
    return r?.finOffsetDeg ?? 0;
  }
  return 0;
}

/** Fixed simulation step the app runs at, s (main.tsx). */
export const FLIGHT_STEP_S = 1 / 60;
/**
 * Share of a leg's carried mass's sliding speed that friction may remove in one step: 0.25 stops
 * it in about four steps, well inside the explicit integrator's stability limit.
 */
const FRICTION_STOP_FRACTION = 0.25;

function buildLegs(
  fsim: FsimPhysics,
  data: AircraftFlightData,
  nodes: ReadonlyMap<string, Vec3>,
): GearLegElement[] {
  const weight = fsim.mass.referenceKg * G0;
  const legs = fsim.gear.legs.map((l) => ({ l, contact: nodePoint(nodes, l.contact) }));
  const mains = legs.filter(({ l, contact }) => l.kind === 'wheel' && Math.abs(contact.x) > 0.1);
  const others = legs.filter((x) => !mains.includes(x));
  if (mains.length === 0 || others.length === 0) {
    throw new Error('build: gear needs a main pair and a nose or tail leg');
  }
  // load split from the horizontal lever arms in the attitude the aircraft rests in
  const pitch = restPitch(
    legs.map((x) => ({ ...x, travelM: legTravelM(x.l), isMain: mains.includes(x) })),
  );
  const horizontal = (xs: typeof legs) =>
    xs.reduce((s, x) => s + x.contact.y * Math.sin(pitch) + x.contact.z * Math.cos(pitch), 0) /
    xs.length;
  const zMain = horizontal(mains);
  const zOther = horizontal(others);
  const mainShare = zOther / (zOther - zMain);
  return legs.map(({ l, contact }, index) => {
    const isMain = mains.some((m) => m.l === l);
    const load = (isMain ? mainShare / mains.length : (1 - mainShare) / others.length) * weight;
    const travelM = legTravelM(l);
    const stiffness = load / (0.5 * travelM);
    const strut = {
      fsim: l,
      travelM,
      staticLoadN: load,
      stiffnessNm: stiffness,
      dampingNsm: 2 * GEAR_DAMPING_RATIO * Math.sqrt((stiffness * load) / G0),
    };
    const designSinkMs = data.crash?.gearSinkMs ?? DEFAULT_DESIGN_SINK_MS;
    return {
      index,
      contact,
      ...strut,
      ultimateLoadN: GEAR_ULTIMATE_FACTOR * landingLoadN(strut, designSinkMs),
      designSinkMs,
      frictionDampingNsm: (FRICTION_STOP_FRACTION * load) / G0 / FLIGHT_STEP_S,
      isMain,
      brakes: isMain && data.gear.brakes,
      steering: l.steerable || (l.kind === 'tail_wheel' && data.gear.tailWheelSteering),
    };
  });
}

/**
 * The fuselage's section at the wing, model frame: the visual model's `Fuselage` mesh within half a
 * metre of the wing strips; without that mesh, the colliders file's `Fuselage` primitive.
 */
function fuselageOf(
  files: LoadedAircraftFiles,
  strips: readonly { readonly kind: string; readonly point: Vec3 }[],
): { fuselage?: FuselageSection } {
  const mesh = files.partMeshes.find((m) => m.name === 'Fuselage')?.shown ?? [];
  const wingZ = strips.filter((s) => s.kind === 'wing').map((s) => s.point.z);
  const near =
    wingZ.length === 0
      ? []
      : mesh.filter((v) => v.z > Math.min(...wingZ) - 0.5 && v.z < Math.max(...wingZ) + 0.5);
  const primitive = files.primitives.find((q) => q.name === 'Fuselage');
  const section = near.length > 0 ? near : primitive === undefined ? [] : corners(primitive);
  if (section.length === 0) {
    return {};
  }
  const lo = (vs: readonly Vec3[], k: 'x' | 'y' | 'z') => Math.min(...vs.map((v) => v[k]));
  const hi = (vs: readonly Vec3[], k: 'x' | 'y' | 'z') => Math.max(...vs.map((v) => v[k]));
  return {
    fuselage: {
      x: (lo(section, 'x') + hi(section, 'x')) / 2,
      y: (lo(section, 'y') + hi(section, 'y')) / 2,
      halfWidthM: (hi(section, 'x') - lo(section, 'x')) / 2,
      halfHeightM: (hi(section, 'y') - lo(section, 'y')) / 2,
    },
  };
}

/**
 * Downwash at the tail. The model uses `ε = k · 2 CL_wing / (π A)`; k makes the slope dε/dα equal
 * DATCOM's estimate for the tail's place behind the wing (USAF DATCOM §4.4.1, M = 0):
 * `dε/dα = 4.44 (K_A K_λ K_H √cos Λc/4)^1.19` with `K_A = 1/A − 1/(1 + A^1.7)`,
 * `K_λ = (10 − 3λ)/7`, `K_H = (1 − |h_H/b|) / (2 l_H / b)^(1/3)`.
 */
function buildDownwash(fsim: FsimPhysics): DownwashLink | undefined {
  const wings = fsim.surfaces.filter((s) => s.kind === 'wing');
  const tails = fsim.surfaces.filter((s) => s.kind === 'stab_h');
  if (wings.length === 0 || tails.length === 0) {
    return undefined;
  }
  const mean = (xs: readonly FsimSurface[], f: (s: FsimSurface) => number) =>
    xs.reduce((sum, x) => sum + f(x) * x.areaM2, 0) / xs.reduce((sum, x) => sum + x.areaM2, 0);
  const b = fsim.dimensions.spanM;
  // a biplane sheds the downwash of its equivalent monoplane: A_eq = A·2/(1 + σ) for two equal
  // wings (Munk's span factor); a monoplane keeps A
  const biplane = fsim.dimensions.gapM !== undefined && wings.length >= 4;
  const sigma = biplane ? biplaneSigma((fsim.dimensions.gapM ?? 0) / b) : 0;
  const a = biplane ? (fsim.dimensions.aspectRatio * 2) / (1 + sigma) : fsim.dimensions.aspectRatio;
  const tailArmM = Math.abs(mean(tails, (s) => s.ac.z) - mean(wings, (s) => s.ac.z));
  const tailHeightM = mean(tails, (s) => s.ac.y) - mean(wings, (s) => s.ac.y);
  const taper = mean(wings, (s) => s.tipChordM / s.rootChordM);
  const sweepLe = mean(wings, (s) => s.sweepLeRad);
  const kA = 1 / a - 1 / (1 + a ** 1.7);
  const kLambda = (10 - 3 * taper) / 7;
  const kH = (1 - Math.abs(tailHeightM / b)) / Math.cbrt((2 * tailArmM) / b);
  const slope = 4.44 * (kA * kLambda * kH * Math.sqrt(Math.cos(sweepLe))) ** 1.19;
  // the slope the wing's strips have: over the half-chord sweep where the file gives the whole wing
  const taperTerm = (2 * (1 - taper)) / (a * (1 + taper));
  const swept = fsim.dimensions.wingAreaGrossM2 !== undefined;
  const wingSlope = datcomLiftSlope(a, Math.tan(sweepLe) - (swept ? taperTerm : 0));
  return {
    wingAreaM2: fsim.dimensions.wingAreaGrossM2 ?? wings.reduce((sum, w) => sum + w.areaM2, 0),
    wingAspectRatio: a,
    tailArmM,
    factor: (slope * Math.PI * a) / (2 * wingSlope),
  };
}

export function buildAirframe(files: LoadedAircraftFiles, data: AircraftFlightData): Airframe {
  const { fsim, nodes, hull, hullValid } = files;
  validateFlightData(data, fsim);
  const legs = buildLegs(fsim, data, nodes);
  const strips = buildStrips(fsim, data, nodes);
  const airframe: Airframe = {
    id: fsim.id,
    massKg: fsim.mass.referenceKg,
    inertiaBody: inertiaTensor(fsim.mass.inertia),
    strips,
    bodies: buildBodies(data),
    slenderBodies: data.slenderBodies ?? [],
    airbrakes: buildAirbrakes(fsim),
    ...fuselageOf(files, strips),
    engines: buildEngines(fsim, data, nodes),
    legs,
    groundPitchRad: restPitch(
      legs.map((g) => ({ travelM: g.travelM, contact: g.contact, isMain: g.isMain })),
    ),
    hull,
    hullValid,
    controls: fsim.controls,
    downwash: buildDownwash(fsim),
    nodes,
    data,
    fsim,
  };
  const built = buildParts(airframe, files.primitives, fsim.mass.budget);
  if (built === undefined) {
    return airframe;
  }
  const parts = withDrawnPoints(built, files.partMeshes);
  if (!hullValid) {
    // the exported hull is unusable: the part primitives' corners touch the ground instead
    const corners = { ...airframe, hull: cornerHull(parts), hullValid: true };
    const cornerParts = buildParts(corners, files.primitives, fsim.mass.budget);
    return cornerParts === undefined
      ? corners
      : { ...corners, parts: withDrawnPoints(cornerParts, files.partMeshes) };
  }
  return fsim.gear.retractable
    ? { ...airframe, parts, hullGearUp: gearUpHull(parts) }
    : { ...airframe, parts };
}
