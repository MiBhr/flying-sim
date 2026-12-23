"""Build out/mig29.blend from geom.py and cockpit.py.

Run:  blender -b --factory-startup -P tools/aircraft/mig29/build.py
Uses only bpy, bmesh, mathutils, numpy (Blender's own) and the Python standard library.
"""

import json
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import cockpit  # noqa: E402
import geom as G  # noqa: E402
import textures  # noqa: E402
from lib import measure as ms  # noqa: E402
from lib import meshkit as mk  # noqa: E402
from lib import occlusion  # noqa: E402

OUT = os.path.join(HERE, "out")
TEX_DIR = os.path.join(OUT, "textures")

HULL_TOLERANCE_M = 0.02
HULL_MAX_VERTS = 200
LODS = [
    {"level": 0, "suffix": "", "max_distance_m": 40.0},
    {"level": 1, "suffix": "_LOD1", "max_distance_m": 200.0, "ratio": 0.35},
    {"level": 2, "suffix": "_LOD2", "max_distance_m": None, "ratio": 0.10},
]
LOD2_MIN_DIAGONAL_M = 0.25
BUDGET_LIMITS = {"exterior_lod0": 150000, "cockpit_lod0": 60000, "engine_bay_lod0": 60000, "gear_wells_lod0": 10000,
                 "texture_mb": 128.0, "file_mb": 150.0}

# name: (base colour sRGB, metallic, roughness, texture, box-uv tile in metres, flags)
MATERIALS = {
    "Mat_Paint_Top": ((1, 1, 1), 0.0, 0.55, "Tex_Paint_Top", None, {"relief": True}),
    "Mat_Paint_Bottom": ((1, 1, 1), 0.0, 0.55, "Tex_Paint_Bottom", None, {"relief": True}),
    "Mat_Paint_Side": ((1, 1, 1), 0.0, 0.55, "Tex_Paint_Side", None, {"relief": True}),
    "Mat_Paint_Fin": ((1, 1, 1), 0.0, 0.55, "Tex_Paint_Fin", None, {"relief": True}),
    "Mat_Paint_Light": ((0.610, 0.655, 0.672), 0.0, 0.55, None, None, {"double_sided": True}),
    "Mat_Paint_Dark": ((0.335, 0.385, 0.440), 0.0, 0.55, None, None, {}),
    "Mat_Rail_Dark": ((0.300, 0.330, 0.340), 0.0, 0.6, None, None, {}),
    "Mat_Primer_Red": ((0.480, 0.300, 0.250), 0.0, 0.7, None, None, {}),
    "Mat_Glass": ((0.80, 0.86, 0.88), 0.0, 0.04, None, None, {"alpha": "BLEND", "opacity": 0.16, "double_sided": True}),
    "Mat_Glass_Hud": ((0.55, 0.80, 0.70), 0.0, 0.03, None, None, {"alpha": "BLEND", "opacity": 0.10, "double_sided": True}),
    "Mat_Hud_Symbols": ((0.0, 0.0, 0.0), 0.0, 1.0, None, None, {"alpha": "BLEND", "opacity": 0.0, "double_sided": True}),
    "Mat_Irst_Glass": ((0.10, 0.12, 0.14), 0.0, 0.08, None, None, {}),
    "Mat_Lens": ((0.12, 0.14, 0.13), 0.0, 0.06, None, None, {}),
    "Mat_Screen": ((0.02, 0.025, 0.03), 0.0, 0.35, None, None, {}),
    "Mat_Displays": ((1, 1, 1), 0.0, 0.5, "Tex_Displays", None, {"double_sided": True}),
    "Mat_Cockpit_Grey": ((0.500, 0.545, 0.565), 0.0, 0.7, None, None, {"double_sided": True}),
    "Mat_Panel_Black": ((0.055, 0.055, 0.060), 0.0, 0.7, None, None, {"double_sided": True}),
    "Mat_Seat_Grey": ((0.210, 0.215, 0.220), 0.0, 0.8, None, None, {}),
    "Mat_Floor": ((0.33, 0.36, 0.37), 0.0, 0.85, None, None, {"double_sided": True}),
    "Mat_Cushion": ((0.265, 0.185, 0.160), 0.0, 0.8, None, None, {}),
    "Mat_Strap": ((0.560, 0.430, 0.270), 0.0, 0.9, None, None, {"double_sided": True}),
    "Mat_Needle_Yellow": ((0.90, 0.74, 0.15), 0.0, 0.5, None, None, {"double_sided": True}),
    "Mat_Gear_Grey": ((0.470, 0.525, 0.530), 0.0, 0.5, None, None, {"double_sided": True}),
    "Mat_Hub_Green": ((0.170, 0.330, 0.170), 0.0, 0.5, None, None, {}),
    "Mat_Duct": ((0.560, 0.600, 0.610), 0.0, 0.5, None, None, {"double_sided": True}),
    "Mat_Duct_Dim": ((0.33, 0.35, 0.36), 0.0, 0.6, None, None, {"double_sided": True}),
    "Mat_Duct_Deep": ((0.13, 0.135, 0.14), 0.0, 0.7, None, None, {"double_sided": True}),
    "Mat_Chrome": ((0.82, 0.83, 0.84), 1.0, 0.15, None, None, {}),
    "Mat_Steel": ((0.55, 0.56, 0.57), 1.0, 0.4, None, None, {}),
    "Mat_Steel_Dark": ((0.16, 0.16, 0.17), 0.8, 0.5, None, None, {}),
    "Mat_Steel_Warm": ((0.560, 0.530, 0.490), 0.9, 0.45, None, None, {"double_sided": True}),
    "Mat_Nozzle": ((0.170, 0.160, 0.155), 0.7, 0.55, None, None, {"double_sided": True}),
    "Mat_Nozzle_Light": ((0.260, 0.245, 0.230), 0.8, 0.5, None, None, {}),
    "Mat_Burnt": ((0.330, 0.290, 0.260), 0.6, 0.7, None, None, {"double_sided": True}),
    "Mat_Flame_Outer": ((1.0, 0.45, 0.15), 0.0, 1.0, None, None, {"alpha": "BLEND", "opacity": 0.25, "double_sided": True}),
    "Mat_Flame_Core": ((0.75, 0.80, 1.0), 0.0, 1.0, None, None, {"alpha": "BLEND", "opacity": 0.45, "double_sided": True}),
    "Mat_Chute": ((0.800, 0.750, 0.680), 0.0, 0.9, None, None, {"double_sided": True}),
    "Mat_Chute_Line": ((0.740, 0.700, 0.630), 0.0, 0.9, None, None, {}),
    "Mat_Rubber": ((0.10, 0.10, 0.105), 0.0, 0.9, None, None, {}),
    "Mat_Lamp_Red": ((0.78, 0.09, 0.07), 0.0, 0.3, None, None, {}),
    "Mat_Lamp_Green": ((0.10, 0.65, 0.35), 0.0, 0.3, None, None, {}),
    "Mat_Lamp_White": ((0.95, 0.95, 0.90), 0.0, 0.2, None, None, {}),
    "Mat_White": ((0.92, 0.92, 0.90), 0.0, 0.6, None, None, {"double_sided": True}),
    "Mat_Black": ((0.03, 0.03, 0.03), 0.0, 0.6, None, None, {"double_sided": True}),
    "Mat_Collider": ((0.9, 0.2, 0.9), 0.0, 0.8, None, None, {}),
}


