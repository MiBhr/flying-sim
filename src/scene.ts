// The scene: the aircraft. The ground, the map and the trees are not entities: the terrain layer and
// the tree layer draw them, and the flight model asks the terrain (src/terrain.ts). An aircraft with
// flight data is a dynamic body moved by the flight model (src/flight); one without is a kinematic
// body at the start point, so its model can still be viewed. World changes from the UI go through
// `loop.schedule` (USF A-5).

import type { Vec3 } from '@usf/core';
import { Forces, RigidBody } from '@usf/physics';
import { Renderable } from '@usf/render';
import { type Entity, LocalTransform, type World } from '@usf/world';
import type { Airframe } from './flight/airframe.js';
import { applyStart, type StartSpec } from './flight/system.js';

/** m/s², passed to the physics system. */
export const GRAVITY: Vec3 = { x: 0, y: -9.81, z: 0 };

/** Where an aircraft without flight data is shown, and the free camera's reference: 1000 m up. */
export const CRAFT_START: Vec3 = { x: 0, y: 1000, z: 0 };

export interface Scene {
  readonly craft: Entity;
}

export interface FlyingCraft {
  readonly airframe: Airframe;
  readonly start: StartSpec;
}

/** Creates the scene; called once before the loop starts (outside a step). */
export function createScene(world: World, flying?: FlyingCraft): Scene {
  const craft = world.createEntity();
  world.add(craft, LocalTransform, { position: CRAFT_START });
  world.add(craft, Renderable, { kind: 'craft' });
  if (flying === undefined) {
    world.add(craft, RigidBody, { type: 'kinematic' });
    return { craft };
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
  return { craft };
}
