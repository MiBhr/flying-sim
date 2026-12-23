// Validation of the b25 model files (development tool, Node standard library only).
// Run: npm run model:check:b25
// Every failure names the missing or invalid item. Exit code 1 if anything fails.

import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ID = 'b25';
const SCHEMA = 1;
const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '..', '..', '..');
const SHIPPED = path.join(REPO, 'public', 'models', ID);
const VISUAL = `${ID}.glb`;
const COLLIDERS = `${ID}_colliders.glb`;
// length without the guns, span: the manufacturer's figures; height: the plan's (the manufacturer prints
// 4.997 m, the training manual 4.80 m; README "Open points"), held to 5 %; track: the plan's
const PLAN = {
  length_m: 16.3,
  span_m: 20.591,
  height_m: 4.8,
  prop_diameter_m: 3.835,
  track_m: 5.89,
};
const HEIGHT_TOLERANCE = 0.05;
const WING_AREA_M2 = 56.65;
const GROUPS = ['Exterior', 'Cockpit', 'Engine_Bay'];
const WINGS = ['Wing_L', 'Wing_R'];
const LR = (names) => names.flatMap((n) => [`${n}_L`, `${n}_R`]);

const STATIC_NODES = [
  'Aircraft',
  ...GROUPS,
  'Fuselage',
  'Glazing',
  'Glazing_Frames',
  ...WINGS,
  ...LR(['Stab_H', 'Stab_V', 'Nacelle', 'Cowl', 'Engine', 'Exhaust', 'Oil_Tank']),
  ...LR(['Fuel_Tank_Front', 'Fuel_Tank_Rear', 'Fuel_Tank_Aux']),
  ...LR(['Nose_Art', 'Fuselage_Star']),
  'Bombs',
  'Bomb_Racks',
  'Bombsight',
  'Instrument_Panel',
  'Pedestal',
  'Navigator_Table',
  'Radio_Station',
  'Seat_Bombardier',
  'Seat_Navigator',
  'Seat_Radio',
  'Seat_Tail',
  'Tail_Bumper',
  'Gear_Oleo_Nose',
  'Prop_1_Disc',
  'Prop_2_Disc',
  'Cockpit_LOD1',
];
const HINGED = [
  ...LR(['Aileron', 'Elevator', 'Rudder', 'Flap_Inner', 'Flap_Outer']),
  ...LR(['Trim_Aileron', 'Trim_Elevator', 'Trim_Rudder']),
];
const PIVOT_NODES = [
  ...HINGED,
  'Window_Copilot',
  'Window_Pilot',
  'Hatch_Cockpit',
  'Bomb_Door_R',
  'Bomb_Door_L',
  'Gear_Door_Nose',
  'Hatch_Fwd',
  'Hatch_Aft',
  'Gun_Waist_R',
  'Gun_Waist_L',
  'Turret_Dorsal',
  'Turret_Dorsal_Guns',
  'Turret_Tail',
  'Turret_Tail_Guns',
  'Gun_Nose',
  'Gear_Door_Leg_R',
  'Gear_Door_Leg_L',
  'Gear_Door_Wheel_R',
  'Gear_Door_Wheel_L',
  'Prop_1',
  'Prop_2',
  'Gear_Main_R',
  'Gear_Oleo_Main_R',
  'Wheel_Main_R',
  'Gear_Main_L',
  'Gear_Oleo_Main_L',
  'Wheel_Main_L',
  'Gear_Nose',
  'Nose_Steer',
  'Wheel_Nose',
  'Instr_ASI_Needle',
  'Instr_Horizon_Bank',
  'Instr_Horizon_Bar',
  'Instr_Altimeter_Thousands',
  'Instr_Altimeter_Hundreds',
  'Instr_Turn_Needle',
  'Instr_DG_Card',
  'Instr_VSI_Needle',
  'Instr_ASI_Copilot_Needle',
  'Instr_Horizon_Copilot_Bank',
  'Instr_Horizon_Copilot_Bar',
  'Instr_Altimeter_Copilot_Thousands',
  'Instr_Altimeter_Copilot_Hundreds',
  'Instr_Turn_Copilot_Needle',
  'Instr_DG_Copilot_Card',
  'Instr_VSI_Copilot_Needle',
  'Instr_Clock_Hour',
  'Instr_Clock_Minute',
  'Instr_Manifold_1',
  'Instr_Manifold_2',
  'Instr_Tachometer_1',
  'Instr_Tachometer_2',
  'Instr_Suction_Needle',
  'Instr_Oil_Pressure_1',
  'Instr_Oil_Pressure_2',
  'Instr_Oil_Temp_1',
  'Instr_Oil_Temp_2',
  'Instr_Cylinder_Temp_1',
  'Instr_Cylinder_Temp_2',
  'Instr_Fuel_Pressure_1',
  'Instr_Fuel_Pressure_2',
  'Instr_Carb_Temp_1',
  'Instr_Carb_Temp_2',
  'Instr_Flaps_Needle',
  'Instr_Hydraulic_Needle',
  'Instr_Air_Temp_Needle',
  'Instr_Fuel_Main_1',
  'Instr_Fuel_Main_2',
  'Instr_Fuel_Aux_1',
  'Instr_Fuel_Aux_2',
  'Sw_Battery_L',
  'Sw_Battery_R',
  'Sw_Ignition_1',
  'Sw_Ignition_2',
  'Sw_Booster_1',
  'Sw_Booster_2',
  'Sw_Oil_Dilution',
  'Sw_Primer',
  'Sw_Starter_1',
  'Sw_Starter_2',
  'Sw_Landing_Light_L',
  'Sw_Landing_Light_R',
  'Sw_Nav_Lights',
  'Sw_Pitot_Heat',
  'Ctl_Feather_1',
  'Ctl_Feather_2',
  'Ctl_Yoke',
  'Ctl_Yoke_Wheel',
  'Ctl_Rudder_Pedals',
  'Ctl_Yoke_Copilot',
  'Ctl_Yoke_Wheel_Copilot',
  'Ctl_Rudder_Pedals_Copilot',
  'Ctl_Throttle_1',
  'Ctl_Prop_1',
  'Ctl_Mixture_1',
  'Ctl_Supercharger_1',
  'Ctl_Carb_Heat_1',
  'Ctl_Throttle_2',
  'Ctl_Prop_2',
  'Ctl_Mixture_2',
  'Ctl_Supercharger_2',
  'Ctl_Carb_Heat_2',
  'Ctl_Flaps',
  'Ctl_Gear',
  'Ctl_Cowl_Flaps_1',
  'Ctl_Cowl_Flaps_2',
  'Ctl_Trim_Elevator',
  'Ctl_Trim_Aileron',
  'Ctl_Trim_Rudder',
  'Ctl_Parking_Brake',
  'Ctl_Bomb_Doors',
  'Ctl_Bomb_Release',
];
const POINTS = [
  'Pt_Thrust_1',
  'Pt_Exhaust_1',
  'Pt_Thrust_2',
  'Pt_Exhaust_2',
  'Pt_Gear_Contact_Main_R',
  'Pt_Gear_Contact_Main_L',
  'Pt_Gear_Contact_Nose',
  'Pt_Hand_L',
  'Pt_Hand_R',
  'Pt_Eye',
  'Pt_Eye_Copilot',
  'Pt_Eye_Bombardier',
  'Pt_Eye_Turret',
  'Pt_Eye_Waist',
  'Pt_Eye_Tail',
  'Pt_Head_Pivot',
  'Pt_Pitot',
  'Pt_Landing_Light',
  'Pt_Cam_Chase',
  'Pt_Cam_Tail',
  'Pt_Cam_Wing_R',
  'Pt_Cam_Wing_L',
  'Pt_AC_Wing',
  'Pt_AC_Stab_H',
  'Pt_AC_Stab_V',
];