def srgb_to_linear(c):
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    return scene


RELIEF = ("_Normal", "_ORM")  # maps that go with a paint map (lib/relief.py): data, not colour


def write_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    arrays, uv, uv_dials = textures.build_all()
    images = {}
    for name in sorted(arrays):
        a = arrays[name]
        h, w = a.shape[:2]
        img = bpy.data.images.new(name, w, h, alpha=True)
        space = "Non-Color" if name.endswith(RELIEF) else "sRGB"
        img.colorspace_settings.name = space
        img.alpha_mode = "STRAIGHT"
        img.pixels.foreach_set(np.ascontiguousarray(a, np.float32).ravel())
        path = os.path.join(TEX_DIR, name + ".png")
        img.filepath_raw = path
        img.file_format = "PNG"
        img.save()
        bpy.data.images.remove(img)
        img = bpy.data.images.load(path)
        img.name = name
        img.colorspace_settings.name = space
        img.pack()
        images[name] = (img, w, h)
    return images, uv, uv_dials


def relief_nodes(tree, bsdf, normal_image, orm_image):
    """Relief, roughness (G) and metalness (B) of a paint map, on the same UVs as its colour."""
    new, link = tree.nodes.new, tree.links.new
    normal, orm = new("ShaderNodeTexImage"), new("ShaderNodeTexImage")
    normal.image, orm.image = normal_image, orm_image
    bump = new("ShaderNodeNormalMap")
    link(normal.outputs["Color"], bump.inputs["Color"])
    link(bump.outputs["Normal"], bsdf.inputs["Normal"])
    split = new("ShaderNodeSeparateColor")
    link(orm.outputs["Color"], split.inputs["Color"])
    link(split.outputs["Green"], bsdf.inputs["Roughness"])
    link(split.outputs["Blue"], bsdf.inputs["Metallic"])


def make_materials(images):
    mats = {}
    for name, (col, metal, rough, tex, _tile, flags) in MATERIALS.items():
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        lin = srgb_to_linear(col)
        bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
        bsdf.inputs["Metallic"].default_value = metal
        bsdf.inputs["Roughness"].default_value = rough
        if tex:
            node = m.node_tree.nodes.new("ShaderNodeTexImage")
            node.image = images[tex][0]
            m.node_tree.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
            if flags.get("alpha"):
                m.node_tree.links.new(node.outputs["Alpha"], bsdf.inputs["Alpha"])
            if flags.get("relief"):
                relief_nodes(m.node_tree, bsdf, images[tex + "_Normal"][0], images[tex + "_ORM"][0])
        if "opacity" in flags:
            bsdf.inputs["Alpha"].default_value = flags["opacity"]
        m.use_backface_culling = not flags.get("double_sided", False)
        m.diffuse_color = (*lin, flags.get("opacity", 1.0))
        mats[name] = m
    return mats


def world_matrix(n, cg):
    ax = n["axes"]
    o = Vector(n["origin"]) - cg
    return Matrix((
        (ax[0][0], ax[1][0], ax[2][0], o.x),
        (ax[0][1], ax[1][1], ax[2][1], o.y),
        (ax[0][2], ax[1][2], ax[2][2], o.z),
        (0.0, 0.0, 0.0, 1.0),
    ))


def box_uv(p, nrm, tile, axis=None):
    ax = axis if axis is not None else max(range(3), key=lambda k: abs(nrm[k]))
    if ax == 0:
        return (p[1] / tile, p[2] / tile)
    if ax == 1:
        return (p[0] / tile, p[2] / tile)
    return (p[0] / tile, p[1] / tile)


def make_mesh_data(name, mesh, mats, wm_inv, cg, keep_normals):
    """Blender mesh from a meshkit Mesh given in datum coordinates."""
    me = bpy.data.meshes.new(name)
    cgv = Vector(cg)
    world = [Vector(p) - cgv for p in mesh.v]
    me.from_pydata([tuple(wm_inv @ p) for p in world], [], mesh.f)
    names = []
    for i in range(len(mesh.f)):
        mn = mesh.fm[i] or mesh.mat
        if mn is None:
            raise ValueError(f"{name}: face {i} has no material")
        if mn not in MATERIALS:
            raise ValueError(f"{name}: unknown material {mn}")
        if mn not in names:
            names.append(mn)
    for mn in names:
        me.materials.append(mats[mn])
    for i, poly in enumerate(me.polygons):
        poly.material_index = names.index(mesh.fm[i] or mesh.mat)
    if not keep_normals:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
    textured = any(MATERIALS[mn][3] for mn in names)
    if textured:
        layer = me.uv_layers.new(name="UVMap")
        for i, poly in enumerate(me.polygons):
            mn = names[poly.material_index]
            tile = MATERIALS[mn][4]
            fuv = mesh.fuv[i]
            if fuv is not None:
                # loop order may differ from the source face after from_pydata: map by vertex
                src = {vi: uv for vi, uv in zip(mesh.f[i], fuv)}
                for li in poly.loop_indices:
                    layer.data[li].uv = src[me.loops[li].vertex_index]
            elif tile:
                nrm = poly.normal
                wn = wm_inv.inverted().to_3x3() @ nrm
                for li in poly.loop_indices:
                    layer.data[li].uv = box_uv(world[me.loops[li].vertex_index], wn, tile,
                                                 getattr(mesh, "uv_axis", None))
            else:
                for li in poly.loop_indices:
                    layer.data[li].uv = (0.0, 0.0)
    for poly in me.polygons:
        poly.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(mesh.smooth_angle))
    me.update()
    return me


