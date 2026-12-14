// Debris bodies (damage model spec §6): broken-off parts fall, tumble and come to rest.

import { QUAT_IDENTITY, type Vec3 } from '@usf/core';
import { createBasicIntegrator, createPhysicsSystem, RigidBody } from '@usf/physics';
import { createWorld, LocalTransform } from '@usf/world';
import { describe, expect, it } from 'vitest';
import { loadAirframe } from '../airframes.test-helpers.js';
import { parsePhysicsFsim } from '../fsim.js';
import { meshPositions, readGlb } from '../glb.js';
import { flatGround } from '../ground.js';
import { type ObstacleField, obstacleField } from '../obstacles/field.js';
import { AircraftState } from '../state.js';
import type { BreakEvent } from '../system.js';
import { modelPath, readPublicFile } from '../test-files.test-helpers.js';
import { createDebrisSystem, Debris, debrisSpec, projectedArea } from './debris.js';
import { nodesByPart, PART_NODE_GROUPS } from './part-meshes.js';

const GRAVITY: Vec3 = { x: 0, y: -9.80665, z: 0 };
const DT = 1 / 60;

function breakAt(id: string, position: Vec3): BreakEvent {
  return {
    id,
    poseWorld: { position, rotation: QUAT_IDENTITY },
    velocity: { x: 0, y: 0, z: 0 },
    angularVelocity: { x: 0, y: 0, z: 0 },
  };
}

async function debrisWorld(obstacles?: ObstacleField) {
  const airframe = await loadAirframe('fokker_d7');
  const world = createWorld();
  const craft = world.createEntity();
  world.add(craft, AircraftState);
  let pending: BreakEvent[] = [];
  const systems = [
    createDebrisSystem({
      entity: craft,
      airframe: () => airframe,
      flight: { lastBreaks: () => pending },
      ground: flatGround(0),
      gravity: GRAVITY,
      ...(obstacles === undefined ? {} : { obstacles }),
    }),
    createPhysicsSystem(createBasicIntegrator(), { gravity: GRAVITY }),
  ];
  for (const s of systems) {
    s.init?.(world);
  }
  let tick = 0;
  const step = (seconds: number, breaks: BreakEvent[] = []) => {
    for (let i = 0; i < Math.round(seconds / DT); i++) {
      pending = i === 0 ? breaks : [];
      world.beginStep();
      for (const s of systems) {
        s.fixedUpdate?.({ dt: DT, tick, world, input: undefined as never });
      }
      world.endStep();
      tick++;
    }
  };
  return { airframe, world, craft, step };
}

/**
 * What the debris renderer draws of each part of `id`, model frame: the vertices of the part's
 * nodes that are shown (first level of detail, not hidden, not the spinning propeller disc).
 */
async function drawnVertices(id: 'fokker_d7' | 'pzl_los'): Promise<Map<string, Vec3[]>> {
  const glb = readGlb(await readPublicFile(modelPath(id)));
  const nodes = glb.json.nodes;
  const discs = new Set(
    parsePhysicsFsim(nodes.find((n) => n.extras?.fsim !== undefined)?.extras).engines.flatMap(
      (e) => (e.disc === undefined ? [] : [e.disc]),
    ),
  );
  const shown = (i: number) => {
    const n = nodes[i];
    const lod = n?.extras?.lod;
    return (
      !(typeof lod === 'number' && lod !== 0) &&
      n?.extras?.hidden !== true &&
      !discs.has(n?.name ?? '')
    );
  };
  const centres: { name: string; centre: Vec3 }[] = [];
  const drawn = new Map<string, Vec3[]>();
  for (const group of PART_NODE_GROUPS) {
    for (const top of nodes.find((n) => n.name === group)?.children ?? []) {
      const all: Vec3[] = [];
      const visible: Vec3[] = [];
      const stack: [number, boolean][] = [[top, shown(top)]];
      while (stack.length > 0) {
        const [i, vis] = stack.pop() as [number, boolean];
        const n = nodes[i];
        if (n?.mesh !== undefined && n.name !== undefined) {
          const ps = meshPositions(glb, n.name);
          all.push(...ps);
          if (vis) {
            visible.push(...ps);
          }
        }
        for (const c of n?.children ?? []) {
          stack.push([c, vis && shown(c)]);
        }
      }
      const name = nodes[top]?.name;
      if (all.length === 0 || name === undefined) {
        continue;
      }
      const mid = (k: 'x' | 'y' | 'z') =>
        (Math.min(...all.map((p) => p[k])) + Math.max(...all.map((p) => p[k]))) / 2;
      centres.push({ name, centre: { x: mid('x'), y: mid('y'), z: mid('z') } });
      drawn.set(name, visible);
    }
  }
  const airframe = await loadAirframe(id);
  const out = new Map<string, Vec3[]>();
  for (const [part, names] of nodesByPart(centres, airframe.parts?.parts ?? [])) {
    out.set(
      part,
      names.flatMap((n) => drawn.get(n) ?? []),
    );
  }
  return out;
}