const failures = [];
const fail = (msg) => failures.push(msg);

// ---------------------------------------------------------------------------------------------
// glb reading
// ---------------------------------------------------------------------------------------------
function readGlb(file) {
  const data = fs.readFileSync(file);
  if (data.toString('latin1', 0, 4) !== 'glTF' || data.readUInt32LE(4) !== 2) {
    throw new Error(`${file}: not a glTF 2 binary`);
  }
  const jsonLen = data.readUInt32LE(12);
  const json = JSON.parse(data.toString('utf8', 20, 20 + jsonLen));
  const binStart = 20 + jsonLen + 8;
  const bin = data.subarray(binStart, binStart + data.readUInt32LE(20 + jsonLen));
  return { json, bin, size: data.length, bytes: data };
}

const COMPONENTS = { VEC3: 3, VEC2: 2, SCALAR: 1 };

function accessor(glb, index) {
  const acc = glb.json.accessors[index];
  const view = glb.json.bufferViews[acc.bufferView];
  const n = COMPONENTS[acc.type];
  const size = { 5126: 4, 5125: 4, 5123: 2, 5121: 1 }[acc.componentType];
  const stride = view.byteStride ?? n * size;
  const base = (view.byteOffset ?? 0) + (acc.byteOffset ?? 0);
  const out =
    acc.componentType === 5126 ? new Float64Array(acc.count * n) : new Uint32Array(acc.count * n);
  for (let i = 0; i < acc.count; i++) {
    for (let k = 0; k < n; k++) {
      const o = base + i * stride + k * size;
      out[i * n + k] =
        acc.componentType === 5126
          ? glb.bin.readFloatLE(o)
          : acc.componentType === 5125
            ? glb.bin.readUInt32LE(o)
            : acc.componentType === 5123
              ? glb.bin.readUInt16LE(o)
              : glb.bin.readUInt8(o);
    }
  }
  return out;
}

function mul(a, b) {
  const o = new Array(16).fill(0);
  for (let r = 0; r < 4; r++)
    for (let c = 0; c < 4; c++)
      for (let k = 0; k < 4; k++) o[r * 4 + c] += a[r * 4 + k] * b[k * 4 + c];
  return o;
}

function localMatrix(n) {
  const [x, y, z, w] = n.rotation ?? [0, 0, 0, 1];
  const [sx, sy, sz] = n.scale ?? [1, 1, 1];
  const [tx, ty, tz] = n.translation ?? [0, 0, 0];
  return [
    (1 - 2 * (y * y + z * z)) * sx,
    2 * (x * y - z * w) * sy,
    2 * (x * z + y * w) * sz,
    tx,
    2 * (x * y + z * w) * sx,
    (1 - 2 * (x * x + z * z)) * sy,
    2 * (y * z - x * w) * sz,
    ty,
    2 * (x * z - y * w) * sx,
    2 * (y * z + x * w) * sy,
    (1 - 2 * (x * x + y * y)) * sz,
    tz,
    0,
    0,
    0,
    1,
  ];
}

function index(glb) {
  const nodes = glb.json.nodes;
  const parent = new Array(nodes.length).fill(-1);
  nodes.forEach((n, i) => {
    for (const c of n.children ?? []) parent[c] = i;
  });
  const byName = new Map(nodes.map((n, i) => [n.name, i]));
  const world = new Array(nodes.length);
  const worldOf = (i) => {
    if (!world[i]) {
      const l = localMatrix(nodes[i]);
      world[i] = parent[i] < 0 ? l : mul(worldOf(parent[i]), l);
    }
    return world[i];
  };
  nodes.forEach((_, i) => {
    worldOf(i);
  });
  return { nodes, parent, byName, world };
}

const SKIN = ['Mat_Skin', 'Mat_Blue'];

/** Relief, roughness and ambient occlusion: every part that should have them does (README "Surface"). */
function checkSurface(glb) {
  const { materials, meshes, textures, images } = glb.json;
  const image = (t) => images[textures[t?.index]?.source]?.name;
  for (const name of [...SKIN, 'Mat_Markings']) {
    const m = materials.find((x) => x.name === name);
    const pbr = m?.pbrMetallicRoughness;
    const uv = name === 'Mat_Markings' ? 1 : 0;
    if (image(m?.normalTexture) !== 'Tex_Skin_Normal') fail(`${name}: no Tex_Skin_Normal`);
    // the markings are paint on bare metal: the skin's relief, but a finish of their own
    if ((image(pbr?.metallicRoughnessTexture) === 'Tex_Skin_ORM') !== (uv === 0))
      fail(`${name}: Tex_Skin_ORM belongs to the bare skin only`);
    if (uv === 0 && image(pbr?.baseColorTexture) !== 'Tex_Skin') fail(`${name}: no Tex_Skin`);
    if ((m?.normalTexture?.texCoord ?? 0) !== uv) fail(`${name}: relief not on TEXCOORD_${uv}`);
  }
  for (const m of materials)
    if (m.extras?.color0 !== 'occlusion') fail(`material ${m.name}: extras.color0 missing`);
  for (const mesh of meshes) {
    for (const p of mesh.primitives) {
      const name = materials[p.material].name;
      if (p.attributes.COLOR_0 === undefined) fail(`${mesh.name} (${name}): no occlusion`);
      if (SKIN.includes(name) && p.attributes.TEXCOORD_0 === undefined)
        fail(`${mesh.name} (${name}): no UVs`);
      if (name === 'Mat_Markings' && p.attributes.TEXCOORD_1 === undefined)
        fail(`${mesh.name}: markings without their place on the skin`);
    }
  }
}

