"""The Blender side of the skin atlas (skinkit.py): material nodes and UV coordinates."""

SKIN_UV = "Skin"  # second UV layer of the markings: their place on the skin atlas
RELIEF = ("Tex_Skin_Normal", "Tex_Skin_ORM")  # data, not colour


def relief_nodes(tree, bsdf, images, uv_layer, finish=True):
    """Relief of the skin atlas (skin.py), read through `uv_layer`; with `finish` its roughness and metalness too."""
    new, link = tree.nodes.new, tree.links.new
    uv = new("ShaderNodeUVMap")
    uv.uv_map = uv_layer
    normal = new("ShaderNodeTexImage")
    normal.image = images["Tex_Skin_Normal"][0]
    link(uv.outputs["UV"], normal.inputs["Vector"])
    bump = new("ShaderNodeNormalMap")
    bump.uv_map = uv_layer
    link(normal.outputs["Color"], bump.inputs["Color"])
    link(bump.outputs["Normal"], bsdf.inputs["Normal"])
    if not finish:
        return
    orm = new("ShaderNodeTexImage")
    orm.image = images["Tex_Skin_ORM"][0]
    link(uv.outputs["UV"], orm.inputs["Vector"])
    split = new("ShaderNodeSeparateColor")
    link(orm.outputs["Color"], split.inputs["Color"])
    link(split.outputs["Green"], bsdf.inputs["Roughness"])
    link(split.outputs["Blue"], bsdf.inputs["Metallic"])


def skin_uv(skin, name, ob, cg):
    """UVs of the faces painted from the skin atlas, on the finished mesh (cuts and shells made)."""
    me = ob.data
    skinned = [mm.name in skin.SKIN_MATERIALS for mm in me.materials]
    marked = [mm.name == "Mat_Markings" for mm in me.materials]
    if not any(skinned) and not any(marked):
        return
    base = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    over = me.uv_layers.new(name=SKIN_UV) if any(marked) else None
    base = me.uv_layers["UVMap"]  # adding a layer moves the others
    mw, m3 = ob.matrix_world, ob.matrix_world.to_3x3()
    datum = [tuple(mw @ v.co + cg) for v in me.vertices]
    for poly in me.polygons:
        k = poly.material_index
        if not skinned[k] and not marked[k]:
            continue
        layer = base if skinned[k] else over
        at = skin.project(name, me.materials[k].name, m3 @ poly.normal, mw @ poly.center + cg)
        for li in poly.loop_indices:
            layer.data[li].uv = at(datum[me.loops[li].vertex_index])


def grain_uv(points, tile):
    """UVs of one face with v along its longest edge: the grain of a strut runs along it."""
    n = len(points)
    along = max((points[(i + 1) % n] - points[i] for i in range(n)), key=lambda e: e.length).normalized()
    across = max((points[(i + 1) % n] - points[i] for i in range(n)), key=lambda e: e.cross(along).length)
    across = (across - along * across.dot(along)).normalized()
    if max(along, key=abs) < 0:
        along = -along
    return [(p.dot(across) / tile, p.dot(along) / (4 * tile)) for p in points]
