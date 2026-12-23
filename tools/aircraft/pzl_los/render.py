"""Close-up renders of out/pzl_los.blend for review -> docs/renders/pzl_los_*.png.

Run:  blender -b tools/aircraft/pzl_los/out/pzl_los.blend -P tools/aircraft/pzl_los/render.py
Only the LOD0 visual meshes are shown (no LOD1/2, no colliders, no hidden propeller discs).
"""

import json
import math
import os

import bpy
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DOCS = os.environ.get('PZL_LOS_DOCS') or os.path.join(REPO, 'docs', 'renders')

with open(os.path.join(HERE, "out", "build_extras.json")) as fh:
    SIDE = json.load(fh)
REPORT, EXTRAS, REST = SIDE["report"], SIDE["node_extras"], {}
CG = Vector(REPORT["cg_datum_m"])


def d(x, s, z):
    """Datum point (x, station, z) -> scene (the scene origin is the centre of mass)."""
    return Vector((x, -s, z)) - CG


GEAR_UP = {"gear": 0.0}
VIEWS = {
    "overall": dict(eye=d(11.0, -7.5, 2.2), target=d(0.0, 5.2, -0.5), lens=36),
    "overall_port": dict(eye=d(-12.0, -6.5, 0.8), target=d(0.0, 5.4, -0.5), lens=38),
    "overall_rear": dict(eye=d(-10.0, 20.5, 4.0), target=d(0.0, 6.2, -0.4), lens=38),
    "below_flight": dict(eye=d(10.0, -5.5, -5.5), target=d(0.0, 5.6, -0.1), lens=36, **GEAR_UP),
    "side": dict(eye=d(-60.0, 6.4, -0.5), target=d(0.0, 6.4, -0.5), ortho=14.8),
    "top": dict(eye=d(0.0, 6.3, 60.0), target=d(0.0, 6.3, 0.0), ortho=22.4, up=(0, 1, 0), **GEAR_UP),
    "bottom": dict(eye=d(0.0, 6.3, -60.0), target=d(0.0, 6.3, 0.0), ortho=22.4, up=(0, 1, 0), **GEAR_UP),
    "front": dict(eye=d(0.0, -60.0, -0.6), target=d(0.0, 4.0, -0.6), ortho=19.2),
    "rear": dict(eye=d(0.0, 70.0, -0.6), target=d(0.0, 4.0, -0.6), ortho=19.2),
    "nose": dict(eye=d(3.0, -1.6, 0.9), target=d(0.0, 1.35, 0.1), lens=36),
    "nacelle": dict(eye=d(5.4, -0.7, 0.3), target=d(2.45, 2.9, -0.5), lens=38),
    "gear": dict(eye=d(5.2, 0.4, -2.2), target=d(2.4, 3.8, -1.55), lens=38),
    "gear_rear": dict(eye=d(-0.4, 8.4, -2.4), target=d(2.4, 3.9, -1.5), lens=38),
    "dorsal": dict(eye=d(2.2, 9.6, 2.1), target=d(0.0, 7.0, 0.8), lens=42),
    "tail": dict(eye=d(6.6, 15.6, 2.8), target=d(0.9, 12.0, 0.5), lens=40),
    "tail_skid": dict(eye=d(1.9, 9.6, -1.3), target=d(0.0, 11.4, -0.4), lens=40),
    "wingtip": dict(eye=d(11.4, 0.9, 1.3), target=d(8.3, 4.6, -0.2), lens=42),
    "wingtip_under": dict(eye=d(10.8, 1.9, -1.9), target=d(8.2, 4.8, -0.2), lens=42),
    "tailplane_tip": dict(eye=d(5.2, 9.9, 2.6), target=d(2.6, 12.0, 0.5), lens=42),
    "slats_flaps": dict(eye=d(-11.0, 11.5, -1.6), target=d(-3.6, 5.2, -0.4), lens=36, slats=1.0, flaps=1.0),
    "slats": dict(eye=d(8.6, -0.6, 1.1), target=d(5.4, 3.6, -0.3), lens=40, slats=1.0),
    "bomb_bay": dict(eye=d(-3.6, 1.6, -2.5), target=d(-0.7, 4.7, -0.3), lens=30, bomb_doors=1.0),
    "cockpit": dict(eye=d(0.06, 3.42, 1.00), target=d(0.0, 2.45, 0.50), lens=18),
    "cockpit_pilot": dict(eye=d(0.0, 2.99, 0.86), target=d(0.0, 2.40, 0.62), lens=21),
    "cockpit_left": dict(eye=d(0.24, 3.10, 0.80), target=d(-0.40, 2.62, 0.05), lens=20),
    "commander": dict(eye=d(-0.02, 1.80, 0.36), target=d(0.02, 0.4, -0.25), lens=18),
    "radio": dict(eye=d(0.24, 7.05, 0.72), target=d(-0.18, 5.2, 0.05), lens=18),
    "ventral": dict(eye=d(0.0, 7.30, 0.12), target=d(0.0, 9.3, -0.45), lens=18),
}
# light inside the cabins for the views from within
INSIDE = {"cockpit": (0.0, 3.4, 0.98), "cockpit_pilot": (0.0, 3.3, 0.95), "cockpit_left": (0.1, 3.2, 0.95), "commander": (0.0, 1.6, 0.5),
          "radio": (0.1, 6.6, 0.85), "ventral": (0.0, 7.6, 0.3), "bomb_bay": (-0.8, 3.0, -1.6)}


