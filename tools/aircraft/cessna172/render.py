"""Close-up renders of out/cessna172.blend for review -> docs/renders/cessna172_*.png.

Run:  blender -b tools/aircraft/cessna172/out/cessna172.blend -P tools/aircraft/cessna172/render.py
Only the LOD0 visual meshes are shown (no LOD1/2, no colliders, no hidden propeller discs).
"""

import json
import math
import os

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DOCS = os.path.join(REPO, "docs", "renders")

with open(os.path.join(HERE, "out", "build_extras.json")) as fh:
    REPORT = json.load(fh)["report"]
CG = Vector(REPORT["cg_datum_m"])


def d(x, s, z):
    """Datum point (x, station, z) -> scene (the scene origin is the centre of mass)."""
    return Vector((x, -s, z)) - CG


VIEWS = {
    "overall": dict(eye=d(-9.0, -7.5, 4.2), target=d(0.0, 2.4, 1.1), lens=35),
    "overall_rear": dict(eye=d(8.5, 14.0, 4.0), target=d(0.0, 2.2, 1.1), lens=35),
    "side": dict(eye=d(-40.0, 2.6, 1.2), target=d(0.0, 2.6, 1.2), ortho=10.5),
    "top": dict(eye=d(0.0, 2.6, 40.0), target=d(0.0, 2.6, 0.0), ortho=12.5, up=(0, 1, 0)),
    "front": dict(eye=d(0.0, -40.0, 1.2), target=d(0.0, 2.0, 1.2), ortho=12.5),
    "rear": dict(eye=d(0.0, 40.0, 1.2), target=d(0.0, 2.0, 1.2), ortho=12.5),
    "wingtip": dict(eye=d(7.6, -1.6, 2.6), target=d(5.0, 1.0, 1.9), lens=40),
    "nose": dict(eye=d(-2.4, -3.2, 1.5), target=d(0.0, -0.3, 1.1), lens=35),
    "gear": dict(eye=d(-2.6, -0.2, 0.7), target=d(0.0, 1.0, 0.45), lens=30),
    "tail": dict(eye=d(-3.0, 10.0, 2.8), target=d(0.0, 5.9, 1.8), lens=35),
    "cockpit": dict(eye=d(0.0, 1.55, 1.62), target=d(-0.05, 0.3, 1.18), lens=24),
    "engine": dict(eye=d(-1.6, -1.8, 1.9), target=d(0.0, -0.4, 1.2), lens=35),
}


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
    scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
    scene.render.resolution_percentage = int(os.environ.get('C172_PCT', '100'))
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
    only = os.environ.get("C172_VIEWS")
    for name, v in VIEWS.items():
        if only and name not in only.split(","):
            continue
        cam.location = v["eye"]
        direction = v["target"] - v["eye"]
        up = v.get("up", (0, 0, 1))
        cam.rotation_euler = direction.to_track_quat("-Z", "Y" if up == (0, 0, 1) else "Y").to_euler()
        if "ortho" in v:
            cam.data.type = "ORTHO"
            cam.data.ortho_scale = v["ortho"]
        else:
            cam.data.type = "PERSP"
            cam.data.lens = v["lens"]
        scene.render.filepath = os.path.join(DOCS, f"cessna172_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED", name)


main()