/** World-space vertex positions and triangle count of a mesh node. */
function meshWorld(glb, idx, i) {
  const node = idx.nodes[i];
  const m = idx.world[i];
  const pts = [];
  let tris = 0;
  for (const prim of glb.json.meshes[node.mesh].primitives) {
    const p = accessor(glb, prim.attributes.POSITION);
    for (let k = 0; k < p.length; k += 3) {
      pts.push([
        m[0] * p[k] + m[1] * p[k + 1] + m[2] * p[k + 2] + m[3],
        m[4] * p[k] + m[5] * p[k + 1] + m[6] * p[k + 2] + m[7],
        m[8] * p[k] + m[9] * p[k + 1] + m[10] * p[k + 2] + m[11],
      ]);
    }
    tris +=
      (prim.indices !== undefined ? glb.json.accessors[prim.indices].count : p.length / 3) / 3;
  }
  return { pts, tris };
}

function bbox(pts) {
  const lo = [Infinity, Infinity, Infinity];
  const hi = [-Infinity, -Infinity, -Infinity];
  for (const p of pts)
    for (let k = 0; k < 3; k++) {
      if (p[k] < lo[k]) lo[k] = p[k];
      if (p[k] > hi[k]) hi[k] = p[k];
    }
  return { lo, hi };
}

const isIdentityRotation = (n) =>
  !n.rotation ||
  (Math.abs(n.rotation[0]) < 1e-6 &&
    Math.abs(n.rotation[1]) < 1e-6 &&
    Math.abs(n.rotation[2]) < 1e-6 &&
    Math.abs(Math.abs(n.rotation[3]) - 1) < 1e-6);

function eigenvaluesSym3(a) {
  // a = [[a00,a01,a02],[a01,a11,a12],[a02,a12,a22]]
  const p1 = a[0][1] ** 2 + a[0][2] ** 2 + a[1][2] ** 2;
  const q = (a[0][0] + a[1][1] + a[2][2]) / 3;
  const p2 = (a[0][0] - q) ** 2 + (a[1][1] - q) ** 2 + (a[2][2] - q) ** 2 + 2 * p1;
  const p = Math.sqrt(p2 / 6);
  const b = a.map((row, i) => row.map((v, j) => (v - (i === j ? q : 0)) / p));
  const det =
    b[0][0] * (b[1][1] * b[2][2] - b[1][2] * b[2][1]) -
    b[0][1] * (b[1][0] * b[2][2] - b[1][2] * b[2][0]) +
    b[0][2] * (b[1][0] * b[2][1] - b[1][1] * b[2][0]);
  const phi = Math.acos(Math.max(-1, Math.min(1, det / 2))) / 3;
  const e1 = q + 2 * p * Math.cos(phi);
  const e3 = q + 2 * p * Math.cos(phi + (2 * Math.PI) / 3);
  return [e3, 3 * q - e1 - e3, e1];
}

// ---------------------------------------------------------------------------------------------
// checks
// ---------------------------------------------------------------------------------------------
function checkFiles() {
  const present = fs.existsSync(SHIPPED) ? fs.readdirSync(SHIPPED).sort() : [];
  const expected = [VISUAL, COLLIDERS].sort();
  if (JSON.stringify(present) !== JSON.stringify(expected)) {
    fail(
      `public/models/${ID}: expected exactly ${expected.join(', ')}; found ${present.join(', ') || 'nothing'}`,
    );
    return false;
  }
  for (const f of expected) {
    const built = path.join(HERE, 'out', f);
    if (
      fs.existsSync(built) &&
      !fs.readFileSync(built).equals(fs.readFileSync(path.join(SHIPPED, f)))
    ) {
      fail(`${f}: the shipped copy differs from the pipeline's out/ file (re-run export.py)`);
    }
  }
  return true;
}

function checkFsimHeader(root) {
  const raw = root?.extras?.fsim;
  if (typeof raw !== 'string') {
    fail('Aircraft.extras.fsim: missing or not a JSON string');
    return null;
  }
  let f;
  try {
    f = JSON.parse(raw);
  } catch (e) {
    fail(`Aircraft.extras.fsim: invalid JSON (${e.message})`);
    return null;
  }
  if (f.domain !== 'aircraft')
    fail(`fsim.domain: expected "aircraft", got ${JSON.stringify(f.domain)}`);
  if (f.id !== ID) fail(`fsim.id: expected "${ID}", got ${JSON.stringify(f.id)}`);
  if (f.schema !== SCHEMA) fail(`fsim.schema: expected ${SCHEMA}, got ${JSON.stringify(f.schema)}`);
  if (f.frame?.units !== 'm,kg,deg')
    fail(`fsim.frame.units: expected "m,kg,deg", got ${JSON.stringify(f.frame?.units)}`);
  if (f.frame?.forward !== '-Z' || f.frame?.right !== '+X' || f.frame?.up !== '+Y') {
    fail('fsim.frame: expected forward -Z, right +X, up +Y');
  }
  return failures.length
    ? f.domain === 'aircraft' && f.id === ID && f.schema === SCHEMA
      ? f
      : null
    : f;
}

function checkNodes(_glb, idx) {
  const has = (n) => idx.byName.has(n);
  for (const n of [...STATIC_NODES, ...POINTS]) if (!has(n)) fail(`node missing: ${n}`);
  for (const n of PIVOT_NODES) {
    if (!has(n)) {
      fail(`pivot missing: ${n}`);
      continue;
    }
    const node = idx.nodes[idx.byName.get(n)];
    if (!has(`${n}_Mesh`)) fail(`pivot ${n}: child mesh ${n}_Mesh missing`);
    else if (idx.parent[idx.byName.get(`${n}_Mesh`)] !== idx.byName.get(n))
      fail(`${n}_Mesh: not a child of ${n}`);
    if (!isIdentityRotation(node)) fail(`pivot ${n}: rest rotation is not identity`);
    if (node.mesh !== undefined)
      fail(`pivot ${n}: must be an empty, the geometry belongs in ${n}_Mesh`);
  }
  for (const n of HINGED) {
    if (!has(`${n}_Hinge`)) fail(`hinge frame missing: ${n}_Hinge`);
    else if (idx.parent[idx.byName.get(n)] !== idx.byName.get(`${n}_Hinge`))
      fail(`${n}: not a child of ${n}_Hinge`);
  }
  for (const n of POINTS) {
    if (has(n) && !isIdentityRotation(idx.nodes[idx.byName.get(n)]))
      fail(`${n}: rotation is not identity`);
  }
  idx.nodes.forEach((n) => {
    if (n.name.startsWith('COL_')) fail(`visual file contains collision node ${n.name}`);
    if (n.scale?.some((s) => Math.abs(s - 1) > 1e-6)) fail(`${n.name}: node scale is not 1`);
  });
  // every mesh node sits under exactly one group
  idx.nodes.forEach((n, i) => {
    if (n.mesh === undefined) return;
    const groups = [];
    for (let p = idx.parent[i]; p >= 0; p = idx.parent[p])
      if (GROUPS.includes(idx.nodes[p].name)) groups.push(idx.nodes[p].name);
    if (groups.length !== 1)
      fail(
        `${n.name}: under ${groups.length} groups (${groups.join(', ') || 'none'}), expected exactly one`,
      );
    if (typeof n.extras?.lod !== 'number') fail(`${n.name}: extras.lod missing`);
  });
  for (const g of GROUPS)
    if (has(g) && idx.nodes[idx.parent[idx.byName.get(g)]]?.name !== 'Aircraft')
      fail(`group ${g}: not a child of Aircraft`);
}

