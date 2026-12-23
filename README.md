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

- USF is a git submodule in `vendor/usf`, pinned to a release tag (now `v0.16.0`).
- `vendor/usf/packages/*` are part of this project's npm workspaces; the app depends on
  `@usf/*` at the exact version (`0.16.0`).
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
| ← / → | rpm lever (constant-speed propellers); coarse / fine pitch (PZL.37) |
| M, N (held), O | magnetos on / off, starter, stop the engines |
| B | brakes (the first press releases the parking brake) |
| T | airbrakes out / in (FA-50, MiG-29) |
| P | brake parachute: streamed, pressed again dropped (MiG-29) |
| G, Z / X, , / . | gear, flaps up / down, trim nose down / up (where fitted) |
| 7 / 8, 9 / 0 | trim left / right wing down, nose left / right (B-25) |
| 1, 2 | feather the left / right propeller and cut its engine; pressed again out of feather, ignition on (B-25) |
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

### Flying the B-25J "Maid in the Shade"

- It starts in flight over Malbork, 800 m above the base at 180 kt (207 mph) indicated, trimmed, heading along runway 26;
  `?start=ground` puts it on the runway. Hands off it holds height and heading.
- Trim works in all three axes. The rpm levers (← / →) set the governors of the constant-speed propellers; the readout shows
  the crankshaft, 2,600 rpm at most. The blower changes gear by itself at the height where the high gear gives more.
- Limits of the manual: gear and flaps 170 mph, dive 340 mph. Stall at 27,000 lb without power 112 mph clean, 98 mph with full flaps.
- Take-off: B releases the brakes, flaps 20° (X twice), full throttle, right pedal against the swing to the left, ease the nose up from
  80 mph; it leaves the ground at about 110 mph.
- One engine: 1 or 2 feathers its propeller and cuts it. The dead left engine is the worse one. To start it again press the key once more and hold N.
- Each engine has 590 kg of fuel; what is burnt lightens the aircraft.

### Flying the PZL.37B I Łoś

- It starts on runway 29 at Jelenia Góra, engines off: M (magnetos), N held until both engines run, B releases the brakes.
- Propellers with two settings and no governor: fine for take-off and climb, coarse for everything else. → held for 2 s sets
  fine, ← coarse; the readout shows which. In fine pitch above some 250 km/h the engines race: watch the tachometers, 2,600 rpm
  at most.
- Take-off: fine pitch, flaps 25° (X once), throttle opened slowly over some 5 s with the rudders ready, tail up from 60 km/h; it leaves
  the ground at about 135 km/h after some 500 m. Gear up (G), flaps up, and coarse pitch once it climbs away.
- Level flight on nominal power: 412 km/h at 2,600 m. Hands off at about 275 km/h low down.
- Slats open by themselves near the stall: 143 km/h clean and 124 km/h with full flaps (60°) at 8,500 kg. Over the fence at 140 km/h.
- One engine: O stops both, so an engine failure comes only from damage. The propellers do not feather; below some 190 km/h the
  rudders no longer hold a dead left engine.

### Flying the FA-50

- Start: M (master switch), then N; the starter holds itself in and the engine is at idle after about
  30 s. O or M shuts it down.
- Throttle: ↑ stops at full dry thrust (MIL). Let go and press again to go on into the afterburner.
- Side stick and pedals are spring-centred: they return when the keys are let go. The flight control
  computer reads them as commands: stick back or forward asks for a load factor (+8 to −3 g), left or
  right for a roll rate, the pedals for a sideslip. Hands off, the aircraft holds its flight path. It
  keeps the angle of attack below about 25° and moves the leading-edge flaps and, with the gear down,
  the flaperons by itself; there is no flap lever and no trim.
- On the ground the pedals also steer the nose wheel, less the faster it rolls.
- Take-off: B releases the parking brake, full afterburner, about a third of back stick from 280 km/h.
- Fuel burns off and lightens the aircraft: 2191 kg last about 8 minutes at full afterburner low down.
- The cockpit displays are live. The head-up display is conformal: its horizon and flight-path marker
  lie on the real ones from the seat's middle position.

### Flying the MiG-29

- Starts from Malbork like the FA-50; engines, throttles and the spring-centred stick work the same way
  (M, then N for both engines). The left and right lever move together.
