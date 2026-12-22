# USF brief: terrain loading and frame cost

For a session in the USF repository (`universal-simulation-framework`). Source: analysis in `flying-sim` on USF v0.10.2. The change ships as a new USF tag, which `flying-sim` then picks up through its submodule.

## Problem

1. After a page load there is no ground under the aircraft for several seconds (sky only).
2. Terrain then appears in visible layers, coarse to fine.
3. The terrain is the heaviest part of the frame on an integrated GPU (Intel Iris Plus 655).

## What the code does (read in v0.10.2)

- `Terrain.isGuardResident()` covers tile **data** only. Nothing tells an application that the chunk **meshes** and map strips round the aircraft are drawn.
- `TerrainLayer` builds at most `maxChunkBuildsPerFrame` chunks a frame (default 4). A parent is replaced only once every visible child is built (and, away from the camera, has its strips), so refinement advances about one level per step, from level 0 to level 13. Progress is bound to frame count: the lower the fps, the longer it takes.
- Strips and buildings are built in a `FEATURE_BUDGET_MS = 3` slice per frame.
- `selectChunks` (`render/src/terrain/lod.ts`): inside a guard disc a chunk always refines to `simulationLevel + 2`, whatever `maxScreenSpaceErrorPx` says.
- Likely, not proven: a coarse stand-in parent can lie above a camera on the ground and is back-face culled, which shows as sky (see `ROUGH_STAND_IN`, ADR 0021).

## Work items, in order

### 1. "Terrain is drawn" signal
A public way (e.g. `TerrainLayer` `onReady` prop, or a readiness query) to learn that every visible chunk inside the guard is built at its final level, with strips. It must also report again after the guard moves to an unbuilt area, or document that it is one-shot.

`flying-sim` now works round this in `src/terrain-loading.tsx` by looking up the group `usf-terrain` and `userData.chunk.level`; that workaround goes away.

### 2. Faster first fill, no hole
- Build chunks within a time budget per frame, not a fixed count.
- Make sure nothing coarser than the camera's own surroundings can hide the ground: first reproduce the sky-only frame in a test of the selection (`selectChunks` is pure), then fix it.
- Acceptance: with the signal of item 1, the first ready frame has ground under the camera; the number of frames to ready is measured before and after.

### 3. Guard refinement radius
Today `guardRadiusM` sets both data residency and forced mesh refinement. `flying-sim` uses 2000 m. Consider a separate, smaller radius for forced refinement, with screen-space error beyond it.

Constraint: level `simulationLevel + 2` is stride 1 of the 257² data tile, the same samples physics stands on. Under and near the aircraft it must stay, or wheels float or sink. So shrink the radius, not the level.

### 4. Later, only if measurements ask for it
Tile decode and compose, and strip building, in a worker (all on the main thread now). Check the USF dependency rules first.

## Measurements (indicative)

Taken in the desktop app's browser pane, which throttles to 1 fps at times, so **frame times are not reliable**; measure again in a visible Chrome tab.

| Scene (aircraft on the ground at EPJG) | Triangles / frame | Draw calls / frame |
|---|---|---|
| Full | ~524,000 | 476 |
| Without terrain | ~117,000 | 418 |
| Without shadows | ~425,000 | 261 |

- So the terrain is about 400,000 triangles in few draw calls.
- Terrain chunks and strips do **not** cast shadows (only buildings do), so the shadow pass is not a terrain item.
- Raising `maxScreenSpaceErrorPx` to 4 or 8 gave no clear gain; the guard rule above explains it.

## Done when

- Unit tests for the signal and for the selection change; existing terrain tests pass.
- ADR 0018 / 0021 updated where behaviour changes.
- CHANGELOG entry and a new tag (no commit or push without the user's say-so).

## Not part of this work

`flying-sim`'s own changes (loading cover, `?off=` profiling switches, faster minimap tiles) stay in `flying-sim`.