def apply_modifiers(obj, mods, mats, cg, wm_inv):
    if not mods:
        return
    scene = bpy.context.scene
    temp = []
    for mod in mods:
        if mod[0] == "solidify":
            n_orig = len(obj.data.polygons)
            m = obj.modifiers.new("solid", "SOLIDIFY")
            m.thickness = mod[1]
            m.offset = -1.0
            m.use_rim = True
            m.use_even_offset = True
            bake(obj)
            if mod[2]:
                if mod[2] not in [mm.name for mm in obj.data.materials]:
                    obj.data.materials.append(mats[mod[2]])
                idx = [mm.name for mm in obj.data.materials].index(mod[2])
                for poly in obj.data.polygons[n_orig:]:
                    poly.material_index = idx
        elif mod[0] == "cut":
            cut = mod[1]
            cm = bpy.data.meshes.new("cutter")
            cgv = Vector(cg)
            cm.from_pydata([tuple(wm_inv @ (Vector(p) - cgv)) for p in cut.v], [], cut.f)
            bm = bmesh.new()
            bm.from_mesh(cm)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(cm)
            bm.free()
            co = bpy.data.objects.new("cutter", cm)
            co.matrix_world = obj.matrix_world
            scene.collection.objects.link(co)
            temp.append(co)
            m = obj.modifiers.new("cut", "BOOLEAN")
            m.operation = "DIFFERENCE"
            m.solver = "EXACT"
            m.object = co
            bake(obj)
        else:
            raise ValueError(f"unknown modifier {mod[0]}")
    for co in temp:
        cm = co.data
        bpy.data.objects.remove(co)
        bpy.data.meshes.remove(cm)