function checkCockpitExtras(idx, f) {
  const listed = new Set([
    ...(f.cockpit?.instruments ?? []).map((x) => x.node),
    ...(f.cockpit?.controls ?? []).map((x) => x.node),
    ...(f.cockpit?.switches ?? []).map((x) => x.node),
  ]);
  for (const n of listed) if (!idx.byName.has(n)) fail(`fsim.cockpit lists ${n}, node missing`);
  for (const node of idx.nodes) {
    const name = node.name;
    if (/_Mesh$|_Hinge$|_LOD\d$|_Plate$/.test(name)) continue;
    const ex = node.extras ?? {};
    if (/^Instr_/.test(name) && ex.instrument !== undefined) {
      const s = ex.instrument?.scale;
      if (!Array.isArray(s) || s.length < 2) {
        fail(`${name}: extras.instrument.scale missing`);
      } else {
        for (let k = 1; k < s.length; k++) {
          if (!(s[k].value > s[k - 1].value))
            fail(`${name}: scale values not increasing at index ${k}`);
          const at = (p) => (ex.instrument.travel ? p.offset_m : p.angle_deg);
          const step = at(s[k]) - at(s[k - 1]);
          if (!(step !== 0 && Math.sign(step) === Math.sign(at(s[1]) - at(s[0]))))
            fail(`${name}: scale positions non-monotonic at index ${k}`);
        }
      }
      if (!ex.instrument?.quantity) fail(`${name}: extras.instrument.quantity missing`);
      if (!listed.has(name)) fail(`${name}: not listed in fsim.cockpit.instruments`);
    } else if (/^Ctl_/.test(name)) {
      const c = ex.control;
      const axes = c?.axes ?? (c ? [c] : []);
      if (!axes.length) fail(`${name}: extras.control missing`);
      for (const a of axes) {
        if (!(typeof a.min === 'number' && typeof a.max === 'number' && a.min < a.max))
          fail(`${name}: control range min/max invalid`);
        else if (!(a.min <= a.rest && a.rest <= a.max)) fail(`${name}: rest outside min..max`);
        if (!a.axis) fail(`${name}: control axis missing`);
      }
      if (!listed.has(name)) fail(`${name}: not listed in fsim.cockpit.controls`);
    } else if (/^(Sw|Knob|Btn|Brk)_/.test(name)) {
      if (!Array.isArray(ex.positions) || ex.positions.length < 2)
        fail(`${name}: extras.positions missing`);
      if (!listed.has(name)) fail(`${name}: not listed in fsim.cockpit.switches`);
    }
  }
  for (const l of f.cockpit?.lamps ?? [])
    if (!idx.byName.has(l.node)) fail(`fsim.cockpit.lamps: node ${l.node} missing`);
}