/** `n` unit vectors spread evenly over the sphere. */
function directions(n: number): Vec3[] {
  return Array.from({ length: n }, (_, i) => {
    const y = 1 - (2 * (i + 0.5)) / n;
    const r = Math.sqrt(1 - y * y);
    const a = i * Math.PI * (3 - Math.sqrt(5));
    return { x: r * Math.cos(a), y, z: r * Math.sin(a) };
  });
}

describe('debris contact points', () => {
  for (const id of ['fokker_d7', 'pzl_los'] as const) {
    it(`${id}: every piece touches the ground with what is drawn of it, not inside it`, async () => {
      const airframe = await loadAirframe(id);
      const dirs = directions(400);
      const sinks: string[] = [];
      for (const [partId, vertices] of await drawnVertices(id)) {
        const part = airframe.parts?.parts.find((p) => p.id === partId);
        if (part === undefined || vertices.length === 0) {
          continue;
        }
        const points = debrisSpec(airframe, partId).points;
        // how far the drawing reaches past the contact points, in the worst direction
        let worst = 0;
        for (const d of dirs) {
          const reach = (ps: readonly Vec3[], c: Vec3) =>
            Math.max(...ps.map((p) => (p.x - c.x) * d.x + (p.y - c.y) * d.y + (p.z - c.z) * d.z));
          worst = Math.max(worst, reach(vertices, part.cg) - reach(points, { x: 0, y: 0, z: 0 }));
        }
        if (worst > 0.02) {
          sinks.push(`${partId} ${worst.toFixed(2)} m`);
        }
      }
      expect(sinks).toEqual([]);
    }, 60000);
  }
});

