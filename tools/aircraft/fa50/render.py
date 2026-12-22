"""Close-up renders of out/fa50.blend for review -> docs/renders/fa50_*.png.

Run:  blender -b tools/aircraft/fa50/out/fa50.blend -P tools/aircraft/fa50/render.py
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
    REPORT_ALL = json.load(fh)
REPORT = REPORT_ALL["report"]
CG = Vector(REPORT["cg_datum_m"])


def d(x, s, z):
    """Datum point (x, station, z) -> scene (the scene origin is the centre of mass)."""
    return Vector((x, -s, z)) - CG


VIEWS = {
    "overall": dict(eye=d(-10.5, -6.5, 4.6), target=d(0.0, 6.3, 0.2), lens=38),
    "overall_rear": dict(eye=d(9.5, 19.0, 4.2), target=d(0.0, 7.0, 0.3), lens=38),
    "side": dict(eye=d(-40.0, 6.55, 0.6), target=d(0.0, 6.55, 0.6), ortho=14.0),
    "top": dict(eye=d(0.0, 6.52, 40.0), target=d(0.0, 6.5, 0.0), ortho=22.0),
    "bottom": dict(eye=d(0.0, 6.52, -40.0), target=d(0.0, 6.5, 0.0), ortho=22.0),
    "front": dict(eye=d(0.0, -40.0, 0.5), target=d(0.0, 3.0, 0.5), ortho=10.5),
    "rear": dict(eye=d(0.0, 50.0, 0.5), target=d(0.0, 3.0, 0.5), ortho=10.5),
    "nose": dict(eye=d(-4.2, -1.6, 1.3), target=d(0.0, 3.4, 0.1), lens=38),
    "intake": dict(eye=d(-3.4, 2.4, -0.9), target=d(-0.5, 6.0, -0.4), lens=35),
    "gear": dict(eye=d(-4.6, 4.2, -1.3), target=d(0.0, 7.2, -1.0), lens=32),
    "belly": dict(eye=d(-5.0, 3.0, -4.0), target=d(0.0, 6.6, -0.6), lens=32),
    "tail": dict(eye=d(-4.5, 16.5, 1.8), target=d(0.0, 12.0, 0.5), lens=35),
    "cockpit": dict(eye=d(0.0, 3.68, 0.58), target=d(0.0, 2.9, 0.22), lens=16),
    "cockpit_rear": dict(eye=d(0.0, 5.30, 0.75), target=d(0.0, 4.5, 0.42), lens=16),
    "clean": dict(eye=d(-7.0, 1.0, -5.5), target=d(0.0, 6.8, -0.3), lens=34, gear=0.0),
    "canopy": dict(eye=d(-3.0, 2.6, 1.8), target=d(0.0, 4.2, 0.4), lens=40),
}


def visible(ob):
    n = ob.name
    if ob.type != "MESH" or n.startswith("COL_") or "_LOD" in n or n in ("Afterburner_Flame_Mesh", "Display_HUD"):
        return False
    return True


def pose_gear(extension):
    """Legs and doors of the undercarriage at an extension of 0 (retracted, closed) or 1."""
    fsim = REPORT_ALL["node_extras"]["Aircraft"]["fsim"]
    for leg in fsim["gear"]["legs"]:
        turn(leg["retract"]["node"], (1.0 - extension) * leg["retract"]["retracted_deg"])
        for door in leg["doors"]:
            turn(door["node"], extension * door["open_deg"])


def turn(name, deg):
    ob = bpy.data.objects[name]
    ob.rotation_mode = "XYZ"
    ob.rotation_euler = (math.radians(deg), 0.0, 0.0)


def main():
    scene = bpy.context.scene
    for ob in bpy.data.objects:
        show = visible(ob)
        ob.hide_render = not show
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x, scene.render.resolution_y = int(os.environ.get("FA50_RENDER_W", 1600)), int(os.environ.get("FA50_RENDER_W", 1600)) * 10 // 16
    scene.render.film_transparent = False
    scene.eevee.taa_render_samples = int(os.environ.get("FA50_RENDER_SAMPLES", 64))
    if os.environ.get("FA50_RENDER_FAST"):  # shape check: textured raster view with cavity shading
        scene.render.engine = "BLENDER_WORKBENCH"
        sh = scene.display.shading
        sh.light, sh.color_type, sh.show_cavity, sh.show_shadows = "STUDIO", "TEXTURE", True, True
        sh.show_backface_culling = True
        scene.display.render_aa = "8"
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
    only = os.environ.get("FA50_VIEWS")
    for name, v in VIEWS.items():
        if only and name not in only.split(","):
            continue
        pose_gear(v.get("gear", 1.0))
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
        scene.render.filepath = os.path.join(os.environ.get("FA50_RENDER_DIR", DOCS), f"fa50_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED", name)


main()