function checkBlocks(_glb, idx, f, meshes) {
  const has = (n) => idx.byName.has(n);
  const need = (what, n) => {
    if (!has(n)) fail(`${what}: node ${n} missing`);
  };
  // controls <-> nodes
  const ctl = new Map((f.controls ?? []).map((c) => [c.node, c]));
  for (const n of HINGED) if (!ctl.has(n)) fail(`fsim.controls: no entry for node ${n}`);
  for (const [n, c] of ctl) {
    need('fsim.controls', n);
    if (!HINGED.includes(n)) fail(`fsim.controls: ${n} is not a hinged surface of this aircraft`);
    if (!(c.min_deg < c.max_deg && c.min_deg <= c.rest_deg && c.rest_deg <= c.max_deg))
      fail(`fsim.controls ${n}: min/max do not bracket rest_deg`);
    if (c.axis !== 'X') fail(`fsim.controls ${n}: axis must be X`);
    if (!c.positive) fail(`fsim.controls ${n}: positive direction missing`);
    if (!(c.area_m2 > 0) || !(c.chord_ratio > 0 && c.chord_ratio < 1))
      fail(`fsim.controls ${n}: area_m2/chord_ratio invalid`);
    const m = meshes.get(`${n}_Mesh`);
    if (m && Array.isArray(c.hinge_m)) {
      const b = bbox(m.pts);
      for (const h of c.hinge_m) {
        const p = [h.x, h.y, h.z];
        if (p.some((v, k) => v < b.lo[k] - 0.03 || v > b.hi[k] + 0.03))
          fail(`fsim.controls ${n}: hinge point ${JSON.stringify(h)} is not on the surface`);
      }
      // the pivot must lie on the hinge line
      const o = idx.world[idx.byName.get(n)];
      const a = c.hinge_m[0];
      const d = [c.hinge_m[1].x - a.x, c.hinge_m[1].y - a.y, c.hinge_m[1].z - a.z];
      const r = [o[3] - a.x, o[7] - a.y, o[11] - a.z];
      const cr = [d[1] * r[2] - d[2] * r[1], d[2] * r[0] - d[0] * r[2], d[0] * r[1] - d[1] * r[0]];
      if (Math.hypot(...cr) / Math.hypot(...d) > 0.002)
        fail(`fsim.controls ${n}: pivot is not on the hinge line`);
      // local X of the pivot = hinge direction
      const lx = [o[0], o[4], o[8]];
      const dot = Math.abs(lx[0] * d[0] + lx[1] * d[1] + lx[2] * d[2]) / Math.hypot(...d);
      if (dot < 0.9999) fail(`fsim.controls ${n}: local X is not the hinge axis`);
    }
  }
  // surfaces
  const surf = new Map((f.surfaces ?? []).map((s) => [s.name, s]));
  for (const n of [...WINGS, ...LR(['Stab_H', 'Stab_V'])])
    if (!surf.has(n)) fail(`fsim.surfaces: no entry for ${n}`);
  for (const [n, s] of surf) {
    need('fsim.surfaces', n);
    for (const k of ['area_m2', 'span_m', 'mac_m', 'root_chord_m', 'tip_chord_m'])
      if (!(s[k] > 0)) fail(`fsim.surfaces ${n}.${k}: missing or not positive`);
  }
  for (const [l, r] of [WINGS, ['Stab_H_L', 'Stab_H_R'], ['Stab_V_L', 'Stab_V_R']]) {
    const a = surf.get(l);
    const b = surf.get(r);
    if (a && b && Math.abs(a.area_m2 - b.area_m2) > 1e-4 * b.area_m2)
      fail(`fsim.surfaces: ${l} and ${r} areas differ (${a.area_m2} vs ${b.area_m2})`);
  }
  // engines: two, left and right
  if (!Array.isArray(f.engines) || f.engines.length !== 2)
    fail('fsim.engines: expected exactly two engines');
  for (const e of f.engines ?? []) {
    need('fsim.engines', e.node);
    need('fsim.engines', e.thrust_point);
    need('fsim.engines', e.disc);
    for (const n of e.rotating_nodes ?? []) need('fsim.engines.rotating_nodes', n);
    if (Math.abs(e.prop_diameter_m - PLAN.prop_diameter_m) > 0.01 * PLAN.prop_diameter_m)
      fail(`fsim.engines.prop_diameter_m: ${e.prop_diameter_m} is not ${PLAN.prop_diameter_m}`);
    if (e.blades !== 3) fail(`fsim.engines ${e.node}: expected 3 blades`);
  }
  const t1 = idx.world[idx.byName.get('Pt_Thrust_1')];
  const t2 = idx.world[idx.byName.get('Pt_Thrust_2')];
  if (t1 && t2 && !(t1[3] < 0 && t2[3] > 0))
    fail('engines: Prop_1 must be the left, Prop_2 the right');
  // gear: retractable, tricycle, with doors
  if (f.gear?.retractable !== true || f.gear?.configuration !== 'tricycle')
    fail('fsim.gear: expected retractable tricycle gear');
  for (const leg of f.gear?.legs ?? []) {
    need('fsim.gear.legs', leg.strut);
    need('fsim.gear.legs', leg.contact);
    if (leg.wheel) need('fsim.gear.legs', leg.wheel);
    for (const d of leg.doors ?? []) need('fsim.gear.legs.doors', d.node);
    need('fsim.gear.legs.retract', leg.retract?.node);
    need('fsim.gear.legs.oleo', leg.oleo?.node);
    const g = idx.nodes[idx.byName.get(leg.contact)]?.extras?.gear;
    if (
      !g ||
      typeof g.radius_m !== 'number' ||
      typeof g.strut_travel_m !== 'number' ||
      g.spring_axis !== '+Y'
    )
      fail(`${leg.contact}: extras.gear invalid`);
  }
  for (const s of ['Main_L', 'Main_R', 'Nose']) {
    const c = idx.nodes[idx.byName.get(`Gear_${s}`)]?.extras?.control;
    if (c?.kind !== 'gear_retraction' || !(c.min < c.max))
      fail(`Gear_${s}: retraction control invalid`);
  }
  if (Math.abs((f.gear?.track_m ?? 0) - PLAN.track_m) > 0.01 * PLAN.track_m)
    fail(`fsim.gear.track_m: ${f.gear?.track_m} is not the plan's ${PLAN.track_m}`);
  for (const n of [f.eye, ...Object.values(f.eyes ?? {})])
    if (!has(n ?? '')) fail(`fsim.eye(s): node ${n} missing`);
  if (Object.keys(f.eyes ?? {}).length !== 5) fail('fsim.eyes: expected five more crew stations');
  if (JSON.stringify(f.groups) !== JSON.stringify(GROUPS))
    fail(`fsim.groups: expected ${GROUPS.join(', ')}`);
  // blocks for the movable parts that exist
  if (!Array.isArray(f.flap_detents_deg) || f.flap_detents_deg[0] !== 0)
    fail('fsim.flap_detents_deg: missing (the aircraft has slotted flaps)');
  if ('slats' in f) fail('fsim.slats: the aircraft has none');
  for (const n of f.bomb_bay?.doors ?? []) need('fsim.bomb_bay', n);
  if (!(f.bomb_bay?.doors?.length === 2)) fail('fsim.bomb_bay.doors: expected 2 doors');
  for (const g of f.guns ?? []) need('fsim.guns', g.node);
  if ('canopy' in f) fail('fsim.canopy: block present but the canopy is not modelled as moving');
  for (const n of idx.nodes)
    if (/^(Canopy_Hinge|Tail_Wheel|Slat_|Spoiler|Airbrake)/.test(n.name))
      fail(`${n.name}: node exists without a block in fsim`);
}

function checkMass(f) {
  const m = f.mass;
  if (!m) {
    fail('fsim.mass: missing');
    return;
  }
  for (const k of ['x', 'y', 'z'])
    if (m.cg_m?.[k] !== 0) fail(`fsim.mass.cg_m.${k}: must be 0 (origin = centre of mass)`);
  const t = m.inertia_kgm2 ?? {};
  for (const k of ['Ixx', 'Iyy', 'Izz', 'Ixy', 'Ixz', 'Iyz'])
    if (typeof t[k] !== 'number') fail(`fsim.mass.inertia_kgm2.${k}: missing`);
  const ev = eigenvaluesSym3([
    [t.Ixx, -t.Ixy, -t.Ixz],
    [-t.Ixy, t.Iyy, -t.Iyz],
    [-t.Ixz, -t.Iyz, t.Izz],
  ]);
  if (!(ev[0] > 0))
    fail(
      `fsim.mass.inertia_kgm2: not positive definite (principal ${ev.map((v) => v.toFixed(2))})`,
    );
  if (!(ev[0] + ev[1] >= ev[2] * (1 - 1e-9)))
    fail('fsim.mass.inertia_kgm2: triangle inequality violated');
  const sum = (m.budget ?? []).reduce((s, b) => s + b.kg, 0);
  if (Math.abs(sum - m.reference_kg) > 1e-6)
    fail(`fsim.mass: budget sums to ${sum} kg, reference_kg is ${m.reference_kg}`);
  if (!(m.empty_kg > 0 && m.empty_kg < m.reference_kg && m.reference_kg <= m.max_takeoff_kg))
    fail('fsim.mass: empty/reference/max_takeoff out of order');
  const mom = [0, 0, 0];
  for (const b of m.budget ?? []) {
    mom[0] += b.kg * b.cg_m.x;
    mom[1] += b.kg * b.cg_m.y;
    mom[2] += b.kg * b.cg_m.z;
  }
  if (mom.some((v) => Math.abs(v / sum) > 1e-4))
    fail(
      `fsim.mass: the budget's centre of mass is not the origin (${mom.map((v) => (v / sum).toFixed(5))})`,
    );
}

/** Largest distance from a mirrored point of `a` to the nearest point of `b`, m; Infinity above 2 mm. */
function mirrorError(a, b) {
  const cell = 0.002;
  const grid = new Map();
  const key = (p) => p.map((v) => Math.round(v / cell)).join(',');
  for (const p of b) {
    const k = key(p);
    if (!grid.has(k)) grid.set(k, []);
    grid.get(k).push(p);
  }
  let worst = 0;
  for (const p of a) {
    const q = [-p[0], p[1], p[2]];
    const c = q.map((v) => Math.round(v / cell));
    let best = Infinity;
    for (let dx = -1; dx <= 1; dx++)
      for (let dy = -1; dy <= 1; dy++)
        for (let dz = -1; dz <= 1; dz++)
          for (const r of grid.get(`${c[0] + dx},${c[1] + dy},${c[2] + dz}`) ?? [])
            best = Math.min(best, Math.hypot(r[0] - q[0], r[1] - q[1], r[2] - q[2]));
    worst = Math.max(worst, best);
  }
  return worst;
}