describe('debris', () => {
  it('a part keeps its mass and a few points to touch the ground with', async () => {
    const airframe = await loadAirframe('fokker_d7');
    const spec = debrisSpec(airframe, 'Wing_Upper_L');
    const part = airframe.parts?.parts.find((p) => p.id === 'Wing_Upper_L');
    expect(spec.massKg).toBe(part?.massKg);
    expect(spec.points.length).toBeGreaterThanOrEqual(4);
    // both ends of the panel can touch the ground, not just the tip the airframe's hull reaches
    const xs = spec.points.map((p) => p.x);
    expect(Math.max(...xs) - Math.min(...xs)).toBeGreaterThan(0.9 * spec.primitive.size.x);
  });

  it('a box shows its face to the flow it faces', () => {
    const box = {
      name: 'b',
      shape: 'box' as const,
      center: { x: 0, y: 0, z: 0 },
      rotation: QUAT_IDENTITY,
      size: { x: 4, y: 0.2, z: 1 },
    };
    expect(projectedArea(box, { x: 0, y: 1, z: 0 })).toBeCloseTo(4, 6);
    expect(projectedArea(box, { x: 0, y: 0, z: 1 })).toBeCloseTo(0.8, 6);
  });

  it('a wing panel dropped from 5 m comes to rest within 10 s and never climbs', async () => {
    const d = await debrisWorld();
    d.step(DT, [breakAt('Wing_Upper_L', { x: 0, y: 5, z: 0 })]);
    const rows = d.world.query(Debris, LocalTransform, RigidBody);
    expect(rows).toHaveLength(1);
    const e = rows[0]?.[0];
    let top = -Infinity;
    for (let i = 0; i < 600; i++) {
      d.step(DT);
      const t = d.world.get(e as never, LocalTransform);
      top = Math.max(top, t?.position.y ?? 0);
    }
    expect(top).toBeLessThanOrEqual(5);
    const body = d.world.get(e as never, RigidBody);
    expect(body?.type).toBe('kinematic');
    // it lies flat: its centre of mass rests within its thickness of the ground
    const y = d.world.get(e as never, LocalTransform)?.position.y ?? 0;
    expect(y).toBeGreaterThan(0);
    expect(y).toBeLessThan(0.5);
  });

  it('a wing panel tumbling at 17 rad/s keeps its spin bounded (no runaway)', async () => {
    // seen in a 250 km/h dive: the upper left panel broke off tumbling at about 17 rad/s and,
    // integrated explicitly, its spin grew to 10^37 rad/s within 1.5 s
    const { world, step } = await debrisWorld();
    step(DT, [
      {
        ...breakAt('Wing_Upper_L', { x: 0, y: 900, z: 0 }),
        angularVelocity: { x: -7.6, y: 12.6, z: -9.1 },
      },
    ]);
    const spin = () => {
      const [, body] = world.query(RigidBody)[0] ?? [];
      const w = body?.angularVelocity ?? { x: Number.NaN, y: 0, z: 0 };
      return Math.hypot(w.x, w.y, w.z);
    };
    const start = spin();
    let most = start;
    for (let i = 0; i < 60 * 8; i++) {
      step(DT);
      most = Math.max(most, spin());
    }
    expect(Number.isFinite(most)).toBe(true);
    // free of torque (drag acts at the centre of mass) the spin can move between axes, but its
    // energy, and so its rate, cannot grow far
    expect(most).toBeLessThan(2 * start);
  });

  it('a piece dropped on a building comes to rest on its roof', async () => {
    const hut = obstacleField([
      {
        kind: 'box',
        center: { x: 0, y: 2, z: 0 },
        rotation: QUAT_IDENTITY,
        size: { x: 10, y: 4, z: 10 },
      },
    ]);
    const d = await debrisWorld(hut);
    d.step(DT, [breakAt('StabH', { x: 0, y: 7, z: 0 })]);
    d.step(5);
    const [row] = d.world.query(Debris, LocalTransform);
    expect(row?.[2].position.y).toBeGreaterThan(4);
    expect(row?.[2].position.y).toBeLessThan(4.6);
  });

  it('at most 12 pieces: 15 breaks leave 12', async () => {
    const d = await debrisWorld();
    for (let i = 0; i < 15; i++) {
      d.step(DT, [breakAt('StabH', { x: i * 3, y: 2, z: 0 })]);
    }
    expect(d.world.query(Debris)).toHaveLength(12);
  });

  it('at most 12 pieces when several parts break in one step', async () => {
    const d = await debrisWorld();
    for (let i = 0; i < 12; i++) {
      d.step(DT, [breakAt('StabH', { x: i * 3, y: 2, z: 0 })]);
    }
    d.step(DT, [
      breakAt('Nose', { x: 0, y: 2, z: 10 }),
      breakAt('Prop_1', { x: 3, y: 2, z: 10 }),
      breakAt('StabV', { x: 6, y: 2, z: 10 }),
    ]);
    expect(d.world.query(Debris)).toHaveLength(12);
    d.step(DT, [breakAt('StabH', { x: 9, y: 2, z: 10 })]);
    expect(d.world.query(Debris)).toHaveLength(12);
  });

  it('a reset (the aircraft whole again) clears every piece', async () => {
    const d = await debrisWorld();
    const state = d.world.get(d.craft, AircraftState);
    if (state === undefined) {
      throw new Error('no state');
    }
    Object.assign(state, { damage: { ...state.damage, broken: ['StabH'] } });
    d.step(DT, [breakAt('StabH', { x: 0, y: 2, z: 0 })]);
    expect(d.world.query(Debris)).toHaveLength(1);
    Object.assign(state, { damage: { ...state.damage, broken: [] } });
    d.step(DT);
    expect(d.world.query(Debris)).toHaveLength(0);
  });
});