def pose(gear=1.0, bomb_doors=0.0, slats=0.0, flaps=0.0):
    """Undercarriage up or down with the doors as they stand then; bomb doors, slats and flaps shut or open."""
    fsim = EXTRAS["Aircraft"]["fsim"]

    def turn(name, deg, axis=0):
        bpy.data.objects[name].rotation_mode = "XYZ"
        rot = [0.0, 0.0, 0.0]
        rot[axis] = math.radians(deg)
        q = Euler(rot).to_quaternion()
        ob = bpy.data.objects[name]
        REST.setdefault(name, ob.matrix_basis.copy())
        ob.matrix_basis = REST[name] @ q.to_matrix().to_4x4()
    for leg in (x for x in fsim["gear"]["legs"] if "retract" in x):
        turn(leg["retract"]["node"], (1.0 - gear) * leg["retract"]["retracted_deg"])
        for door in leg["doors"]:
            turn(door["node"], 0.0 if door.get("transit") else gear * door["open_deg"])
    for name in fsim["bomb_bay"]["doors"]:
        turn(name, bomb_doors * EXTRAS[name]["control"]["max"])
    for c in fsim["controls"]:
        if c["kind"] == "flap":
            turn(c["node"], flaps * c["max_deg"])
    for name in fsim["slats"]["nodes"]:  # along the file's Z, which is minus the scene's Y
        ob = bpy.data.objects[name]
        REST.setdefault(name, ob.matrix_basis.copy())
        ob.matrix_basis = REST[name] @ Matrix.Translation((0.0, -slats * EXTRAS[name]["control"]["min"], 0.0))


def visible(ob):
    n = ob.name
    if ob.type != "MESH" or n.startswith("COL_") or "_LOD" in n or n.endswith("_Disc"):
        return False
    return True


def main():
    scene = bpy.context.scene
    for ob in bpy.data.objects:
        show = visible(ob)
        ob.hide_render = not show
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = int(os.environ.get("PZL_LOS_SAMPLES", "32"))
    scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("World") if not scene.world else scene.world
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.70, 0.80, 1.0)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.9
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(40), math.radians(15), math.radians(-35))
    scene.collection.objects.link(sun)
    fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "SUN"))
    fill.data.energy = 1.0
    fill.rotation_euler = (math.radians(-120), 0.0, math.radians(150))
    scene.collection.objects.link(fill)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.clip_start = 0.02
    lamp = bpy.data.objects.new("Cabin", bpy.data.lights.new("Cabin", "POINT"))
    lamp.data.energy = 9.0
    lamp.data.shadow_soft_size = 0.25
    scene.collection.objects.link(lamp)
    for mat in bpy.data.materials:  # glass and the propeller disc without the grain of dithered transparency
        if mat.name in ("Mat_Glass", "Mat_Glass_Tint", "Mat_Glass_Dial", "Mat_Prop_Disc"):
            mat.surface_render_method = "BLENDED"
            mat.use_transparency_overlap = True
    only = os.environ.get("PZL_LOS_VIEWS")
    for name, v in VIEWS.items():
        if only and name not in only.split(","):
            continue
        pose(*(v.get(k, 1.0 if k == "gear" else 0.0) for k in ("gear", "bomb_doors", "slats", "flaps")))
        lamp.hide_render = name not in INSIDE
        lamp.location = d(*INSIDE.get(name, (0, 0, 0)))
        cam.location = v["eye"]
        direction = v["target"] - v["eye"]
        up = v.get("up", (0, 0, 1))
        if up == (0, 0, 1):
            cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        else:  # straight up or down: the nose at the top of the picture
            z = -direction.normalized()
            y = Vector(up)
            cam.rotation_euler = Matrix((y.cross(z), y, z)).transposed().to_euler()
        if "ortho" in v:
            cam.data.type = "ORTHO"
            cam.data.ortho_scale = v["ortho"]
        else:
            cam.data.type = "PERSP"
            cam.data.lens = v["lens"]
        scene.render.filepath = os.path.join(DOCS, f"pzl_los_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED", name)


main()