function checkGeometry(glb, idx, f, meshes) {
  // dimensions against the plan (1 %) and bounds against the file
  const all = [];
  const trisByGroup = { Exterior: 0, Cockpit: 0, Engine_Bay: 0 };
  idx.nodes.forEach((n, i) => {
    if (n.mesh === undefined) return;
    const m = meshes.get(n.name);
    let g = null;
    for (let p = idx.parent[i]; p >= 0; p = idx.parent[p])
      if (GROUPS.includes(idx.nodes[p].name)) g = idx.nodes[p].name;
    if (n.extras?.lod === 0) {
      for (const p of m.pts) all.push(p);
      if (g) trisByGroup[g] += m.tris;
    }
  });
  const b = bbox(all);
  const d = f.dimensions ?? {};
  // the published length is the airframe's: guns, propellers, aerials and the nose gun's muzzle reach further
  const frame = [];
  for (const [name, m] of meshes)
    if (!/^(Prop_|Gun|Turret_|Pitot|Aerial|Ammunition|Instr_)|_LOD\d$/.test(name))
      frame.push(...m.pts);
  const fb = bbox(frame);
  const dims = { length_m: fb.hi[2] - fb.lo[2], span_m: b.hi[0] - b.lo[0] };
  for (const k of ['length_m', 'span_m']) {
    if (Math.abs(dims[k] - PLAN[k]) > 0.01 * PLAN[k])
      fail(
        `geometry ${k}: ${dims[k].toFixed(4)} differs from the plan's ${PLAN[k]} by more than 1 %`,
      );
    if (Math.abs(dims[k] - d[k]) > 0.001)
      fail(`fsim.dimensions.${k}: ${d[k]} does not match the geometry (${dims[k].toFixed(4)})`);
  }
  if (Math.abs(d.height_m - PLAN.height_m) > HEIGHT_TOLERANCE * PLAN.height_m)
    fail(
      `fsim.dimensions.height_m: ${d.height_m} differs from the plan's ${PLAN.height_m} by more than ${HEIGHT_TOLERANCE * 100} %`,
    );
  const wa = f.dimensions?.wing_area_gross_m2;
  if (!(Math.abs(wa - WING_AREA_M2) <= 0.02 * WING_AREA_M2))
    fail(
      `fsim.dimensions.wing_area_gross_m2: ${wa} differs from the published ${WING_AREA_M2} m2 by more than 2 %`,
    );
  for (const k of ['wing_area_m2', 'wing_area_gross_m2', 'mac_m', 'aspect_ratio'])
    if (!(d[k] > 0)) fail(`fsim.dimensions.${k}: missing`);
  for (let k = 0; k < 3; k++) {
    const ax = 'xyz'[k];
    if (
      Math.abs(f.bounds_m?.min?.[ax] - b.lo[k]) > 0.001 ||
      Math.abs(f.bounds_m?.max?.[ax] - b.hi[k]) > 0.001
    )
      fail(`fsim.bounds_m.${ax}: does not match the geometry`);
  }
  // nose towards -Z, up +Y
  const prop = idx.world[idx.byName.get('Prop_1')];
  const rud = idx.world[idx.byName.get('Rudder_L')];
  if (prop && rud && !(prop[11] < rud[11])) fail('orientation: the nose is not towards -Z');
  const wing = meshes.get('Wing_R');
  const wheel = idx.world[idx.byName.get('Wheel_Main_R')];
  if (wing && wheel && !(bbox(wing.pts).lo[1] > wheel[7])) fail('orientation: +Y is not up');
  if (wing && !(bbox(wing.pts).hi[0] > 4)) fail('orientation: Wing_R is not on +X');

  // budgets
  const lim = f.budgets?.limits ?? {};
  const t = f.budgets?.tris ?? {};
  const map = { Exterior: 'exterior_lod0', Cockpit: 'cockpit_lod0', Engine_Bay: 'engine_bay_lod0' };
  for (const [g, key] of Object.entries(map)) {
    if (trisByGroup[g] !== t[key])
      fail(`fsim.budgets.tris.${key}: ${t[key]} but the file has ${trisByGroup[g]}`);
    if (!(trisByGroup[g] <= lim[key]))
      fail(`triangle budget exceeded: ${key} ${trisByGroup[g]} > ${lim[key]}`);
  }
  let texBytes = 0;
  for (const img of glb.json.images ?? []) {
    const v = glb.json.bufferViews[img.bufferView];
    const o = v.byteOffset ?? 0;
    if (glb.bin.toString('latin1', o + 1, o + 4) !== 'PNG') {
      fail(`image ${img.name}: not an embedded PNG`);
      continue;
    }
    texBytes += (glb.bin.readUInt32BE(o + 16) * glb.bin.readUInt32BE(o + 20) * 4 * 4) / 3;
  }
  for (const img of glb.json.images ?? [])
    if (img.uri) fail(`image ${img.name}: external file, must be embedded`);
  const texMb = texBytes / 2 ** 20;
  if (!(texMb <= lim.texture_mb))
    fail(`texture budget exceeded: ${texMb.toFixed(1)} MB > ${lim.texture_mb} MB`);
  if (Math.abs(texMb - f.budgets?.texture_mb) > 0.01)
    fail(
      `fsim.budgets.texture_mb: ${f.budgets?.texture_mb} but the file decodes to ${texMb.toFixed(3)}`,
    );
  const fileMb = glb.size / 2 ** 20;
  if (!(fileMb <= lim.file_mb))
    fail(`file size budget exceeded: ${fileMb.toFixed(1)} MB > ${lim.file_mb} MB`);
  if (Math.abs(fileMb - f.budgets?.file_mb) > 0.002)
    fail(`fsim.budgets.file_mb: ${f.budgets?.file_mb} but the file is ${fileMb.toFixed(3)} MB`);
  checkSurface(glb);
  if ((glb.json.extensionsRequired ?? []).length)
    fail(`visual file requires extensions ${glb.json.extensionsRequired} (plain .glb only)`);

  // symmetry of LOD0 left/right parts: mirror error <= 1 mm. The waist windows and their guns are
  // staggered, and the flight deck's switches and lamps stand
  // side by side; the star is on the upper side of the port wing and the lower side of the starboard
  const unsymmetrical = /^(Waist_|Gun_Waist_|Sw_|Lamp_|Wing_L_Markings$)/;
  for (const [name, m] of meshes) {
    if (!/_L(_|$)/.test(name) || /_LOD\d$/.test(name) || unsymmetrical.test(name)) continue;
    const other = meshes.get(name.replace(/_L(_|$)/, '_R$1'));
    if (!other) {
      fail(`${name}: no mirrored counterpart ${name.replace(/_L(_|$)/, '_R$1')}`);
      continue;
    }
    // both ways: neither side may have a point that the other lacks
    const worst = Math.max(mirrorError(m.pts, other.pts), mirrorError(other.pts, m.pts));
    if (worst > 0.001)
      fail(
        `${name}: mirror error ${worst === Infinity ? '> 2 mm' : `${(worst * 1000).toFixed(2)} mm`} against its counterpart`,
      );
  }
  return all;
}

