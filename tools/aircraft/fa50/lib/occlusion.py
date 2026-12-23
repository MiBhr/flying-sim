"""Ambient occlusion of the finished visual meshes, one value a vertex (0 = shut in, 1 = open).

Kept in the colour attribute "Occlusion" (glTF COLOR_0) and not in a texture: every part gets it, the
untextured ones too, without a second unwrap or another 2048 px image. Deterministic: fixed directions.
"""

import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

NAME = "Occlusion"
RAYS = 64
REACH_M = 1.5  # what lies further off shades nothing; nearer, in proportion
LIFT_M = 0.006  # rays start above the decals, which lie 3-4 mm over the skin
INWARD = 0.2  # a vertex is sampled this far into its faces: its own place may lie inside another part


def _directions():
    """RAYS cosine-weighted directions about +Z (Hammersley points)."""
    out = []
    for i in range(RAYS):
        bits = int(f"{i:06b}"[::-1], 2) / 64.0
        r, a = math.sqrt((i + 0.5) / RAYS), 2 * math.pi * bits
        out.append((r * math.cos(a), r * math.sin(a), math.sqrt(1 - r * r)))
    return np.array(out)


def _open(cast, dirs, vertex, faces, side):
    """Part of the light that reaches a vertex over its faces [(centre, normal)]."""
    shut = 0.0
    k = len(faces)
    for j, (centre, nrm) in enumerate(faces):
        a, b, c = nrm.x * side, nrm.y * side, nrm.z * side
        # two unit vectors across the normal, written out: numpy is slow on single vectors
        if abs(c) < 0.9:
            q = math.hypot(a, b)
            x = (b / q, -a / q, 0.0)
        else:
            q = math.hypot(b, c)
            x = (0.0, c / q, -b / q)
        y = (b * x[2] - c * x[1], c * x[0] - a * x[2], a * x[1] - b * x[0])
        start = vertex.lerp(centre, INWARD) + nrm * (LIFT_M * side)
        for d in (dirs[j::k] @ np.array((x, y, (a, b, c)))).tolist():
            dist = cast(start, Vector(d), REACH_M)[3]
            if dist is not None:
                shut += 1.0 - dist / REACH_M
    return 1.0 - shut / RAYS


def activate(me):
    """Makes the attribute the mesh's colour, which is the one the exporter writes."""
    i = me.color_attributes.find(NAME)
    me.color_attributes.active_color_index = i
    me.color_attributes.render_color_index = i


def write(objects, occluders):
    """Writes the attribute on every mesh of `objects`; only `occluders` stand in the way."""
    verts, tris = [], []
    for ob in occluders:
        base = len(verts)
        verts += [ob.matrix_world @ v.co for v in ob.data.vertices]
        ob.data.calc_loop_triangles()
        tris += [tuple(base + i for i in t.vertices) for t in ob.data.loop_triangles]
    tree = BVHTree.FromPolygons(verts, tris)
    cast = tree.ray_cast
    dirs = _directions()

    for ob in objects:
        me = ob.data
        m3 = ob.matrix_world.to_3x3()
        n = len(me.vertices)
        world = [ob.matrix_world @ v.co for v in me.vertices]
        around = [[] for _ in range(n)]
        me.calc_loop_triangles()
        for t in me.loop_triangles:
            nrm = m3 @ t.normal
            if t.area < 1e-10 or nrm.length < 0.5:
                continue
            a, b, c = (world[i] for i in t.vertices)
            item = ((a + b + c) / 3, nrm.normalized())
            for i in t.vertices:
                around[i].append(item)
        # a sheet seen from both sides may be wound either way (the markings under a wing are wound
        # towards it): its open side counts
        sides = (1.0,) if all(mm.use_backface_culling for mm in me.materials) else (1.0, -1.0)
        values = np.ones(n)
        for i in range(n):
            faces = around[i]
            if not faces:
                continue
            values[i] = max(_open(cast, dirs, world[i], faces[:8], side) for side in sides)
        attr = me.color_attributes.new(NAME, "FLOAT_COLOR", "POINT")
        data = np.ones((n, 4), np.float32)
        data[:, :3] = values[:, None]
        attr.data.foreach_set("color", data.ravel())
        activate(me)


def write_all(meshes):
    """The attribute on all visual meshes {node name: object}. Turning propellers and what one can see
    through shade nothing."""
    clear = {"Mat_Glass", "Mat_Glass_Blue", "Mat_Glass_Hud", "Mat_Hud_Symbols", "Mat_Celluloid", "Mat_Prop_Disc",
             "Mat_Flame_Outer", "Mat_Flame_Core", "Mat_Markings"}
    write(list(meshes.values()), [
        ob for name, ob in meshes.items() if not name.startswith("Prop_")
        and not clear.intersection(mm.name for mm in ob.data.materials)])
