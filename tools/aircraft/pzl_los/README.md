# pzl_los: PZL.37B Łoś model pipeline

Independent Blender pipeline for the PZL.37B Łoś twin-engine bomber (1939, twin fins, Bristol
Pegasus XX engines, Polish Air Force livery). It shares no code with any other aircraft in this
repository: `lib/` holds this pipeline's own copies of the mesh and texture helpers.

Spec: `docs/prompts/aircraft/pzl_los.md`. Reference images: `reference/` (source URLs in
`reference_sources.tsv`).

## Build

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/aircraft/pzl_los/build.py
/Applications/Blender.app/Contents/MacOS/Blender -b tools/aircraft/pzl_los/out/pzl_los.blend -P tools/aircraft/pzl_los/export.py
npm run model:check:pzl_los
```

Review renders (EEVEE, slow; `PZL_VIEWS=overall,nose` limits the views):

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b tools/aircraft/pzl_los/out/pzl_los.blend -P tools/aircraft/pzl_los/render.py
```

Outputs: `public/models/pzl_los/pzl_los.glb` (visual, LOD0-2, embedded textures) and
`pzl_los_colliders.glb` (`COL_*` only). The build is deterministic: same sources give
byte-identical files (the colliders file's SHA-256 is stored in `extras.fsim`).

| File | Role |
| --- | --- |
| `geom.py` | airframe: wing, fuselage, tail, nacelles, engines, propellers, gear, points, mass budget, colliders |
| `cockpit.py` | interior: crew stations, instrument panel, controls, bomb bay, tanks |
| `textures.py` | generated markings and dial atlases, camouflage colours |
| `skin.py` | the skin atlas: colour, relief and roughness, drawn in metres at their place on the aircraft (see "Surface"); `python3 skin.py <dir>` writes the three images for a look (needs Pillow) |
| `lib/skinkit.py`, `lib/surface.py` | atlas and paint layers of `skin.py`; its material nodes and UVs in Blender |
| `lib/occlusion.py` | ambient occlusion of every vertex |
| `build.py` | materials, node contract, LODs, `extras.fsim`, checks, `.blend` |
| `export.py` | glTF export of the two files |
| `render.py` | review renders to `docs/renders/pzl_los_*.png` |
| `validate.mjs` | contract and plan checks of the shipped files |

## Frame and calibration

Authoring frame: +X right, +Y forward, +Z up, metres. Datum: tip of the nose glazing (station
s = 0), z = 0 on the propeller thrust line; a station s is y = -s. `build.py` moves the origin to
the centre of mass; the glTF has nose -Z, up +Y.

The main drawing is the Modelarz 9/1958 three-view by A. A. Mroczek
(`reference/three_view_pzl37b_modelarz_1958_mroczek.jpg`, CC BY-SA 3.0). Side view, sections and
plan view share one scale; calibrated on the published length 12.92 m:

- station `S(xp) = (xp - 78) / 81.9` m, height `Z(yp) = (192 - yp) / 81.9` m (side view pixels)
- plan-view x pixels are the same stations; spanwise distances use the same 81.9 px/m

Fuselage: half width = W(s) · ellipse(η) · g(s, η) between keyed sections AA..FF of the drawing;
top and bottom lines are pixel tables traced from the side view. Glazing, canopy and bomb doors are
zones of the same loft (no booleans), so their edges follow the skin exactly.

## Numbers and sources

| Quantity | Value | Source |
| --- | --- | --- |
| Span | 17.93 m | pl/en Wikipedia, polot.net data table |
| Length | 12.92 m | as above |
| Height | 4.25 m (model 4.22 m prop blade up; 5.1 m in some sources: other attitude) | Wikipedia; open point |
| Wing area | 53.5 m² published, 52.0 m² modelled planform | polot.net; planform from drawing |
| Empty / reference / max take-off mass | 4935 / 8747 / 9120 kg | polot.net, Wikipedia; reference load in this README |
| Engines | 2 × Bristol Pegasus XX, 9-cylinder radial, 3-blade 3.5 m propellers | Wikipedia, MLP museum photos |
| Fuel | 1246 l published; reference load 945 kg; tank meshes hold 681 l (tank volumes not published) | polot.net; open point |
| Bomb load | 2580 kg max; modelled 20 × 110 kg: 4 in the fuselage bay, 16 in the wing cells (4 cells × 2 stacked per side) | 1939.pl, Wikipedia |
| Crew | 4: commander/bomb aimer, pilot, upper gunner, radio operator/lower gunner | Wikipedia |
| Guns | 3 × 7.92 mm wz.37 (nose, upper, lower) | 1939.pl |

## Deviations and open points

- Tailplane span 6.0 m: assumed (drawing plan view cut at the tail).
- Outer-wing dihedral 5.5° and washout 2°: assumed (no front view with readable angles).
- Cowl diameter 1.48 m instead of the drawing's 1.2 m: the Pegasus XX is 1.4 m across, photos
  show the ring cowl clearly larger than the drawing.
- Wing bomb cell positions: assumed between the spars, inboard of the nacelles.
- Dial scales and face layouts: assumed (no readable panel photo of the B).
- CG at 37.8 % MAC with the reference load: follows from the assumed mass split; real value unknown.
- Pilot seat 0.10 m left of the centreline: assumed from crew photos.
- Slats: one span per section (inner/outer), wing bomb cell doors not movable.
- Squadron emblems omitted (aircraft identity unknown); serial 72.193 is illustrative.
- Lateral CG offsets from pilot-side equipment (3 mm) neglected so that left and right meshes
  mirror exactly.

## Surface

Khaki and light blue sheet metal (`Mat_Khaki`, `Mat_Under_Blue`) share one atlas (`skin.py`): `Tex_Skin`
(colour, 2048 px), `Tex_Skin_Normal` (relief, 2048 px) and `Tex_Skin_ORM` (G roughness, B metalness, R unused;
1024 px). Scale: 162 px/m on the wing's upper side, the fuselage and
nacelle sides and the fins, 97 .. 146 elsewhere. Port and starboard use the same part of the atlas. The markings keep their own colour
texture and take relief and roughness from the atlas through a second UV set (`TEXCOORD_1`).

| what | value | source |
|---|---|---|
| wing ribs: rivet lines | every 0.307 m | drawing, from 2.48 m outwards; the same pitch assumed further in |
| wing spars | 13 % and 64 % of the chord, false spar at 74 % | drawing |
| joints of the wing's sheets | four ahead of, between and behind the spars | drawing |
| fuselage sheet joints | eleven, s 1.70 .. 10.80 m; long joint at z 0.93 m | drawing |
| fin spars and ribs | 2 and 5 | drawing |
| rivet pitch | 40 mm | assumed; drawn larger than real rivets, which are smaller than a pixel |
| fuselage frames midway between the joints, stringers | 8 a side | assumed |
| tailplane ribs and spar, nacelle frames | | assumed |
| fading, dirt, oil, bare metal | behind the engines, on leading edges, at the wing roots | assumed |
| soot | behind the exhaust pipes, along the nacelles and over the wing | assumed |

Ambient occlusion: 64 rays a vertex, reach 1.5 m, with the controls at rest, in `COLOR_0`
(`extras.color0 = "occlusion"` on every material: the application takes it off the light of the sky and the
ground only, a plain viewer multiplies the colour by it). The propeller, glass and the markings shade nothing.

## Mass budget

Empty 4935 kg (engines with accessories 1094, propellers 280, cowls/nacelles/oil tanks 260, wing
with slats, flaps and ailerons 1250, fuselage and glazing 830, tail 210, main gear 430, tail wheel,
systems and equipment 371 and the rest). Reference 8747 kg adds crew 360, fuel 945, oil 207,
guns 100 and bombs 2200 kg. Inertia comes from the part boxes; the budget is in `extras.fsim.mass`.

## Budgets

Triangles: Exterior 86k / 31k / 10k (LOD0/1/2), Cockpit 18k / 2k, Engine_Bay 10k / 4k / 1k.
Visual file about 13 MB, textures about 69 MB uncompressed.

## Plan coverage

| Item | Source | Node | Status |
| --- | --- | --- | --- |
| Fuselage with keyed sections | Modelarz drawing | `Fuselage` | modelled |
| Glazed nose and aiming window | drawing, photos | `Glazing` | modelled |
| Pilot canopy | drawing, photos | `Canopy_Glazing` | modelled |
| Glazing frames | photos | `Glazing_Frames` | modelled |
| Wing with laminar section and closed tips | drawing plan and sections | `Wing_R`, `Wing_L` | modelled |
| Ailerons | drawing | `Aileron_R`, `Aileron_L` | modelled |
| Slats | drawing, photos | `Slat_Inner_R`, `Slat_Outer_R` | modelled |
| Split flaps | drawing | `Flap_Inner_R`, `Flap_Outer_R` | modelled |
| Tailplane and elevators with trim tabs | drawing | `Stab_H_R`, `Elevator_R`, `Trim_Elevator_R` | modelled |
| Twin oval fins and rudders | drawing | `Rudder_R`, `Rudder_L` | modelled |
| Nacelles and ring cowls with gills | drawing, photos | `Nacelle_R`, `Cowl_R`, `Cowl_Gills_R` | modelled |
| Pegasus XX engines | MLP museum photos | `Engine_L`, `Engine_R` | modelled |
| Three-blade propellers | photos | `Prop_1`, `Prop_2` | modelled |
| Retractable twin-wheel main gear and doors | photos | `Gear_Main_L`, `Wheel_Main_L`, `Gear_Door_L_In` | modelled |
| Castering tail wheel | photos | `Tail_Wheel_Fork`, `Wheel_Tail` | modelled |
| Fuselage bomb bay, doors, bombs, racks | 1939.pl | `Bomb_Door_Fwd_L`, `Bombs_Fuselage`, `Bomb_Racks` | modelled |
| Wing bomb cells | 1939.pl | `Wing_Bombs_R` | modelled |
| Commander / bomb aimer station | photos | `Seat_Commander`, `Bombsight_FK_wz38`, `Navigator_Table` | modelled |
| Pilot station and instrument panel | photos | `Seat_Pilot`, `Instrument_Panel`, `Ctl_Yoke` | modelled |
| Engine controls | assumed layout | `Ctl_Throttle_1`, `Ctl_Pitch_1` | modelled |
| Upper gunner and lower gun | 1939.pl | `Gun_Upper`, `Gun_Lower`, `Seat_Gunner` | modelled |
| Radio station | photos | `Radio_N1L`, `Seat_Radio` | modelled |
| Fuel tanks | polot.net capacities | `Fuel_Tank_Fuselage` | modelled |
| Camouflage and chequerboards | photos | `Wing_R_Markings` | texture-only |
| Squadron emblem | none found | | omitted(aircraft identity unknown) |