function checkColliders(col, f, allVisual, colBytes) {
  const cidx = index(col);
  const names = cidx.nodes.map((n) => n.name);
  if (!names.length) fail('colliders file: no nodes');
  for (const n of names) if (!n.startsWith('COL_')) fail(`colliders file: unexpected node ${n}`);
  for (const n of ['COL_Hull', 'COL_Bounds_box', ...(f.colliders?.primitives ?? [])])
    if (!names.includes(n)) fail(`colliders file: ${n} missing`);
  if (!(f.colliders?.primitives?.length > 0)) fail('fsim.colliders.primitives: empty');
  const sha = createHash('sha256').update(colBytes).digest('hex');
  if (sha !== f.colliders_sha256)
    fail(`fsim.colliders_sha256: ${f.colliders_sha256} but the colliders file hashes to ${sha}`);
  if (f.colliders_file !== COLLIDERS) fail(`fsim.colliders_file: expected ${COLLIDERS}`);

  cidx.nodes.forEach((n, i) => {
    if (n.name === 'COL_Hull') return;
    const e = n.extras ?? {};
    if (!['box', 'sphere', 'capsule'].includes(e.shape))
      fail(`${n.name}: extras.shape ${JSON.stringify(e.shape)} is not a USF ColliderShape`);
    if (!n.name.endsWith(`_${e.shape}`)) fail(`${n.name}: name does not end with its shape`);
    for (const k of ['x', 'y', 'z']) {
      if (!(e.size?.[k] > 0)) fail(`${n.name}: extras.size.${k} must be positive`);
      if (typeof e.offset?.[k] !== 'number') fail(`${n.name}: extras.offset.${k} missing`);
      if (typeof e.orientation_deg?.[k] !== 'number')
        fail(`${n.name}: extras.orientation_deg.${k} missing`);
    }
    if (!e.parent) fail(`${n.name}: extras.parent missing`);
    // the primitive's mesh must agree with its extras (centre)
    const b = bbox(meshWorld(col, cidx, i).pts);
    const c = [0, 1, 2].map((k) => (b.lo[k] + b.hi[k]) / 2);
    if (e.offset && Math.hypot(c[0] - e.offset.x, c[1] - e.offset.y, c[2] - e.offset.z) > 0.01)
      fail(`${n.name}: extras.offset does not match its mesh`);
  });

  // hull: low-poly, closed, outward normals, encloses the visual mesh within the tolerance
  const hi = cidx.byName.get('COL_Hull');
  if (hi === undefined) return;
  const prim = col.json.meshes[cidx.nodes[hi].mesh].primitives[0];
  const pos = accessor(col, prim.attributes.POSITION);
  const ind = accessor(col, prim.indices);
  const uniq = new Map();
  const remap = [];
  for (let k = 0; k < pos.length; k += 3) {
    const key = `${pos[k].toFixed(5)},${pos[k + 1].toFixed(5)},${pos[k + 2].toFixed(5)}`;
    if (!uniq.has(key)) uniq.set(key, [pos[k], pos[k + 1], pos[k + 2]]);
    remap.push(key);
  }
  if (uniq.size > 200) fail(`COL_Hull: ${uniq.size} vertices > 200`);
  const centre = [0, 0, 0];
  for (const p of uniq.values()) for (let k = 0; k < 3; k++) centre[k] += p[k] / uniq.size;
  const edges = new Map();
  const planes = [];
  for (let k = 0; k < ind.length; k += 3) {
    const keys = [remap[ind[k]], remap[ind[k + 1]], remap[ind[k + 2]]];
    const [a, b, c] = keys.map((q) => uniq.get(q));
    const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    const v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
    const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
    const len = Math.hypot(...n);
    if (len < 1e-12) continue;
    for (let q = 0; q < 3; q++) n[q] /= len;
    const dist = n[0] * a[0] + n[1] * a[1] + n[2] * a[2];
    if (n[0] * centre[0] + n[1] * centre[1] + n[2] * centre[2] > dist)
      fail('COL_Hull: inverted face normal');
    planes.push([n[0], n[1], n[2], dist]);
    for (let q = 0; q < 3; q++) {
      const e = [keys[q], keys[(q + 1) % 3]].sort().join('|');
      edges.set(e, (edges.get(e) ?? 0) + 1);
    }
  }
  for (const [e, count] of edges) {
    if (count !== 2) {
      fail(`COL_Hull: not watertight (edge shared by ${count} faces: ${e})`);
      break;
    }
  }
  const tol = f.colliders?.hull_tolerance_m;
  if (!(tol > 0)) fail('fsim.colliders.hull_tolerance_m: missing');
  let worst = 0;
  for (const p of allVisual)
    for (const pl of planes)
      worst = Math.max(worst, pl[0] * p[0] + pl[1] * p[1] + pl[2] * p[2] - pl[3]);
  // and no larger than the visual mesh: the simulator rejects a hull that reaches outside its bounds
  for (let k = 0; k < 3; k++) {
    let [lo, hi, hullLo, hullHi] = [Infinity, -Infinity, Infinity, -Infinity];
    for (const p of allVisual) {
      lo = Math.min(lo, p[k]);
      hi = Math.max(hi, p[k]);
    }
    for (const p of uniq.values()) {
      hullLo = Math.min(hullLo, p[k]);
      hullHi = Math.max(hullHi, p[k]);
    }
    const over = Math.max(lo - hullLo, hullHi - hi);
    if (over > tol)
      fail(`COL_Hull: reaches ${over.toFixed(3)} m outside the visual mesh along ${'xyz'[k]}`);
  }
  if (worst > tol)
    fail(
      `COL_Hull: a visual vertex is ${(worst * 1000).toFixed(1)} mm outside (tolerance ${tol * 1000} mm)`,
    );
}

