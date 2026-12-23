// flying-sim starter: USF world, loop, physics, input, environment and sky together.

import { BRIGHT_STARS } from '@usf/astronomy/data/bright-stars';
import type { InputReader, Vec3 } from '@usf/core';
import { createEnvironmentSystem, getEnvironment } from '@usf/environment';
import { createInput } from '@usf/input';
import { createBasicIntegrator, createPhysicsSystem } from '@usf/physics';
import {
  type CameraManager,
  createCameraManager,
  createFollowCamera,
  createFreeCamera,
  preloadAssets,
  SimulationView,
} from '@usf/render';
// Experimental in USF 0.6.0: outside the render contracts, may change in any release.
import { VolumetricCloudsProto } from '@usf/render/experimental';
import { Fog, Moon, SkyDome, StarField, SunLight } from '@usf/render/sky';
import { TerrainLayer, VegetationLayer } from '@usf/render/terrain';
import type { System } from '@usf/runtime';
import { createAnimationFrameDriver, createSimulationLoop } from '@usf/runtime';
import { createTerrainStepGate, createVegetation, type TerrainAnchor } from '@usf/terrain';
import { UsfProvider, useFrameCallback, useWorld } from '@usf/ui';
import { createWorld, type Entity, LocalTransform } from '@usf/world';
import { type ReactNode, StrictMode, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { AdaptiveResolution } from './adaptive-resolution.js';
import { FLIGHT_DATA } from './aircraft/flight-data.js';
import {
  AIRCRAFT,
  type AircraftId,
  aircraftFromSearch,
  searchWithAircraft,
  startFromSearch,
} from './aircraft-select.js';
import { cameraFloor, keepAboveGround } from './camera-floor.js';
import { CAMERA_FAR, CAMERA_FOV, CameraLens } from './camera-lens.js';
import { type CockpitCamera, createCockpitCamera } from './cockpit-camera.js';
import { FineGroundPicker, switchedOff } from './fine-ground.js';
import { buildAirframe } from './flight/build.js';
import { createDebrisSystem } from './flight/damage/debris.js';
import { fetchAircraftFiles } from './flight/load.js';
import { mapObstacles } from './flight/obstacles/from-map.js';
import { AircraftState, type AircraftStateData, type FlightStatus } from './flight/state.js';
import {
  airStart,
  createFlightSystem,
  createStatusSystem,
  groundStart,
  onSlope,
  turnedStart,
} from './flight/system.js';
import { GroundPicker, PHOTOGRAPH_COLOUR, useGroundView } from './ground-view.js';
import { FIELD, FIELD_LOCATION, HOME_HEADING_DEG, usualStart } from './home.js';
import { ControlsPanel } from './hud/controls-panel.js';
import { damageView } from './hud/damage-view.js';
import { EnginePanel } from './hud/engine-panel.js';
import { LoadVectors } from './hud/load-vectors-renderer.js';
import { MinimapPanel } from './hud/minimap-panel.js';
import { TelemetryPanel } from './hud/telemetry-panel.js';
import { INPUT_MAP } from './input-map.js';
import { createCraftOrbitCamera } from './orbit-camera.js';
import { createPointFollowCamera, type PointFollowCamera } from './point-follow-camera.js';
import { assetsFor, createRenderers } from './renderers.js';
import { RunwaySurface } from './runway-surface.js';
import { CRAFT_START, createScene, GRAVITY, type Scene } from './scene.js';
import { SkyEnvironment } from './sky-environment.js';
import { SurfaceFiltering } from './surface-filtering.js';
import { featureColors, SURFACE_MATERIALS } from './surface-materials.js';
import { createSurfaceAssets } from './surface-textures.js';
import {
  createWorldTerrain,
  DATUM_ALTITUDE_M,
  terrainGround,
  WORLD_FRAME,
  waitForGuard,
} from './terrain.js';
import { TerrainCover, uncover } from './terrain-loading.js';
import { chooseTerrainSource } from './terrain-source.js';

// One aircraft per page load, chosen with ?aircraft=<id> (the picker below reloads the page).
const aircraft = aircraftFromSearch(window.location.search);
// Profiling switches (?off=clouds,shadows,terrain,trees,fine,minimap,
// surfaces,reflections,adaptive): leave a part of the scene out to see what it costs.
const OFF = switchedOff(window.location.search);
// The aircraft's model and the close-up textures of the ground.
const ASSETS = { ...assetsFor(aircraft), ...(await createSurfaceAssets()) };
/** The Sun's shadow map: a box round the aircraft (USF ADR 0017), 4 cm a texel. */
const SHADOW_BOX = { extentM: 40, rangeM: 1000 };

const TEXTURED_GROUND = {
  materials: SURFACE_MATERIALS,
  features: { colors: featureColors(FIELD.surface.kind) },
};
const PLAIN_GROUND = { features: {} };

/** Look of the volumetric clouds; the other settings keep USF's defaults. */
const CLOUD_SETTINGS = {
  exposureEv: 0.4,
  density: 0.053,
  ambientBottom: 0.2,
  farSoftness: 0.85,
};

// The world round the aircraft's field (src/home.ts, src/terrain.ts): the ground, the map's roads, water
// and buildings, and its trees. Round the aircraft all of it is loaded before a step uses it (the
// step gate below).
const terrainSource = await chooseTerrainSource(document.baseURI);
const terrain = createWorldTerrain(terrainSource, !OFF.has('fine'));
const guardAt = (position: Vec3): TerrainAnchor => ({
  position,
  guardRadiusM: 2000,
  featureRadiusM: 1000,
});
terrain.setGuard([guardAt({ x: 0, y: 0, z: 0 })]);
await waitForGuard(terrain);
const ground = terrainGround(terrain);
const groundHeight = (x: number, z: number): number => ground(x, z).heightM;
const vegetation = createVegetation(terrain);
// the buildings and trees the aircraft and its debris can hit (damage model §9)
const obstacles = mapObstacles(terrain, vegetation);

// The flight model: aircraft with flight data fly, from the runway of their field (src/home.ts) on their wheels,
// or with ?start=air from 1000 m above it on the same heading; the others are shown at the start
// point so their model can still be viewed.
const flightData = FLIGHT_DATA[aircraft];
const airframe =
  flightData === undefined
    ? undefined
    : buildAirframe(await fetchAircraftFiles(aircraft), flightData);
// a field without a runway (Bogatynia) is only for starting in the air
const usual = usualStart(aircraft);
const startKind =
  FIELD.airOnly === undefined ? startFromSearch(window.location.search, usual.kind) : 'air';
const yawRad = (-HOME_HEADING_DEG * Math.PI) / 180;
const start =
  airframe === undefined
    ? undefined
    : startKind === 'ground'
      ? onSlope(turnedStart(groundStart(airframe, ground), yawRad), ground)
      : turnedStart(
          airStart(
            airframe,
            ground,
            DATUM_ALTITUDE_M,
            FIELD.airOnly?.heightAboveGroundM ?? usual.heightAboveGroundM,
          ),
          yawRad,
        );
const world = createWorld();
const scene = createScene(
  world,
  airframe === undefined || start === undefined ? undefined : { airframe, start },
);
const input = createInput({ map: INPUT_MAP });

function flightSystems(): System[] {
  if (airframe === undefined || start === undefined) {
    return [];
  }
  const flight = createFlightSystem({
    entity: scene.craft,
    airframe,
    ground,
    start,
    gravity: GRAVITY,
    obstacles,
    datumAltitudeM: DATUM_ALTITUDE_M,
  });
  const base = airframe;
  return [
    flight,
    // broken-off parts (damage model §6): after the flight system's breaks, before the physics
    createDebrisSystem({
      entity: scene.craft,
      airframe: () => base,
      flight,
      ground,
      gravity: GRAVITY,
      obstacles,
    }),
    createPhysicsSystem(createBasicIntegrator(), { gravity: GRAVITY }),
    createStatusSystem({ entity: scene.craft, airframe, flight }),
  ];
}
const loop = createSimulationLoop({
  world,
  input,
  dt: 1 / 60,
  // The environment comes first among the simulation systems (USF ADR 0010 §6.3).
  systems: [
    createEnvironmentSystem({
      startTime: '2026-06-21T10:00:00Z',
      location: FIELD_LOCATION,
      timeScale: 60,
      timeZone: 'UTC',
      atmosphere: { turbidity: 1 },
      cloudLayers: [
        {
          id: 'low',
          form: 'cumuliform',
          // Base and thickness of USF's "fair" sky preset (fair-weather cumulus).
          coverage: 0.5,
          baseAltitudeM: 1500,
          thicknessM: 1500,
          wind: { x: 8, y: 0, z: -3 },
        },
      ],
    }),
    ...flightSystems(),
  ],
  driver: createAnimationFrameDriver(),
});

// The terrain guard follows the aircraft; a step waits until the ground under it is resident
// (USF ADR 0018 §5.5, §6).
loop.addStepGate(
  createTerrainStepGate(terrain, () => {
    const p = world.get(scene.craft, LocalTransform)?.position;
    return p === undefined ? [] : [guardAt(p)];
  }),
);

/** Camera input is the frame channel, never `consumeStep` (USF ADR 0007 §3.4). */
const frameInput = (): InputReader => input.frameReader();

function createCameras(
  target: Scene,
  follow: PointFollowCamera,
  cockpit: CockpitCamera,
): CameraManager {
  return createCameraManager({
    input: frameInput,
    next: 'cameraNext',
    initial: 'follow',
    cameras: [
      // A few metres behind and above the tail (whole aircraft in view), turning with it.
      { id: 'follow', camera: follow },
      // The pilot's eye, turning with the aircraft; look around with J L I K or a drag.
      { id: 'cockpit', camera: cockpit },
      {
        id: 'chase',
        camera: createFollowCamera({
          target: target.craft,
          offset: { x: 0, y: 3, z: 10 },
          inheritRotation: false,
        }),
      },
      {
        id: 'orbit',
        camera: createCraftOrbitCamera(target.craft, frameInput, (x, z) =>
          cameraFloor(groundHeight(x, z)),
        ),
      },
      {
        id: 'free',
        camera: createFreeCamera({
          // behind and a little above the craft's start
          position: { x: CRAFT_START.x, y: CRAFT_START.y + 2, z: CRAFT_START.z + 20 },
          pitch: -0.1,
          input: frameInput,
          controls: {
            yaw: [
              { action: 'lookX', mode: 'rate', scale: -1.5 },
              { action: 'dragX', mode: 'delta', scale: -0.005, hold: 'dragHold' },
            ],
            pitch: [
              { action: 'lookY', mode: 'rate', scale: 1.5 },
              { action: 'dragY', mode: 'delta', scale: -0.005, hold: 'dragHold' },
            ],
          },
        }),
      },
    ],
  });
}

// Offset from the model's `Pt_Cam_Chase`, set by the craft renderer once the model is loaded;
// until then a world-axis chase view.
const followCamera = createPointFollowCamera(
  scene.craft,
  createFollowCamera({
    target: scene.craft,
    offset: { x: 0, y: 3, z: 10 },
    inheritRotation: false,
  }),
);
// Points from the model's `Pt_Eye` / `Pt_Head_Pivot`, set by the craft renderer once the model
// is loaded; until then the same world-axis chase view.
const cockpitCamera = createCockpitCamera(
  scene.craft,
  frameInput,
  createFollowCamera({
    target: scene.craft,
    offset: { x: 0, y: 3, z: 10 },
    inheritRotation: false,
  }),
);
// No camera ever goes below the terrain.
const cameras = keepAboveGround(createCameras(scene, followCamera, cockpitCamera), groundHeight);
// Force and moment vectors on the aircraft (key V), sized by its wing span.
const spanM =
  airframe === undefined
    ? 0
    : 2 *
      Math.max(...airframe.strips.filter((s) => s.kind === 'wing').map((s) => Math.abs(s.point.x)));
// each engine's thrust arrow at its propeller hub (on the same line of action)
const propellerHubs = Object.fromEntries(
  (airframe?.engines ?? []).map((e) => [`engine_${e.index + 1}`, e.thrustPoint]),
);
const renderers = createRenderers(
  aircraft,
  {
    onFollowCameraPoint: (offset) => followCamera.setOffset(offset),
    onCockpitPoints: (points) => cockpitCamera.setPoints(points),
    parts: airframe?.parts?.parts,
  },
  airframe === undefined
    ? undefined
    : ({ entity }) => (
        <LoadVectors
          entity={entity}
          spanM={spanM}
          anchors={propellerHubs}
          gravity={GRAVITY}
          input={frameInput}
        />
      ),
);
preloadAssets(ASSETS, Object.keys(ASSETS));

/** The ground, with photographs or textures as chosen in the `GroundPicker`. */
function Ground(): ReactNode {
  const view = useGroundView();
  return (
    <TerrainLayer
      terrain={terrain}
      photographs={view !== 'textures'}
      photographDetail={view === 'detailed'}
      photographColour={PHOTOGRAPH_COLOUR}
      {...(OFF.has('surfaces') ? PLAIN_GROUND : TEXTURED_GROUND)}
      onReady={uncover}
    />
  );
}

/** Aircraft picker: choosing another aircraft reloads the page with it in the address. */
function AircraftPicker({ current }: { readonly current: AircraftId }): ReactNode {
  return (
    <label className="picker">
      Aircraft{' '}
      <select
        value={current}
        onChange={(e) => {
          window.location.search = searchWithAircraft(
            window.location.search,
            e.target.value as AircraftId,
          );
        }}
      >
        {AIRCRAFT.map((a) => (
          <option key={a.id} value={a.id}>
            {a.label}
          </option>
        ))}
      </select>
    </label>
  );
}

function statusText(state: AircraftStateData | undefined): string {
  const status: FlightStatus | undefined = state?.status;
  if (status === undefined) {
    return `no flight data for ${aircraft} yet`;
  }
  // damage model §8: what broke off, in the order it broke
  const lost =
    state === undefined || airframe?.parts === undefined
      ? ''
      : damageView(state.damage, airframe.parts.parts).lost;
  const losses = lost === '' ? '' : ` · lost: ${lost}`;
  switch (status.mode) {
    case 'on_ground':
      return `on ground${losses}`;
    case 'flying':
      return `flying${losses}`;
    case 'crashed':
      return `CRASHED — ${(status.reason ?? 'unknown').replaceAll('_', ' ')}${losses} (R to reset)`;
  }
}

/** One line: on ground / flying / crashed (with the reason) and the parts lost, updated when it changes. */
function StatusLine({ craft }: { readonly craft: Entity }): ReactNode {
  const world = useWorld();
  const [text, setText] = useState(() => statusText(world.get(craft, AircraftState)));
  useFrameCallback(() => {
    const next = statusText(world.get(craft, AircraftState));
    if (next !== text) {
      setText(next);
    }
  });
  return <p className="flight-status">{text}</p>;
}

/** The Sun's shadow box follows the aircraft (USF ADR 0017). */
const SUN_SHADOW = OFF.has('shadows') ? false : { focus: scene.craft, ...SHADOW_BOX };
const sunDirection = () => getEnvironment(world)?.sky.sun.directionWorld;

const container = document.getElementById('root');
if (container === null) {
  throw new Error('flying-sim: #root element missing');
}
createRoot(container).render(
  <StrictMode>
    <UsfProvider loop={loop} world={world}>
      {/* logarithmic depth: roads and runways lie on the terrain itself.
          Not 'auto' (reversed-Z): USF 0.9.0's experimental volumetric clouds render with a camera
          that reversed-Z cannot update. */}
      <SimulationView
        renderers={renderers}
        camera={cameras}
        assets={ASSETS}
        frame={WORLD_FRAME}
        depthBuffer="logarithmic"
        shadows={!OFF.has('shadows')}
      >
        <CameraLens fov={CAMERA_FOV} far={CAMERA_FAR} />
        {!OFF.has('adaptive') && <AdaptiveResolution />}
        {/* the terrain before the sky (USF ADR 0018 §7.7); the lens keeps the far plane */}
        <SurfaceFiltering />
        {!OFF.has('terrain') && <Ground />}
        {!OFF.has('terrain') && !OFF.has('surfaces') && terrainSource.real && (
          <RunwaySurface terrain={terrain} />
        )}
        {!OFF.has('trees') && (
          <VegetationLayer vegetation={vegetation} sun={sunDirection} shadow={SUN_SHADOW} />
        )}
        <SkyDome />
        {!OFF.has('reflections') && <SkyEnvironment />}
        <SunLight shadow={SUN_SHADOW} />
        <Moon />
        <StarField catalog={BRIGHT_STARS} />
        {!OFF.has('clouds') && <VolumetricCloudsProto settings={CLOUD_SETTINGS} />}
        <Fog />
      </SimulationView>
      {!OFF.has('terrain') && <TerrainCover />}
      <div className="pickers">
        <AircraftPicker current={aircraft} />
        {terrain.imagery !== undefined && <GroundPicker />}
        {terrainSource.overlays.length > 0 && <FineGroundPicker />}
      </div>
      <StatusLine craft={scene.craft} />
      {airframe === undefined ? null : <EnginePanel airframe={airframe} craft={scene.craft} />}
      {airframe === undefined ? null : <ControlsPanel airframe={airframe} craft={scene.craft} />}
      {airframe === undefined ? null : (
        <TelemetryPanel craft={scene.craft} gravity={GRAVITY} parts={airframe.parts?.parts} />
      )}
      {!OFF.has('minimap') && <MinimapPanel craft={scene.craft} terrain={terrain} />}
      <div className="credits">
        {BRIGHT_STARS.licence}
        <details>
          <summary>{terrainSource.summary}</summary>
          {terrainSource.credits.map((text) => (
            <p key={text}>{text}</p>
          ))}
        </details>
      </div>
    </UsfProvider>
  </StrictMode>,
);
loop.start();
