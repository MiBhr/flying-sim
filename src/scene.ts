// The scene: a static ground (a collider only – the terrain layer draws the ground, src/terrain.ts),
// the airfields' grass strips (src/airfields.ts), the scenery round them (src/scenery.ts) and the
// aircraft. An aircraft with flight data is a dynamic body
// moved by the flight model (src/flight); one without is a kinematic body at the start point, so
// its model can still be viewed. World changes from the UI go through `loop.schedule` (USF A-5).

import { quatFromAxisAngle, type Vec3 } from '@usf/core';
import { Collider, Forces, RigidBody } from '@usf/physics';
import { Renderable } from '@usf/render';
import { type Entity, LocalTransform, type World } from '@usf/world';
import { AIRFIELDS, airfieldYawRad } from './airfields.js';
import type { Airframe } from './flight/airframe.js';
import { applyStart, type StartSpec } from './flight/system.js';

/** m/s², passed to the physics system. */
export const GRAVITY: Vec3 = { x: 0, y: -9.81, z: 0 };

/** Height of every airfield's ground (src/terrain.ts flattens them into it), m. */
export const GROUND_LEVEL = 0;
const GROUND_THICKNESS = 0.2; // m
/** Side of the square ground, m: its edge lies past the default 50 km visibility, in the fog. */
const GROUND_SIZE = 100_000;
/** Where an aircraft without flight data is shown, and the free camera's reference: 1000 m up. */
export const CRAFT_START: Vec3 = { x: 0, y: GROUND_LEVEL + 1000, z: 0 };

export interface Scene {
  readonly ground: Entity;
  /**
   * One per airfield (AIRFIELDS, same order), at its origin turned to its heading; drawn only (no
   * collider): the ground under it carries the aircraft.
   */
  readonly runways: readonly Entity[];
  /** Buildings and trees (src/scenery.ts): drawn only, no collider. */
  readonly scenery: Entity;
  readonly craft: Entity;
}

export interface FlyingCraft {
  readonly airframe: Airframe;
  readonly start: StartSpec;
}

/** `Renderable.kind` of an airfield's strip. */
export function runwayKind(airfieldId: string): string {
  return `runway_${airfieldId}`;
}

/** Creates the scene; called once before the loop starts (outside a step). */
export function createScene(world: World, flying?: FlyingCraft): Scene {
  const ground = world.createEntity();
  world.add(ground, LocalTransform, {
    position: { x: 0, y: GROUND_LEVEL - GROUND_THICKNESS / 2, z: 0 },
  });
  world.add(ground, Collider, {
    shape: 'box',
    size: { x: GROUND_SIZE, y: GROUND_THICKNESS, z: GROUND_SIZE },
  });
  world.add(ground, RigidBody, { type: 'static' });

  const runways = AIRFIELDS.map((a) => {
    const runway = world.createEntity();
    world.add(runway, LocalTransform, {
      position: { x: a.originX, y: GROUND_LEVEL, z: a.originZ },
      rotation: quatFromAxisAngle({ x: 0, y: 1, z: 0 }, airfieldYawRad(a)),
    });
    world.add(runway, Renderable, { kind: runwayKind(a.id) });
    return runway;
  });

  const scenery = world.createEntity();
  world.add(scenery, LocalTransform, { position: { x: 0, y: GROUND_LEVEL, z: 0 } });
  world.add(scenery, Renderable, { kind: 'scenery' });

  const craft = world.createEntity();
  world.add(craft, LocalTransform, { position: CRAFT_START });
  world.add(craft, Renderable, { kind: 'craft' });
  if (flying === undefined) {
    world.add(craft, RigidBody, { type: 'kinematic' });
    return { ground, runways, scenery, craft };
  }
  // spec §5.4: inertia 1, so the flight system hands USF the angular acceleration as the torque
  world.add(craft, RigidBody, {
    type: 'dynamic',
    mass: flying.airframe.fsim.mass.referenceKg,
    inertia: 1,
    linearDamping: 0,
    angularDamping: 0,
  });
  world.add(craft, Forces);
  applyStart(world, craft, flying.start);
  return { ground, runways, scenery, craft };
}