function checkCoverage(idx) {
  const readme = path.join(HERE, 'README.md');
  if (!fs.existsSync(readme)) {
    fail('README.md: missing');
    return;
  }
  const text = fs.readFileSync(readme, 'utf8');
  const start = text.indexOf('## Plan coverage');
  if (start < 0) {
    fail('README.md: section "## Plan coverage" missing');
    return;
  }
  const end = text.indexOf('\n## ', start + 5);
  const rows = text
    .slice(start, end < 0 ? undefined : end)
    .split('\n')
    .filter((l) => l.startsWith('|') && !/^\|\s*-/.test(l))
    .slice(1);
  if (rows.length < 10) fail('README.md plan coverage: table has too few rows');
  for (const row of rows) {
    const cells = row.split('|').map((c) => c.trim());
    const [item, , nodeCell, status] = cells.slice(1);
    if (!/^(modelled|texture-only|omitted\(.+\))/.test(status ?? ''))
      fail(`README.md plan coverage "${item}": status "${status}" invalid`);
    const names = [...(nodeCell ?? '').matchAll(/`([^`]+)`/g)].map((m) => m[1]);
    if (!names.length && !/^omitted/.test(status ?? ''))
      fail(`README.md plan coverage "${item}": no node named`);
    for (const n of names)
      if (!idx.byName.has(n)) fail(`README.md plan coverage "${item}": node ${n} does not exist`);
  }
}

function walk(dir, out = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) {
      if (!['out', 'reference', '__pycache__', 'node_modules'].includes(e.name)) walk(p, out);
    } else out.push(p);
  }
  return out;
}

function checkIsolation() {
  const root = path.join(REPO, 'tools', 'aircraft');
  const siblings = fs.readdirSync(root, { withFileTypes: true }).filter((e) => e.isDirectory());
  if (siblings.some((e) => e.name === 'common'))
    fail('tools/aircraft/common exists: no code is shared between aircraft');
  const others = siblings.map((e) => e.name).filter((n) => n !== ID);
  // vocabulary of the other (water-craft) pipeline, assembled from pieces so that this file does not contain the words
  // itself; "convex hull" / COL_Hull is this contract's collision term and is allowed
  const w = (...parts) => parts.join('');
  const banned = [
    [w('sa', 'il', 'bo', 'at-game'), new RegExp(w('sa', 'il', 'bo', 'at[-_ ]?game'), 'i')],
    [w('bo', 'at'), new RegExp(w('bo', 'at'), 'i')],
    [w('sa', 'il'), new RegExp(w('\\bsa', 'ils?\\b|sa', 'il_'), 'i')],
    [w('ri', 'g'), new RegExp(w('\\bri', 'g\\b|\\bri', 'gging\\b'), 'i')],
    [w('buoy', 'ancy'), new RegExp(w('buoy', 'an'), 'i')],
    [w('wind', 'age'), new RegExp(w('wind', 'age'), 'i')],
    [w('water', 'line'), new RegExp(w('water', 'line'), 'i')],
    [
      w('PIV', 'OTS/RO', 'PES/REEF', '_MORPHS'),
      new RegExp(w('\\bRO', 'PES\\b|REEF_', 'MORPHS|\\bPIV', 'OTS\\s*=')),
    ],
    ['section()', new RegExp(w('\\bdef sec', 'tion\\('))],
  ];
  // this aircraft's own pipeline only: the other aircraft directories are checked by their own tools
  for (const file of walk(HERE)) {
    if (!/\.(py|mjs|js|ts|json|sh|md)$/.test(file)) continue;
    const text = fs.readFileSync(file, 'utf8');
    const rel = path.relative(REPO, file);
    for (const [label, re] of banned)
      if (re.test(text)) fail(`${rel}: contains the banned term "${label}"`);
    for (const o of others)
      if (text.includes(o)) fail(`${rel}: refers to another aircraft's directory (${o})`);
    if (/sys\.path\.(insert|append)\([^)]*\.\./.test(text))
      fail(`${rel}: extends the import path outside its own directory`);
  }
}

function checkBoundary() {
  const textLike = /\.(ts|tsx|js|mjs|json|html|css|md)$/;
  for (const top of ['src', 'public']) {
    const dir = path.join(REPO, top);
    if (!fs.existsSync(dir)) continue;
    for (const file of walk(dir)) {
      if (textLike.test(file) && /tools\//.test(fs.readFileSync(file, 'utf8')))
        fail(
          `${path.relative(REPO, file)}: refers to a tools/ path (the pipeline is not part of the product)`,
        );
      if (/\.(blend|blend1|py)$/.test(file))
        fail(`${path.relative(REPO, file)}: tooling file in a shipped directory`);
    }
  }
  const ts = JSON.parse(fs.readFileSync(path.join(REPO, 'tsconfig.json'), 'utf8'));
  if ((ts.include ?? []).some((i) => i.startsWith('tools')))
    fail('tsconfig.json: include lists tools/');
  const pkg = JSON.parse(fs.readFileSync(path.join(REPO, 'package.json'), 'utf8'));
  for (const d of Object.keys(pkg.dependencies ?? {}))
    if (/blender|gltf-transform|draco|meshopt/i.test(d))
      fail(`package.json: runtime dependency ${d}`);
  const dist = path.join(REPO, 'dist');
  if (fs.existsSync(dist)) {
    const files = walk(dist).map((p) => path.relative(dist, p));
    for (const f of [VISUAL, COLLIDERS])
      if (!files.includes(path.join('models', ID, f))) fail(`dist: models/${ID}/${f} missing`);
    for (const f of files) {
      if (/\.(blend|blend1|py)$/.test(f) || /(^|\/)(reference|tools)\//.test(f))
        fail(`dist/${f}: tooling content in the build`);
      // other applications' models may ship too; a .glb outside models/<name>/ may not
      if (f.endsWith('.glb') && !/^models[\\/][^\\/]+[\\/][^\\/]+\.glb$/.test(f))
        fail(`dist/${f}: unexpected model file`);
    }
  }
}

// ---------------------------------------------------------------------------------------------
function main() {
  checkIsolation();
  checkBoundary();
  if (checkFiles()) {
    const vis = readGlb(path.join(SHIPPED, VISUAL));
    const col = readGlb(path.join(SHIPPED, COLLIDERS));
    const idx = index(vis);
    const f = checkFsimHeader(idx.nodes[idx.byName.get('Aircraft')]);
    checkNodes(vis, idx);
    checkCoverage(idx);
    if (f) {
      const meshes = new Map();
      idx.nodes.forEach((n, i) => {
        if (n.mesh !== undefined) meshes.set(n.name, meshWorld(vis, idx, i));
      });
      checkCockpitExtras(idx, f);
      checkBlocks(vis, idx, f, meshes);
      checkMass(f);
      const all = checkGeometry(vis, idx, f, meshes);
      checkColliders(col, f, all, col.bytes);
    }
  }
  if (failures.length) {
    console.error(`model:check ${ID}: ${failures.length} failure(s)`);
    for (const m of failures) console.error(`  - ${m}`);
    process.exit(1);
  }
  console.log(`model:check ${ID}: OK`);
}

main();