- The real aircraft is not fly-by-wire. Its dampers, stick gearing and angle-of-attack limiter are
  represented by the same kind of control law, with the limits of its textbook: +9/−2.5 g and 26° up to
  Mach 0.85, +7/−1.5 g and 15° above. The leading-edge flaps move by themselves; the flaps have a lever
  (X down, Z up): 25° for take-off and landing.
- Take-off: flaps down, B releases the parking brake, nose up to about 12° from 190 km/h; it leaves the
  ground at about 260 km/h after some 600 m without the afterburner and 330 m with it.
- Landing: about 270 km/h at 9° to 10° angle of attack; from about 14° the tail strikes the ground. Then P for the
  brake parachute, below 310 km/h: faster, its pull parts the weak link and it is gone.
- Below 200 km/h the intakes shut against stones and the engines breathe through the louvres on top.
- The dials read knots and feet as in the Polish aircraft; fuel is in kilograms.

## Map

The world is the real ground of two regions, 14–17° E, 50–52° N round Jelenia Góra and Liberec and
18–21° E, 53–55° N round Malbork, drawn with USF terrain (`@usf/render/terrain`,
`src/terrain.ts`), and the map data is its only source: nothing in it is invented or flattened.

| What | Source |
|---|---|
| Heights | Copernicus GLO-30; 4 × 4 km round Jelenia Góra and Malbork laser-scanned heights of GUGiK, a point every 2.4 m |
| Woods, fields, towns, water (about 10 m) | ESA WorldCover 2021 |
| Roads, railways, rivers, lakes, runways, buildings, single trees and tree rows | OpenStreetMap (Dolnośląskie, Liberecký and Královéhradecký kraj; west of Liberecký kraj, 14–14.7° E, the ground and land cover are there but the map features are not); Pomorskie, Warmińsko-Mazurskie and Kujawsko-Pomorskie round Malbork |

It is the present-day map. Windows, doors, roof tiles, road markings and sleepers are typical of the kind of building
or road, not mapped (USF ADR 0025). Most buildings have no height or roof shape in the source, and trees no
size or species: those are defaults by kind. The map has the woods as areas, not their single trees:
where each stands, its kind and its size are assumed (below). There are no bridges or embankments, and the world ends as a flat sea level at the region's edge
(72 km west of Liberec, 126 km west of Jelenia Góra).

Every aircraft starts from a field (`src/home.ts`), the one of its model, chosen once per page load:
the Albatros B.IIa from Liberec (LKLB, the Aeroklub Liberec's grass runway 16/34, 405 m above sea
level), 30 m in from the south-east end of the mapped runway 34 (894 m of the 1020 m strip), lined up for take-off to
335°, down the 0.8 % slope; the FA-50, the F-35A and the MiG-29 from the fighter base at Malbork (EPMB, 6 m above sea level), 30 m
in from the east end of the mapped concrete runway 08/26 (2750 m with its paved ends), lined up for
take-off on runway 26, to 259°; the B-25J in flight over the same base, 800 m above it on the same heading (`?start=ground`: on
the runway); all the others from Jelenia Góra, as follows.

The home field of the others is Jelenia Góra (EPJG, 341 m above sea level). The Fokker D.VII starts on its wheels
on the mapped grass runway 11/29 (803 m × 50 m), 30 m in from the end of runway 29, lined up for
take-off to 295°; the runway follows the ground, up to 2 % steep. `?start=air` starts 1000 m above it on the
same heading, `?aircraft=<id>` picks another aircraft. The flight model, the cameras and the air's density
(height above sea level) use the terrain.

Buildings and tree trunks are solid, those of the woods too: the aircraft and its debris strike them;
a crown or a bush only drags on the wing passing through it. Single trees are drawn to 5 km, the
trees of the woods to 2.5 km, buildings to 8 km.

The map in the bottom right corner is a north-up overview centred on the aircraft, drawn from the same
tiles: land cover, roads, railways, rivers, buildings and runways, with a 1 km grid, the heading, a scale bar and, at its
edge, an arrow with the distance to the home field when it is out of view. Click it to change the scale
(3 km, 8 km, 20 km across).