def bake(obj):
    """Replace the object's mesh by its evaluated (modifier-applied) mesh."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), depsgraph=dg)
    old = obj.data
    name = old.name
    obj.modifiers.clear()
    obj.data = new
    bpy.data.meshes.remove(old)
    new.name = name


def tri_count(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def world_verts(obj):
    n = len(obj.data.vertices)
    co = np.empty(n * 3, np.float64)
    obj.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    m = np.array(obj.matrix_world)
    return co @ m[:3, :3].T + m[:3, 3]


def decimated(obj, ratio, name):
    mod = obj.modifiers.new("dec", "DECIMATE")
    mod.ratio = ratio
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), depsgraph=dg)
    obj.modifiers.clear()
    me.name = name
    return me


def group_of(name):
    n = name
    while n is not None:
        if n in ("Exterior", "Cockpit", "Engine_Bay", "Gear_Wells"):
            return n
        n = G.NODES[n]["parent"] if n in G.NODES else None
    return None


def r6(x):
    return round(float(x), 6) + 0.0  # + 0.0 turns -0.0 into 0.0


def f3(v):
    """Authoring vector -> file frame (x right, y up, z aft), rounded."""
    return {"x": r6(v[0]), "y": r6(v[2]), "z": r6(-v[1])}


def fibonacci_dirs(n):
    out = []
    g = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        r = math.sqrt(1 - z * z)
        out.append((r * math.cos(g * i), r * math.sin(g * i), z))
    return np.array(out)


def hull_planes(verts, faces):
    v = np.asarray(verts)
    c = v.mean(axis=0)
    ns, ds = [], []
    for f in faces:
        a, b, cc = v[f[0]], v[f[1]], v[f[2]]
        n = np.cross(b - a, cc - a)
        ln = np.linalg.norm(n)
        # slivers have no reliable direction; their neighbours bound the same region
        edge = max(np.linalg.norm(b - a), np.linalg.norm(cc - a), np.linalg.norm(cc - b))
        if ln < 5e-3 * edge:
            continue
        n /= ln
        d = n @ a
        if n @ c > d:
            n, d = -n, -d
        ns.append(n)
        ds.append(d)
    return np.array(ns), np.array(ds), c


def max_outside(points, ns, ds):
    worst = 0.0
    for i in range(0, len(points), 20000):
        worst = max(worst, float((points[i:i + 20000] @ ns.T - ds).max()))
    return worst


def farthest_outside(points, ns, ds):
    d = np.concatenate([(points[i:i + 20000] @ ns.T - ds).max(axis=1) for i in range(0, len(points), 20000)])
    return int(d.argmax())


def convex_hull(pts):
    """Incremental convex hull in double precision: (vertices used, triangles wound outwards).
    bmesh.ops.convex_hull works in single precision and dropped corners of this shape."""
    p = np.asarray(pts, np.float64)
    a = 0
    b = int(np.linalg.norm(p - p[a], axis=1).argmax())
    c = int(np.linalg.norm(np.cross(p - p[a], p[b] - p[a]), axis=1).argmax())
    n = np.cross(p[b] - p[a], p[c] - p[a])
    e = int(np.abs((p - p[a]) @ n).argmax())
    mid = (p[a] + p[b] + p[c] + p[e]) / 4

    def tri(i, j, k):
        nn = np.cross(p[j] - p[i], p[k] - p[i])
        nn /= np.linalg.norm(nn)
        return ((i, k, j), -nn) if nn @ (mid - p[i]) > 0 else ((i, j, k), nn)
    faces = [tri(*t) for t in ((a, b, c), (a, b, e), (a, c, e), (b, c, e))]
    for i in range(len(p)):
        if i in (a, b, c, e):
            continue
        seen = [f for f in faces if f[1] @ (p[i] - p[f[0][0]]) > 1e-9]
        if not seen:
            continue
        edges = {}
        for (u, v, w), _ in seen:
            for ed in ((u, v), (v, w), (w, u)):
                edges[ed] = True
        faces = [f for f in faces if not any(f is g for g in seen)]
        for (u, v) in edges:
            if (v, u) not in edges:  # horizon
                nn = np.cross(p[v] - p[u], p[i] - p[u])
                faces.append(((u, v, i), nn / max(np.linalg.norm(nn), 1e-15)))
    used = sorted({k for f, _ in faces for k in f})
    ren = {k: r for r, k in enumerate(used)}
    return p[used], [tuple(ren[k] for k in f) for f, _ in faces]


def build_hull(points):
    """Convex hull with <= HULL_MAX_VERTS vertices that encloses the points within tolerance.

    Starts from the support points of a few directions, then adds the vertex lying farthest outside
    until every vertex is within half the tolerance. The search runs over the support points of many
    directions only; the result is measured against all points."""
    def support(n):
        d = fibonacci_dirs(n)
        idx = np.concatenate([np.argmax(points @ d[i:i + 200].T, axis=0) for i in range(0, n, 200)])
        return np.unique(points[idx], axis=0)
    cand = support(4000)
    pts = [tuple(p) for p in support(24)]
    while True:
        verts, faces = convex_hull(pts)
        ns, ds, _ = hull_planes(verts, faces)
        d = (cand @ ns.T - ds).max(axis=1)
        k = int(d.argmax())
        if d[k] <= HULL_TOLERANCE_M * 0.5:  # done for the candidates: look at all points
            cand = np.concatenate([cand, points[farthest_outside(points, ns, ds)][None]])
            d = (cand @ ns.T - ds).max(axis=1)
            k = int(d.argmax())
        if d[k] <= HULL_TOLERANCE_M * 0.5 or len(verts) >= HULL_MAX_VERTS or tuple(cand[k]) in pts:
            break
        pts.append(tuple(cand[k]))
    out = max_outside(points, ns, ds)
    if out > HULL_TOLERANCE_M:
        raise ValueError(f"COL_Hull: visual vertices up to {out:.4f} m outside (tol {HULL_TOLERANCE_M})")
    if len(verts) > HULL_MAX_VERTS:
        raise ValueError(f"COL_Hull: {len(verts)} vertices > {HULL_MAX_VERTS}")
    me = bpy.data.meshes.new("COL_Hull")
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    return me, out


def main():
    scene = reset_scene()
    images, uv, uv_dials = write_textures()
    G.MUST["uv"] = uv
    G.MUST["uv_dials"] = uv_dials
    G.build()
    N = G.NODES

    # internal structure must stay inside the skin: test each vertex against the skin section at
    # its station (fails the build naming the node)
    for nm in cockpit.INSIDE:
        worst = 0.0
        for x, y, z in N[nm]["mesh"].v:
            st = min(max(-y, 0.0), G.S.S_END - 0.001)
            half = G.S.half(st)
            zt, zb = half[0][1], half[-1][1]
            out = max(zb - z, z - zt, 0.0)
            if zb <= z <= zt:
                out = max(out, abs(x) - G.body_x(st, z))
            worst = max(worst, out)
        if worst > 0.002:
            raise ValueError(f"{nm}: sticks out of the fuselage skin by up to {worst * 1000:.0f} mm")
    mats = make_materials(images)

    # ---- mass budget (datum frame) -> centre of mass ------------------------------------------
    budget = []
    lateral = []
    for b in G.MASS_BUDGET:
        if "nodes" in b:
            meshes = []
            for nm in b["nodes"]:
                if nm not in N or N[nm]["mesh"] is None:
                    raise ValueError(f"mass budget '{b['part']}': node {nm} has no mesh")
                meshes.append(N[nm]["mesh"])
            cg, _ = ms.surface_centroid(meshes)
            lateral.append(b["kg"] * float(cg[0]))
            if abs(cg[0]) < 1e-3 or b.get("centreline"):
                cg[0] = 0.0  # symmetric assembly, or a neglected lateral offset (geom.py)
            lo, hi = ms.bbox(meshes)
            budget.append(dict(part=b["part"], kg=b["kg"], cg=tuple(cg), size=tuple(hi - lo)))
        else:
            budget.append(dict(part=b["part"], kg=b["kg"], cg=b["cg"], size=b["size"]))
    empty_kg = sum(b["kg"] for b in budget[:G.MUST["empty_parts"]])
    total, cg, inertia = ms.mass_properties(budget)
    lateral_neglected = sum(lateral) / total
    ms.assert_valid_inertia(inertia)
    cgv = Vector(cg)

    # ---- lifting-surface measurements (datum frame) -------------------------------------------
    def pf(names, span_axis):
        return ms.planform([N[n]["mesh"] for n in names], span_axis, 1)

    surf_defs = [
        ("Wing_R", "wing", ["Wing_R", "Flap_R_Mesh", "Aileron_R_Mesh", "LEF_Inner_R_Mesh", "LEF_Outer_R_Mesh"], 0, 1.0),
        ("Wing_L", "wing", ["Wing_L", "Flap_L_Mesh", "Aileron_L_Mesh", "LEF_Inner_L_Mesh", "LEF_Outer_L_Mesh"], 0, -1.0),
        ("Stab_H_R", "stab_h", ["Stab_H_R_Mesh"], 0, 1.0),
        ("Stab_H_L", "stab_h", ["Stab_H_L_Mesh"], 0, -1.0),
        ("Stab_V_R", "stab_v", ["Stab_V_R", "Rudder_R_Mesh"], 2, 1.0),
        ("Stab_V_L", "stab_v", ["Stab_V_L", "Rudder_L_Mesh"], 2, -1.0),
    ]
    surfaces, pfs = [], {}

    def wing_c4_z(x):
        le = G.wing_pt(x, 0.0, True)
        te_u, te_l = G.wing_pt(x, 1.0, True), G.wing_pt(x, 1.0, False)
        return le[2] + 0.25 * ((te_u[2] + te_l[2]) / 2 - le[2])

    for name, kind, nodes, axis, sign in surf_defs:
        p = pf(nodes, axis)
        pfs[name] = p
        s_abs = np.abs(p["stations"])
        root_end = s_abs.min() if axis == 0 else p["stations"].min()
        ext = (s_abs.max() - s_abs.min()) if axis == 0 else p["span"]
        pos = (s_abs - s_abs.min()) if axis == 0 else (p["stations"] - p["stations"].min())
        root_chord = float(p["chords"][pos <= 0.15 * ext].max())
        tip_chord = float(p["chords"][np.argmin(np.abs(pos - 0.95 * ext))])
        if axis == 0:
            sweep = ms.le_sweep_deg(p, sign * (root_end + 0.25 * ext), sign * (root_end + 0.80 * ext))
        else:
            m = (p["stations"] >= root_end + 0.2 * ext) & (p["stations"] <= root_end + 0.7 * ext)
            sweep = float(-math.degrees(math.atan(np.polyfit(p["stations"][m], p["le"][m], 1)[0])))
        y_ac = p["le_mac"] - 0.25 * p["mac"]
        if kind == "wing":
            xm = sign * p["s_mac_abs"]
            ac = (xm, y_ac, wing_c4_z(xm))
            inc = 0.0  # [plan: chord parallel to the fuselage axis]
            (xa_, za_), (xb_, zb_) = G.WING_Z
            dihedral = math.degrees(math.atan2(zb_ - za_, xb_ - xa_))
        elif kind == "stab_h":
            drop = (p["s_mac_abs"] - G.STAB_X[0]) * math.tan(math.radians(G.STAB_ANHEDRAL))
            ac = (sign * p["s_mac_abs"], y_ac, G.STAB_Z - drop)
            inc, dihedral = 0.0, -G.STAB_ANHEDRAL
        else:
            ac = (sign * G.fin_x(p["s_mac"]), y_ac, p["s_mac"])
            inc, dihedral = 0.0, 90.0 - G.FIN_CANT  # leaning outwards
        surfaces.append(dict(name=name, kind=kind, area_m2=r6(p["area"]),
                             span_m=r6(ext if axis == 0 else p["span"]),
                             mac_m=r6(p["mac"]), root_chord_m=r6(root_chord), tip_chord_m=r6(tip_chord),
                             incidence_deg=r6(inc), dihedral_deg=r6(dihedral), sweep_le_deg=r6(sweep),
                             ac_m=f3(Vector(ac) - cgv), _ac=ac))
    by_name = {s_["name"]: s_ for s_ in surfaces}
    for s_ in surfaces:
        if s_["name"].endswith("_L"):
            r_ = by_name[s_["name"][:-2] + "_R"]
            for k_, v_ in r_.items():
                if k_ not in ("name", "ac_m", "_ac"):
                    s_[k_] = v_
            s_["ac_m"] = {"x": -r_["ac_m"]["x"], "y": r_["ac_m"]["y"], "z": r_["ac_m"]["z"]}
            pfs[s_["name"]] = pfs[r_["name"]]
    pw = pfs["Wing_R"]
    wing_area = 2 * pw["area"]
    wing_mac = pw["mac"]
    wing_le_mac = pw["le_mac"]
    wing_ac = (0.0, pw["le_mac"] - 0.25 * pw["mac"], wing_c4_z(pw["s_mac_abs"]))
    stab_ac = (0.0, pfs["Stab_H_R"]["le_mac"] - 0.25 * pfs["Stab_H_R"]["mac"],
               next(s["_ac"] for s in surfaces if s["name"] == "Stab_H_R")[2])
    fin_ac = next(s["_ac"] for s in surfaces if s["name"] == "Stab_V_R")
    G.point("Pt_AC_Wing", wing_ac)
    G.point("Pt_AC_Stab_H", stab_ac)
    G.point("Pt_AC_Stab_V", (0.0, fin_ac[1], fin_ac[2]))
    # reference chord: the trapezoid carried to the centreline, as the published area
    ref_mac, ref_le = G.reference_mac()
    cg_pct_mac = 100.0 * (-cg[1] - ref_le) / ref_mac

    controls = []
    for c in G.CONTROLS:
        axis = 2 if c["kind"] == "rudder" else 0
        cm = N[c["node"] + "_Mesh"]["mesh"]
        mirror = c["node"].endswith("_L")
        if mirror:
            cm = N[c["node"][:-2] + "_R_Mesh"]["mesh"]
        cp = ms.planform([cm], axis, 1)
        if c["kind"] == "airbrake":  # not part of a lifting surface: no chord ratio
            a, b = c["hinge"]
            controls.append(dict(node=c["node"], kind=c["kind"], axis="X", positive=c["positive"],
                                 command_sign=c["command_sign"], min_deg=c["min_deg"], max_deg=c["max_deg"], rest_deg=0.0,
                                 hinge_m=[f3(Vector(a) - cgv), f3(Vector(b) - cgv)], area_m2=r6(cp["area"]), chord_ratio=1.0,
                                 surface=c["surface"]))
            continue
        sp = pfs[c["surface"][:-2] + "_R"] if mirror else pfs[c["surface"]]
        sel = (sp["stations"] >= cp["s_min"]) & (sp["stations"] <= cp["s_max"])
        ratio = (cp["area"] / cp["span"]) / float(sp["chords"][sel].mean())
        a, b = c["hinge"]
        controls.append(dict(node=c["node"], kind=c["kind"], axis="X", positive=c["positive"],
                             command_sign=c["command_sign"], min_deg=c["min_deg"], max_deg=c["max_deg"],
                             rest_deg=0.0, hinge_m=[f3(Vector(a) - cgv), f3(Vector(b) - cgv)],
                             area_m2=r6(cp["area"]), chord_ratio=r6(min(ratio, 1.0)), surface=c["surface"]))

    # ---- objects -------------------------------------------------------------------------------
    col_vis = bpy.data.collections.new("Visual")
    col_col = bpy.data.collections.new("Colliders")
    scene.collection.children.link(col_vis)
    scene.collection.children.link(col_col)
    objs, node_extras = {}, {}
    for name, n in N.items():
        wm = world_matrix(n, cgv)
        if n["kind"] == "mesh":
            me = make_mesh_data(name, n["mesh"], mats, wm.inverted(), cg, n["keep_normals"])
            ob = bpy.data.objects.new(name, me)
        else:
            ob = bpy.data.objects.new(name, None)
            ob.empty_display_size = 0.1
        col_vis.objects.link(ob)
        if n["parent"]:
            ob.parent = objs[n["parent"]]
            ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.matrix_world = wm
        bpy.context.view_layer.update()
        if n["kind"] == "mesh":
            apply_modifiers(ob, n["mods"], mats, cg, wm.inverted())
            for poly in ob.data.polygons:
                poly.use_smooth = True
            ob.data.set_sharp_from_angle(angle=math.radians(n["mesh"].smooth_angle))
        objs[name] = ob
        ex = dict(n["extras"])
        if n["hidden"]:
            ex["hidden"] = True
        if n["kind"] == "mesh":
            ex["lod"] = 0
        node_extras[name] = ex
    bpy.context.view_layer.update()

    t0 = time.time()
    occlusion.write_all({k: objs[k] for k, v in N.items() if v["kind"] == "mesh"})
    print(f"OCCLUSION {time.time() - t0:.0f} s")

    # ---- triangle counts, LODs -----------------------------------------------------------------
    tris = {"Exterior": [0, 0, 0], "Cockpit": [0, 0, 0], "Engine_Bay": [0, 0, 0], "Gear_Wells": [0, 0, 0]}
    lod_nodes = {1: [], 2: []}
    mesh_names = [k for k, v in N.items() if v["kind"] == "mesh"]
    for name in mesh_names:
        ob = objs[name]
        grp = group_of(name)
        if grp is None:
            raise ValueError(f"{name}: mesh node outside Exterior/Cockpit/Engine_Bay")
        t0 = tri_count(ob.data)
        tris[grp][0] += t0
        if not N[name]["lod"] or grp == "Cockpit":
            continue
        wv = world_verts(ob)
        diag = float(np.linalg.norm(wv.max(axis=0) - wv.min(axis=0)))
        for lod in LODS[1:]:
            lvl = lod["level"]
            if lvl == 2 and diag < LOD2_MIN_DIAGONAL_M:
                continue
            lname = name + lod["suffix"]
            if t0 < 80 or N[name]["keep_normals"]:
                me = ob.data
            else:
                me = decimated(ob, lod["ratio"], lname)
            lo = bpy.data.objects.new(lname, me)
            col_vis.objects.link(lo)
            lo.parent = ob.parent
            lo.matrix_parent_inverse = Matrix.Identity(4)
            lo.matrix_world = ob.matrix_world
            objs[lname] = lo
            node_extras[lname] = {"lod": lvl}
            tris[grp][lvl] += tri_count(me)
            lod_nodes[lvl].append(lname)
    # cockpit: one reduced mesh for views from outside
    bm = bmesh.new()
    slot = {}
    cmats = []
    for name in mesh_names:
        if group_of(name) != "Cockpit" or not N[name]["lod"]:
            continue
        ob = objs[name]
        tmp = ob.data.copy()
        tmp.transform(ob.matrix_world)
        base = len(bm.faces)
        bm.from_mesh(tmp)
        bm.faces.ensure_lookup_table()
        for f in list(bm.faces)[base:]:
            mn = tmp.materials[f.material_index].name
            if mn not in slot:
                slot[mn] = len(cmats)
                cmats.append(mn)
            f.material_index = slot[mn]
        bpy.data.meshes.remove(tmp)
    cme = bpy.data.meshes.new("Cockpit_LOD1_src")
    bm.to_mesh(cme)
    bm.free()
    for mn in cmats:
        cme.materials.append(mats[mn])
    cob = bpy.data.objects.new("Cockpit_LOD1", cme)
    col_vis.objects.link(cob)
    cob.parent = objs["Cockpit"]
    cob.matrix_parent_inverse = Matrix.Identity(4)
    cob.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    dme = decimated(cob, 0.25, "Cockpit_LOD1")
    occlusion.activate(dme)  # the merge keeps the attribute but forgets that it is the one to export
    cob.data = dme
    bpy.data.meshes.remove(cme)
    objs["Cockpit_LOD1"] = cob
    node_extras["Cockpit_LOD1"] = {"lod": 1}
    tris["Cockpit"][1] = tri_count(dme)
    bpy.context.view_layer.update()

    # ---- measured bounds, ground attitude, height ----------------------------------------------
    vis = [objs[n] for n in mesh_names if not N[n]["hidden"]]
    allv = np.concatenate([world_verts(o) for o in vis])
    lo_b, hi_b = allv.min(axis=0), allv.max(axis=0)
    length = float(hi_b[1] - lo_b[1])
    span = float(hi_b[0] - lo_b[0])
    wheel = np.array(N["Pt_Gear_Contact_Main_R"]["origin"]) - cg
    nosew = np.array(N["Pt_Gear_Contact_Nose"]["origin"]) - cg
    # attitude on three wheels: the ground line touches both tyres
    pitch = math.atan2(wheel[2] - nosew[2], nosew[1] - wheel[1])
    nrm = np.array([0.0, math.sin(pitch), math.cos(pitch)])  # ground normal in the body frame
    height = float((allv @ nrm).max() - wheel @ nrm)

    # ---- colliders -----------------------------------------------------------------------------
    col_extras = {}

    def add_col(name, me, extras):
        ob = bpy.data.objects.new(name, me)
        col_col.objects.link(ob)
        me.materials.append(mats["Mat_Collider"])
        col_extras[name] = extras

    hull_me, hull_out = build_hull(allv)
    add_col("COL_Hull", hull_me, {"shape": "convex_hull", "parent": "Aircraft",
                                  "tolerance_m": HULL_TOLERANCE_M})

    def kit_mesh(name, m):
        me = bpy.data.meshes.new(name)
        me.from_pydata(m.v, [], m.f)
        b = bmesh.new()
        b.from_mesh(me)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        b.to_mesh(me)
        b.free()
        return me

    def col_box(name, pts):
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        c, s = (lo + hi) / 2, hi - lo
        add_col(name, kit_mesh(name, mk.box(tuple(c), tuple(s))), {
            "shape": "box", "size": {"x": r6(s[0]), "y": r6(s[2]), "z": r6(s[1])},
            "offset": f3(c), "orientation_deg": {"x": 0.0, "y": 0.0, "z": 0.0},
            "parent": "Aircraft"})

    for c in G.COLLIDERS:
        pts = np.concatenate([world_verts(objs[n]) for n in c["nodes"]])
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        ctr = (lo + hi) / 2
        if c["shape"] == "box":
            col_box(c["name"], pts)
        elif c["shape"] == "sphere":
            r = float(np.linalg.norm(pts - ctr, axis=1).max())
            add_col(c["name"], kit_mesh(c["name"], mk.sphere(tuple(ctr), r, 16, 10)), {
                "shape": "sphere", "size": {"x": r6(r), "y": r6(r), "z": r6(r)}, "offset": f3(ctr),
                "orientation_deg": {"x": 0.0, "y": 0.0, "z": 0.0}, "parent": "Aircraft"})
        elif c["shape"] == "capsule":
            # axis along the fuselage (authoring Y = file Z); USF capsules are Y-aligned, hence
            # orientation_deg.x = 90
            r = float(np.hypot(pts[:, 0] - ctr[0], pts[:, 2] - ctr[2]).max())
            seg = float(hi[1] - lo[1]) - 2 * r
            if seg <= 0:
                raise ValueError(f"{c['name']}: segment length <= 0")
            prof = [(1e-6, -seg / 2 - r)]
            prof += [(r * math.cos(math.radians(a)), -seg / 2 + r * math.sin(math.radians(a)))
                     for a in (-60, -30, 0)]
            prof += [(r * math.cos(math.radians(a)), seg / 2 + r * math.sin(math.radians(a)))
                     for a in (0, 30, 60)]
            prof += [(1e-6, seg / 2 + r)]
            m = mk.lathe(prof, tuple(ctr), (0, 1, 0), 16)
            add_col(c["name"], kit_mesh(c["name"], m), {
                "shape": "capsule", "size": {"x": r6(r), "y": r6(seg), "z": r6(r)},
                "offset": f3(ctr), "orientation_deg": {"x": 90.0, "y": 0.0, "z": 0.0},
                "parent": "Aircraft"})
        else:
            raise ValueError(f"{c['name']}: unknown collider shape {c['shape']}")
    col_box("COL_Bounds_box", allv)

    # ---- extras.fsim ---------------------------------------------------------------------------
    def conv_inertia(t):
        # file axes (x, y, z) = authoring (x, z, -y); products defined as sum(m * a * b)
        return {"Ixx": r6(t["Ixx"]), "Iyy": r6(t["Izz"]), "Izz": r6(t["Iyy"]),
                "Ixy": r6(t["Ixz"]), "Ixz": r6(-t["Ixy"]), "Iyz": r6(-t["Iyz"])}

    tex_mb = sum(w * h * 4 * 4 / 3 for _, w, h in images.values()) / 2 ** 20
    instruments, cockpit_controls, switches = [], [], []
    for name in sorted(N):
        ex = N[name]["extras"]
        if "instrument" in ex:
            instruments.append({"node": name, "body": N[name]["parent"], **ex["instrument"]})
        if name.startswith("Ctl_") and "control" in ex:
            cockpit_controls.append({"node": name, **ex["control"]})
        if "positions" in ex:
            switches.append({"node": name, "positions": ex["positions"]})
    for s in surfaces:
        del s["_ac"]
    DOOR = dict(G.DOORS)
    fsim = {
        "schema": G.SCHEMA, "domain": "aircraft", "id": G.AIRCRAFT_ID, "name": G.AIRCRAFT_NAME,
        "frame": {"forward": "-Z", "right": "+X", "up": "+Y", "units": "m,kg,deg",
                  "datum": "station of the radome tip, on the fuselage axis of the drawings",
                  "datum_offset_m": f3(-cgv)},
        "mass": {"empty_kg": r6(empty_kg), "reference_kg": r6(total), "max_takeoff_kg": r6(G.MAX_TAKEOFF_KG),
                 "cg_m": {"x": 0.0, "y": 0.0, "z": 0.0},
                 "cg_percent_mac": r6(cg_pct_mac),
                 "inertia_kgm2": conv_inertia(inertia),
                 "inertia_products": "Ixy = sum(m*x*y) etc.; tensor off-diagonals are -Ixy",
                 "budget": [{"part": b["part"], "kg": b["kg"], "cg_m": f3(Vector(b["cg"]) - cgv),
                             "box_m": {"x": r6(b["size"][0]), "y": r6(b["size"][2]),
                                       "z": r6(b["size"][1])}} for b in budget]},
        "dimensions": {"length_m": r6(length), "span_m": r6(span), "height_m": r6(height), "wing_area_m2": r6(wing_area),
                       "wing_area_gross_m2": r6(G.gross_wing_area()), "wing_area_published_m2": G.WING_AREA_REF,
                       "mac_m": r6(wing_mac), "reference_mac_m": r6(ref_mac), "aspect_ratio": r6(span * span / G.gross_wing_area()), "fuel_kg": G.FUEL_KG},
        "surfaces": surfaces,
        "controls": controls,
        "sign_convention": {
            "flaperon": "the ailerons; roll: positive command = right trailing edge down, left up (node angle = "
                        "command * command_sign); drooped: both trailing edges down",
            "leading_edge_flap": "positive = leading edge down",
            "flap": "positive = trailing edge down",
            "airbrake": "positive = open",
            "elevator": "positive = trailing edge down",
            "rudder": "positive = trailing edge left (nose yaws left)",
            "rotation": "every control node rotates about its local +X, right-handed; "
                        "<Name>_Hinge is the static frame that carries the hinge direction"},
        "engines": [{"node": f"Fan_{i}", "kind": "turbofan_afterburning", "type": "Klimov RD-33", "thrust_point": f"Pt_Thrust_{i}", "thrust_dir": "-Z",
                     "position": pos, "spin_axis": "Z", "spin_sign": -1, "rotating_nodes": [f"Fan_{i}"], "flame": f"Afterburner_Flame_{side}",
                     "nozzle": {"petals": G.MUST["petals"][side], "axis": "X", "open_deg": r6(G.NOZ_OPEN_DEG), "hinge_radius_m": G.NOZ_R[1],
                                "exit_radius_closed_m": G.NOZ_R[2], "petal_length_m": r6(math.hypot(G.NOZ_S[2] - G.NOZ_S[1], G.NOZ_R[1] - G.NOZ_R[2]))}}
                    for i, side, pos in ((1, "L", "left"), (2, "R", "right"))],
        "intakes": [{"engine": i, "door": {"node": f"Intake_Door_{side}", "axis": "X", "closed_deg": r6(G.MUST["intake_door_deg"])},
                     "louvres": {"nodes": [f"Louvre_{side}_{k + 1}" for k in range(G.N_LOUVRES)], "axis": "X", "open_deg": G.LOUVRE_OPEN_DEG}}
                    for i, side in ((1, "L"), (2, "R"))],
        "brake_chute": {"node": "Brake_Chute", "attach": "Pt_Chute", "area_m2": r6(G.MUST["chute_area_m2"])},
        "gear": {"retractable": True, "configuration": "tricycle",
                 "legs": [
                     {"strut": f"Gear_Main_{s}", "wheel": f"Wheel_Main_{s}", "contact": f"Pt_Gear_Contact_Main_{s}",
                      "radius_m": G.MAIN_R, "strut_travel_m": G.MAIN_TRAVEL, "steerable": False,
                      "doors": [{"node": n, "axis": "X", "open_deg": DOOR[n]} for n in (f"Gear_Door_Main_{s}", f"Gear_Door_Wheel_{s}")],
                      "retract": {"node": f"Gear_Main_{s}", "axis": "X", "retracted_deg": r6(G.MUST["main_retract_deg"])}}
                     for s in ("L", "R")] + [
                     {"strut": "Gear_Nose", "wheel": "Wheel_Nose", "contact": "Pt_Gear_Contact_Nose",
                      "radius_m": G.NOSE_R, "strut_travel_m": G.NOSE_TRAVEL, "steerable": True, "kind": "nose_wheel",
                      "steer": {"node": "Nose_Steer", "axis": "X", "max_deg": G.NOSE_STEER_DEG},
                      "doors": [{"node": n, "axis": "X", "open_deg": DOOR[n]} for n in ("Gear_Door_Nose_L", "Gear_Door_Nose_R", "Gear_Brace_Nose")],
                      "retract": {"node": "Gear_Nose", "axis": "X", "retracted_deg": r6(G.MUST["nose_retract_deg"])}}],
                 "track_m": r6(2 * abs(wheel[0])), "wheelbase_m": r6(nosew[1] - wheel[1]),
                 "static_pitch_deg": r6(math.degrees(pitch))},
        "canopy": {"node": "Canopy", "axis": "X", "open_deg": G.CANOPY_OPEN_DEG},
        "guns": [{"node": "Gun_GSh301", "muzzle": "Pt_Gun", "calibre_mm": 30.0}],
        "displays": {"hud": "Display_HUD", "head_down": "Display_HDD"},
        "eye": "Pt_Eye",
        "cockpit": {"group": "Cockpit", "instruments": instruments, "controls": cockpit_controls,
                    "switches": switches, "lamps": []},
        "groups": ["Exterior", "Cockpit", "Engine_Bay", "Gear_Wells"],
        "coverage_table": "README.md#plan-coverage",
        "budgets": {"tris": {"exterior_lod0": tris["Exterior"][0], "cockpit_lod0": tris["Cockpit"][0],
                             "engine_bay_lod0": tris["Engine_Bay"][0], "gear_wells_lod0": tris["Gear_Wells"][0],
                             "exterior_lod1": tris["Exterior"][1], "exterior_lod2": tris["Exterior"][2],
                             "engine_bay_lod1": tris["Engine_Bay"][1],
                             "engine_bay_lod2": tris["Engine_Bay"][2],
                             "cockpit_lod1": tris["Cockpit"][1]},
                    "texture_mb": r6(tex_mb), "file_mb": None, "limits": BUDGET_LIMITS},
        "bounds_m": {"min": {"x": r6(lo_b[0]), "y": r6(lo_b[2]), "z": r6(-hi_b[1])},
                     "max": {"x": r6(hi_b[0]), "y": r6(hi_b[2]), "z": r6(-lo_b[1])}},
        "colliders_file": G.AIRCRAFT_ID + "_colliders.glb", "colliders_sha256": None,
        "colliders": {"hull": "COL_Hull", "hull_tolerance_m": HULL_TOLERANCE_M,
                      "bounds": "COL_Bounds_box",
                      "primitives": [c["name"] for c in G.COLLIDERS]},
        "lods": [{"level": l["level"], "suffix": l["suffix"], "max_distance_m": l["max_distance_m"]}
                 for l in LODS],
        "lod_rule": "mesh nodes carry extras.lod; show level n = nodes whose extras.lod == n; "
                    "Cockpit_LOD1 replaces all other Cockpit meshes in exterior views",
        "hidden_rule": "nodes with extras.hidden = true are hidden until the application shows them",
    }
    node_extras["Aircraft"]["fsim"] = fsim

    side = {"node_extras": node_extras, "collider_extras": col_extras,
            "materials": {k: v[5] for k, v in MATERIALS.items()},
            "report": {"hull_max_outside_m": hull_out, "cg_lateral_neglected_m": lateral_neglected, "hull_verts": len(hull_me.vertices),
                       "cg_datum_m": [float(c) for c in cg], "cg_percent_mac": cg_pct_mac,
                       "height_m": height, "pitch_deg": math.degrees(pitch), "empty_kg": empty_kg, "reference_kg": total,
                       "inertia": inertia, "retract_deg": [G.MUST["main_retract_deg"], G.MUST["nose_retract_deg"]],
                       "wing_area_gross_m2": G.gross_wing_area(), "wing_mac_m": wing_mac,
                       "length_m": length, "span_m": span, "wing_area_m2": wing_area,
                       "tris": tris, "lod_nodes": {str(k): len(v) for k, v in lod_nodes.items()}}}
    with open(os.path.join(OUT, "build_extras.json"), "w") as fh:
        json.dump(side, fh, indent=1, sort_keys=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, G.AIRCRAFT_ID + ".blend"),
                                relative_remap=False)
    print("BUILD_REPORT " + json.dumps(side["report"]))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    main()
