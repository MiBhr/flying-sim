"""Close-up renders of out/f35.blend for review -> docs/renders/f35_*.png.

Run:  blender -b tools/aircraft/f35/out/f35.blend -P tools/aircraft/f35/render.py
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
    "three_quarter": dict(eye=d(-11.5, -7.0, 5.0), target=d(0.0, 7.6, 0.2), lens=36),
    "three_quarter_rear": dict(eye=d(11.0, 22.5, 4.6), target=d(0.0, 8.4, 0.4), lens=38),
    "side": dict(eye=d(-40.0, 7.85, 0.4), target=d(0.0, 7.85, 0.4), ortho=16.6),
    "top": dict(eye=d(0.0, 7.82, 40.0), target=d(0.0, 7.8, 0.0), ortho=25.8),
    "bottom": dict(eye=d(0.0, 7.82, -40.0), target=d(0.0, 7.8, 0.0), ortho=25.8, gear=0.0),
    "front": dict(eye=d(0.0, -40.0, 0.4), target=d(0.0, 3.0, 0.4), ortho=11.6),
    "rear": dict(eye=d(0.0, 60.0, 0.4), target=d(0.0, 3.0, 0.4), ortho=11.6),
    "nose": dict(eye=d(-3.4, -2.4, 0.5), target=d(0.0, 2.6, 0.1), lens=38),
    "intake": dict(eye=d(-3.6, 1.6, 0.3), target=d(-1.0, 5.2, 0.0), lens=35),
    "gear": dict(eye=d(-5.6, 5.0, -1.2), target=d(-0.6, 9.2, -0.8), lens=32),
    "gear_nose": dict(eye=d(-2.6, 1.0, -1.0), target=d(0.0, 3.8, -0.8), lens=32),
    "belly": dict(eye=d(-6.5, 3.0, -5.5), target=d(0.0, 8.2, -0.4), lens=30, gear=0.0),
    "belly_front": dict(eye=d(-1.6, 2.6, -2.2), target=d(-0.4, 6.0, -0.5), lens=30, gear=0.0),
    "bays": dict(eye=d(-3.0, 5.0, -4.6), target=d(0.0, 8.4, -0.6), lens=30, gear=0.0, bays=1.0),
    "tail": dict(eye=d(-5.2, 19.0, 2.4), target=d(0.0, 13.4, 0.6), lens=35),
    "nozzle": dict(eye=d(-1.5, 18.0, 0.9), target=d(0.0, 13.9, 0.2), lens=42),
    "tips": dict(eye=d(-7.6, 13.2, 1.7), target=d(-4.6, 11.0, 0.25), lens=40),
    "fin_tip": dict(eye=d(-4.8, 16.6, 3.6), target=d(-2.1, 14.0, 2.3), lens=45),
    "cockpit": dict(eye=d(0.0, 3.50, 1.09), target=d(0.0, 2.7, 0.62), lens=15),
    "cockpit_outside": dict(eye=d(-2.4, 1.6, 2.4), target=d(0.0, 3.1, 0.7), lens=42),
    "clean": dict(eye=d(-8.0, 0.0, -4.6), target=d(0.0, 7.6, 0.0), lens=32, gear=0.0),
    "canopy_open": dict(eye=d(-4.6, 1.0, 1.9), target=d(0.0, 3.4, 0.9), lens=36, canopy=1.0),
}


def visible(ob):
    n = ob.name
    if ob.type != "MESH" or n.startswith("COL_") or "_LOD" in n or n in ("Afterburner_Flame_Mesh", "Display_HMD", "Display_Panorama", "Display_Standby"):
        return False
    return True


def pose_gear(extension):
    """Legs and doors of the undercarriage at an extension of 0 (retracted, closed) or 1."""
    fsim = REPORT_ALL["node_extras"]["Aircraft"]["fsim"]
    for leg in fsim["gear"]["legs"]:
        turn(leg["retract"]["node"], (1.0 - extension) * leg["retract"]["retracted_deg"])
        for door in leg["doors"]:
            turn(door["node"], extension * door["open_deg"])


def pose_extra(bays, canopy):
    fsim = REPORT_ALL["node_extras"]["Aircraft"]["fsim"]
    for bay in fsim["bays"]:
        for door in bay["doors"]:
            turn(door["node"], bays * door["open_deg"])
    turn("Canopy", canopy * fsim["canopy"]["open_deg"])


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
    scene.render.resolution_x, scene.render.resolution_y = int(os.environ.get("F35_RENDER_W", 1600)), int(os.environ.get("F35_RENDER_W", 1600)) * 10 // 16
    scene.render.film_transparent = False
    scene.eevee.taa_render_samples = int(os.environ.get("F35_RENDER_SAMPLES", 64))
    if os.environ.get("F35_RENDER_FAST"):  # shape check: textured raster view with cavity shading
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
    only = os.environ.get("F35_VIEWS")
    for name, v in VIEWS.items():
        if only and name not in only.split(","):
            continue
        pose_gear(v.get("gear", 1.0))
        pose_extra(v.get("bays", 0.0), v.get("canopy", 0.0))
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
        scene.render.filepath = os.path.join(os.environ.get("F35_RENDER_DIR", DOCS), f"f35_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED", name)


main()
