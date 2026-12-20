# flying-sim

Flight simulator built on the Universal Simulation Framework (USF).

## Requirements

- Node 24.22.2 (`.nvmrc`): `nvm use`
- SSH access to the private USF repository (`MiBhr/universal-simulation-framework`)

## Setup

```bash
git clone --recurse-submodules <flying-sim repository>
nvm use
npm install --before=<cutoff date>
```

In an existing clone without the submodule: `git submodule update --init`.

## Commands

| Command | What it does |
|---|---|
| `npm run dev` | Starts the app (Vite) at http://127.0.0.1:5173 |
| `npm run build` | Production build into `dist/` |
| `npm run check` | TypeScript type check (including the USF sources) and Biome |
| `npm test` | Vitest, only `src/**/*.test.ts` |

## How USF is used (USF Blueprint 2.9.0, OD-15)

- USF is a git submodule in `vendor/usf`, pinned to a release tag (now `v0.10.1`).
- `vendor/usf/packages/*` are part of this project's npm workspaces; the app depends on
  `@usf/*` at the exact version (`0.10.1`).
- No library build: the USF packages export TypeScript source, which Vite and `tsc` use directly.
- The peer libraries (React, three.js, React Three Fiber) and the type packages use the exact
  versions pinned in USF's root `package.json`; `tsconfig.json` extends USF's strict base config.

**Upgrading USF:** check out the new tag in `vendor/usf`, change every `@usf/*` version in
`package.json` to the new version, align the peer versions with USF's root `package.json`, run
`npm install`, `npm run check`, `npm test`, and commit the submodule pointer with these changes.

## Controls

| Keys | Action |
|---|---|
| W / S | stick forward / back; it moves while held (full travel in 2 s) and stays where you leave it |
| A / D | stick left / right, likewise |
| Space | centre the stick |
| Q / E | left / right pedal; they move while held (full travel in 1 s) and stay where you leave them |
| F | centre the pedals |
| ↑ / ↓ | throttle up / down |
| ← / → | rpm lever (constant-speed propellers) |
| M, N (held), O | magnetos on / off, starter, stop the engines |
| B | brakes (the first press releases the parking brake) |
| G, Z / X, , / . | gear, flaps up / down, trim nose down / up (where fitted) |
| R | reset (a whole aircraft again, debris cleared) |
| gamepad left stick | stick, added to where the keys hold it |
| gamepad right stick, left / right | pedals, added to where the keys hold them |
| C | next camera (follow, cockpit, chase, orbit, free) |
| [ / ], mouse drag | turn around the aircraft (orbit camera) |
| ' / \, mouse drag | tilt (orbit camera) |
| - / =, mouse wheel | zoom out / in (orbit camera) |
| J L I K, mouse drag | look around (cockpit and free camera) |
| H | look straight ahead (cockpit camera) |
| V | force and moment vectors: main (weight, total, airflow, moments) → every source from 3 % of the weight → off |
| PgUp / PgDn | seat up / down, ±10 cm (cockpit camera) |

## Map

The world is the real ground over 15–17° E, 50–52° N, drawn with USF terrain (`@usf/render/terrain`,
`src/terrain.ts`), and the map data is its only source: nothing in it is invented or flattened.

| What | Source |
|---|---|
| Heights | Copernicus GLO-30 |
| Woods, fields, towns, water (about 10 m) | ESA WorldCover 2021 |
| Roads, railways, rivers, lakes, runways, buildings, single trees and tree rows | OpenStreetMap (Dolnośląskie, Liberecký and Královéhradecký kraj) |

It is the present-day map. Most buildings have no height or roof shape in the source, and trees no
size or species: those are defaults by kind. There are no trees in the woods yet (they are ground
colour only), no bridges or embankments, and the world ends as a flat sea level at the region's edge,
55 km west of the field.

The home field is Jelenia Góra (EPJG, 341 m above sea level). The Fokker D.VII starts on its wheels
on the mapped grass runway 11/29 (803 m × 50 m), 30 m in from the end of runway 29, lined up for
take-off to 295°; the runway follows the ground, up to 2 % steep. `?start=air` starts 1000 m above it on the
same heading, `?aircraft=<id>` picks another aircraft. The flight model, the cameras and the air's density
(height above sea level) use the terrain.

Buildings and tree trunks are solid: the aircraft and its debris strike them; a crown only drags on
the wing passing through it. Trees are drawn to 5 km, buildings to 8 km.

The map in the bottom right corner is a north-up overview centred on the aircraft, drawn from the same
tiles: land cover, roads, railways, rivers, buildings and runways, with a 1 km grid, the heading, a scale bar and, at its
edge, an arrow with the distance to the home field when it is out of view. Click it to change the scale
(3 km, 8 km, 20 km across).

### Terrain tiles

The tiles (97 MB, and 38 MB of map features) are not in git. Without them the page flies over synthetic
relief and says so at the bottom. To make them, from this folder, with the USF repository checked out
beside it:

```bash
node ../usf/packages/terrain/scripts/terrain-data.mjs sources tools/terrain/jelenia-gora.json
```

lists the six source files; put them in `../terrain-data/raw`, then (about 80 s):

```bash
node ../usf/packages/terrain/scripts/terrain-data.mjs generate tools/terrain/jelenia-gora.json
```

For the map features put the three OpenStreetMap extracts named in the configuration (addresses in
USF's `docs/dependencies/openstreetmap.md`) in `../terrain-data/raw/osm`, then (about 2 min, 2.7 GB of
memory):

```bash
node ../usf/packages/terrain/scripts/terrain-data.mjs features tools/terrain/jelenia-gora.json
```

## Damage

The airframe is made of parts (wings, tailplane, fin, engine mount, undercarriage, legs,
propellers) taken from the colliders model. Each part has a strength of 1.5 times the largest
load its design conditions (manoeuvres to the limit load factor, landings, ground handling) put on
its root, and it breaks when the loads on it in flight, on the ground or against an obstacle pass
that. A contact stops the aircraft at once, but the structure takes the impact while it gives way
(about 10 cm), so a slow touch loads it far less than a fast blow. Nothing breaks at a set speed or
sink rate: a hard landing breaks a leg, a gear-up landing slides on the belly, a hard wingtip
strike breaks the wing, a nose-over breaks the propeller, a pull far past the limit load folds the
wings.

A broken part leaves the aircraft: its lift, drag, mass and contact points go, so the rest flies
(or rolls) on as what is left, and it falls as a piece of debris (up to 12 at a time) beside the
wreck. The aircraft is crashed when the fuselage itself is loaded past its strength (an airframe
impact, or a collision against a building or tree); the wreck still moves until it comes to rest.

The status line lists the parts lost, the engine panel shows BROKEN for an engine whose propeller
or mount is gone, and the telemetry panel lists the five most loaded parts as a share of their
strength (red from 80 %). R resets the aircraft whole, with the debris cleared.

## Licence and distribution

Proprietary, all rights reserved (`LICENSE`). Before distributing a build (USF Blueprint §12.5):

- include the third-party notices of the bundled libraries (React, three.js, React Three Fiber
  and others, MIT);
- keep the HYG star data attribution visible (CC BY-SA 4.0; the text comes from
  `BRIGHT_STARS.licence` and is shown at the bottom of the screen);
- keep the terrain attribution visible (Copernicus, ESA WorldCover, © OpenStreetMap contributors; the
  texts come from the tileset's manifest and are shown at the bottom of the screen);
- the tiles in `features/` are offered under the Open Database License 1.0: ship them as plain files with
  their `LICENSE.txt`.