### How it looks

Where things are comes from the map; what their surface looks like close up does not, and is drawn
by this app:

- **Ground** (`src/surface-materials.ts`, `src/surface-textures.ts`): one muted colour for each
  land-cover class and four seamless close-up textures, computed at start-up (about half a second),
  so there are no image files.
- **Home runway** (`src/runway-surface.tsx`): concrete slabs with painted markings at Malbork, mown
  and worn grass at the other two fields. Assumed, not mapped: the layout of the markings (the
  standard one of ICAO Annex 14), the paved ends at Malbork being 125 m each, and the taxiways and
  aprons there being concrete, as OpenStreetMap does not name their surface. USF has one colour for
  unnamed and grass aeroways, so the grass strips elsewhere in that region look like concrete too.
- **Woods** (USF `createVegetation` and `VegetationLayer`): trees wherever the land-cover class is trees, bushes where it is
  shrubland, always the same ones for the same map, off the mapped roads, railways, waters, runways
  and buildings. Assumed, not mapped: about 145 trees a hectare (real woods have several times
  more), broadleaves 13–22 m and conifers 16–26 m high, lower ones at the edges, stands of each kind
  about 150 m across, and nearly only conifers above about 700 m. Within 80 m a tree is a full model, past that a picture of it on a card, and past 600 m ever fewer of a wood's trees are drawn, with wider crowns.
- **Light** (`src/sky-environment.tsx`): the sky lights the shaded sides and is reflected in metal,
  paint and glass; it follows the Sun's height. Where an aircraft's model file carries ambient occlusion,
  its corners and gaps get less of this light, but not less of the Sun's.
- **Shadows**: real ones in a 40 m box round the aircraft; trees outside it have soft drawn ones.
  Buildings cast none outside the box.
- **Resolution** (`src/adaptive-resolution.tsx`): on screens with more than one pixel per CSS pixel
  it drops in steps while frames are slow, and never below one.

To see what a part costs, leave it out with `?off=` and any of `clouds`, `shadows`, `terrain`,
`trees`, `fine` (the fine ground), `minimap`, `surfaces`, `reflections`, `adaptive`, separated by commas.

### Terrain tiles

The tiles (97 MB, and 38 MB of map features) are not in git. Without them the page flies over synthetic
relief and says so at the bottom. To make them, from this folder, with the USF repository checked out
beside it:

```bash
node ../usf/packages/terrain/scripts/terrain-data.mjs sources tools/terrain/jelenia-gora.json
```

The command lists the source files; put them in `../terrain-data/raw`, then (about 80 s):

```bash
node ../usf/packages/terrain/scripts/terrain-data.mjs generate tools/terrain/jelenia-gora.json
```

For the map features put the three OpenStreetMap extracts named in the configuration (addresses in
USF's `docs/dependencies/openstreetmap.md`) in `../terrain-data/raw/osm`, then (about 2 min, 2.7 GB of
memory):

```bash
node ../usf/packages/terrain/scripts/terrain-data.mjs features tools/terrain/jelenia-gora.json
```

The region of Malbork has its own configuration, `tools/terrain/malbork.json`, and its own folder of
tiles: run the same commands with it. Its sources are 6 Copernicus, 2 WorldCover and 3 OpenStreetMap
files, 587 MB; the tiles take 156 MB, 42 MB of them map features (about 2 min for each command). A page
uses the region of its aircraft.

Aerial photographs of the ground (USF ADR 0022) are optional. A tileset gets them with the command
`imagery` and the key `imagery` in its configuration (USF's `packages/terrain/README.md`). Where a tileset
has them, the list **Ground** at the top of the page switches between `Photographs + grass` (grass and soil
close by, USF ADR 0026), `Photographs (faster)` and `Textures` while flying. A grass runway is then the one in the
photograph; places without a photograph keep the textures. `PHOTOGRAPH_COLOUR` in `src/ground-view.tsx` sets how much
of the pale light of the air is taken off them and how strong their colours are.

Where a tileset has fine ground (`inserts/`), the list **Terrain** beside it switches between `Detailed` and
`Simple (faster)`. The wheels stand on that ground, so the page loads again and the flight starts anew; the choice
stays in the address as `?off=fine`.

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
