"""Close-up renders of out/mig29.blend for review -> docs/renders/mig29_*.png.

Run:  blender -b tools/aircraft/mig29/out/mig29.blend -P tools/aircraft/mig29/render.py
Only the LOD0 visual meshes are shown (no LOD1/2, no colliders, no flames; the brake parachute only in its own view).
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
    "overall": dict(eye=d(-12.5, -8.0, 5.0), target=d(0.0, 7.4, 0.2), lens=38),
    "overall_rear": dict(eye=d(11.0, 23.0, 5.0), target=d(0.0, 8.2, 0.3), lens=38),
    "side": dict(eye=d(-40.0, 7.55, 0.6), target=d(0.0, 7.55, 0.6), ortho=18.2),
    "side_right": dict(eye=d(40.0, 7.55, 0.6), target=d(0.0, 7.55, 0.6), ortho=18.2),
    "top": dict(eye=d(0.0, 7.57, 40.0), target=d(0.0, 7.55, 0.0), ortho=28.5),
    "bottom": dict(eye=d(0.0, 7.57, -40.0), target=d(0.0, 7.55, 0.0), ortho=28.5),
    "front": dict(eye=d(0.0, -40.0, 0.6), target=d(0.0, 3.0, 0.6), ortho=12.4),
    "rear": dict(eye=d(0.0, 60.0, 0.6), target=d(0.0, 3.0, 0.6), ortho=12.4),
    "nose": dict(eye=d(-4.6, -1.2, 1.6), target=d(0.0, 3.6, 0.35), lens=36),
    "nose_right": dict(eye=d(4.6, -1.2, 1.6), target=d(0.0, 3.6, 0.35), lens=36),
    "intake": dict(eye=d(-3.0, 2.2, -0.9), target=d(-0.7, 6.4, -0.40), lens=35),
    "intake_closed": dict(eye=d(-3.0, 2.2, 1.2), target=d(-0.7, 6.2, -0.10), lens=35, intake=1.0),
    "gear": dict(eye=d(-5.2, 4.8, -1.2), target=d(0.0, 8.4, -0.8), lens=30),
    "belly": dict(eye=d(-6.0, 3.0, -5.0), target=d(0.0, 8.0, -0.4), lens=32),
    "tail": dict(eye=d(-5.5, 19.5, 2.4), target=d(-0.3, 13.6, 0.7), lens=35),
    "nozzles": dict(eye=d(0.9, 18.2, 0.4), target=d(0.0, 13.8, -0.1), lens=40),
    "tip_wing": dict(eye=d(-7.6, 9.9, 1.1), target=d(-5.3, 11.6, 0.02), lens=45),
    "tip_stab": dict(eye=d(-5.6, 17.6, 0.9), target=d(-3.4, 15.5, -0.05), lens=45),
    "tip_fin": dict(eye=d(-3.6, 12.6, 3.9), target=d(-1.98, 14.2, 2.75), lens=45),
    "cockpit": dict(eye=d(0.0, 4.42, 1.165), target=d(0.0, 3.6, 0.80), lens=17),
    "cockpit_panel": dict(eye=d(0.0, 4.30, 1.02), target=d(0.0, 3.70, 0.58), lens=20, hide=("Ctl_Stick_Mesh",)),
    "cockpit_side": dict(eye=d(0.12, 4.40, 1.10), target=d(-0.40, 4.05, 0.42), lens=16),
    "clean": dict(eye=d(-8.5, 1.0, -6.5), target=d(0.0, 7.8, -0.2), lens=34, gear=0.0),
    "chute": dict(eye=d(-17.0, 12.0, 4.0), target=d(0.0, 18.0, 0.0), lens=28, chute=True),
    "canopy": dict(eye=d(-3.2, 2.4, 2.4), target=d(0.0, 4.4, 0.9), lens=40),
}


def visible(ob):
    n = ob.name
    if ob.type != "MESH" or n.startswith("COL_") or "_LOD" in n or n.startswith("Afterburner_Flame_") or n in ("Brake_Chute_Mesh", "Display_HUD"):
        return False
    return True


def pose_gear(extension):
    """Legs and doors of the undercarriage at an extension of 0 (retracted, closed) or 1."""
    fsim = REPORT_ALL["node_extras"]["Aircraft"]["fsim"]
    for leg in fsim["gear"]["legs"]:
        turn(leg["retract"]["node"], (1.0 - extension) * leg["retract"]["retracted_deg"])
        for door in leg["doors"]:
            turn(door["node"], extension * door["open_deg"])


def pose_intakes(closed):
    """Foreign-object doors closed and louvres open (1), as on the ground with the engines running."""
    for side in REPORT_ALL["node_extras"]["Aircraft"]["fsim"]["intakes"]:
        turn(side["door"]["node"], closed * side["door"]["closed_deg"])
        for n in side["louvres"]["nodes"]:
            turn(n, closed * side["louvres"]["open_deg"])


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
    scene.render.resolution_x, scene.render.resolution_y = int(os.environ.get("MIG29_RENDER_W", 1600)), int(os.environ.get("MIG29_RENDER_W", 1600)) * 10 // 16
    scene.render.film_transparent = False
    scene.eevee.taa_render_samples = int(os.environ.get("MIG29_RENDER_SAMPLES", 64))
    if os.environ.get("MIG29_RENDER_FAST"):  # shape check: textured raster view with cavity shading
        scene.render.engine = "BLENDER_WORKBENCH"
        sh = scene.display.shading
        sh.light, sh.color_type, sh.show_cavity, sh.show_shadows = "STUDIO", "TEXTURE", True, True
        sh.show_backface_culling = True
        scene.display.render_aa = "8"
        sh.studio_light = "outdoor.sl"
        sh.background_type, sh.background_color = "VIEWPORT", (0.55, 0.62, 0.70)
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.exposure = 0.5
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
    only = os.environ.get("MIG29_VIEWS")
    for name, v in VIEWS.items():
        if only and name not in only.split(","):
            continue
        pose_gear(v.get("gear", 1.0))
        pose_intakes(v.get("intake", 0.0))
        bpy.data.objects["Brake_Chute_Mesh"].hide_render = not v.get("chute", False)
        for ob in v.get("hide", ()):
            bpy.data.objects[ob].hide_render = True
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
        scene.render.filepath = os.path.join(os.environ.get("MIG29_RENDER_DIR", DOCS), f"mig29_{name}.png")
        bpy.ops.render.render(write_still=True)
        for ob in v.get("hide", ()):
            bpy.data.objects[ob].hide_render = False
        print("RENDERED", name)


main()
