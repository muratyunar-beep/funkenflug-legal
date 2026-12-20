"""MainCharacter - Blender 5.3 Build-Skript (v2, Massstab: Gesamthoehe 4.0 Einheiten).

python build_character.py <ausgabe.blend>

Proportionen (Einheiten): Gesamt ~4.0 | Schuhe 0..0.30 | Beine bis 1.42 | Oberkoerper 1.42..2.57
Kopf (Block) 2.67..3.67, Breite 1.05 | Kopf inkl. Haare ~1.25.
Jedes Teil bekommt beim Zusammenfuehren eine Vertex-Gruppe mit dem Namen des Ziel-Knochens.
"""
import math
import random
import sys

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

OUT = sys.argv[-1] if sys.argv[-1].endswith(".blend") else "MainCharacter.blend"

bpy.ops.wm.read_factory_settings(use_empty=True)
COL = bpy.data.collections.new("CHR_Main")
bpy.context.scene.collection.children.link(COL)
CUR = []


# ============================================================ Materialien
def lin(c):
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]


def bump_for(nt, b, kind, scale, strength, dist):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if kind == "weave":
        tex = nt.nodes.new("ShaderNodeTexChecker")
        tex.inputs["Scale"].default_value = scale
    else:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = scale
        tex.inputs["Detail"].default_value = 6
    nt.links.new(tc.outputs["Object"], tex.inputs["Vector"])
    bn = nt.nodes.new("ShaderNodeBump")
    bn.inputs["Strength"].default_value = strength
    bn.inputs["Distance"].default_value = dist
    nt.links.new(tex.outputs["Fac"], bn.inputs["Height"])
    nt.links.new(bn.outputs["Normal"], b.inputs["Normal"])


def mat(name, rgb, rough=0.5, bump=None, rvar=None, **inp):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*lin(rgb), 1)
    b.inputs["Roughness"].default_value = rough
    for k, v in inp.items():
        b.inputs[k.replace("_", " ")].default_value = v
    if bump:
        bump_for(nt, b, *bump)
    if rvar:
        lo, hi, sc = rvar
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tx = nt.nodes.new("ShaderNodeTexNoise")
        tx.inputs["Scale"].default_value = sc
        tx.inputs["Detail"].default_value = 4
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = lo
        mr.inputs["To Max"].default_value = hi
        nt.links.new(tc.outputs["Object"], tx.inputs["Vector"])
        nt.links.new(tx.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    return m


M = {}
M["skin"] = mat("MAT_Skin", (0.93, 0.58, 0.40), 0.6, bump=("noise", 520, 0.16, 0.003), rvar=(0.58, 0.80, 7.0), Subsurface_Weight=0.35, Subsurface_Scale=0.14, Specular_IOR_Level=0.18)
M["skin"].node_tree.nodes["Principled BSDF"].inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
M["freckle"] = mat("MAT_Freckles", (0.80, 0.46, 0.30), 0.7)
M["hoodie"] = mat("MAT_Hoodie_Red", (0.50, 0.010, 0.026), 0.9, bump=("noise", 330, 0.22, 0.006), rvar=(0.82, 0.97, 5.0), Sheen_Weight=0.08, Specular_IOR_Level=0.2)
M["rib"] = mat("MAT_Hoodie_Rib", (0.50, 0.015, 0.035), 0.88, bump=("weave", 220, 0.25, 0.004))
M["cord"] = mat("MAT_Hoodie_Cords", (0.95, 0.95, 0.93), 0.8, bump=("noise", 120, 0.3, 0.01))
M["denim"] = mat("MAT_Denim", (0.08, 0.13, 0.28), 0.85, bump=("weave", 260, 0.3, 0.004))
M["seam"] = mat("MAT_Denim_Seam", (0.62, 0.45, 0.20), 0.8)
M["shoe"] = mat("MAT_Sneakers", (0.90, 0.90, 0.92), 0.6, bump=("noise", 350, 0.12, 0.004))
M["sole"] = mat("MAT_Sneaker_Sole", (0.24, 0.24, 0.26), 0.72, bump=("noise", 300, 0.2, 0.004))
M["shoe2"] = mat("MAT_Sneaker_Overlay", (0.74, 0.74, 0.77), 0.5, bump=("noise", 260, 0.12, 0.003))
M["rubber_w"] = mat("MAT_Sneaker_Rubber", (0.90, 0.90, 0.88), 0.42)
M["nylon"] = mat("MAT_Backpack", (0.05, 0.05, 0.06), 0.75, bump=("weave", 300, 0.3, 0.004))
M["metal"] = mat("MAT_Details", (0.75, 0.74, 0.7), 0.4, Metallic=0.8)
M["gold"] = mat("MAT_Logo_Gold", (0.9, 0.62, 0.12), 0.5, Metallic=0.35)
M["brow"] = mat("MAT_Eyebrows", (0.16, 0.055, 0.025), 0.55)
M["mouth"] = mat("MAT_Mouth", (0.17, 0.02, 0.03), 0.5)
M["teeth"] = mat("MAT_Teeth", (0.95, 0.94, 0.9), 0.35)
M["tongue"] = mat("MAT_Tongue", (0.85, 0.28, 0.32), 0.5)
M["lash"] = mat("MAT_Lashline", (0.05, 0.03, 0.02), 0.5)
M["sclera"] = mat("MAT_Eyes", (0.97, 0.97, 0.98), 0.1, Coat_Weight=1.0)
M["pupil"] = mat("MAT_Pupils", (0.01, 0.01, 0.01), 0.1, Coat_Weight=1.0)
M["thread"] = mat("MAT_Hoodie_Seam", (0.20, 0.003, 0.009), 0.9)
M["stitch_bag"] = mat("MAT_Backpack_Stitch", (0.17, 0.17, 0.18), 0.8)
M["stitch_shoe"] = mat("MAT_Sneaker_Stitch", (0.60, 0.60, 0.64), 0.8)


def tone(m, lo, scale, detail=5, ao=0.0):
    """dezente Farbvariation (Gebrauchsspuren/Faerbung): Basisfarbe * Rauschen(lo..1)."""
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    base = b.inputs["Base Color"].default_value[:]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tx = nt.nodes.new("ShaderNodeTexNoise")
    tx.inputs["Scale"].default_value = scale
    tx.inputs["Detail"].default_value = detail
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = lo
    mr.inputs["To Max"].default_value = 1.0
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "MULTIPLY"
    mx.inputs["Factor"].default_value = 1.0
    mx.inputs["A"].default_value = base
    nt.links.new(tc.outputs["Object"], tx.inputs["Vector"])
    nt.links.new(tx.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mx.inputs["B"])
    mx.inputs["B"].default_value = (1, 1, 1, 1)
    # Wert (grau) -> RGBA
    cm = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(mr.outputs["Result"], cm.inputs[0])
    nt.links.new(mr.outputs["Result"], cm.inputs[1])
    nt.links.new(mr.outputs["Result"], cm.inputs[2])
    nt.links.new(cm.outputs["Color"], mx.inputs["B"])
    out = mx.outputs["Result"]
    if ao > 0:                                                         # Ambient Occlusion vertieft Falten/Naehte/Fugen
        an = nt.nodes.new("ShaderNodeAmbientOcclusion")
        an.inputs["Distance"].default_value = 0.10
        mr2 = nt.nodes.new("ShaderNodeMapRange")
        mr2.inputs["To Min"].default_value = 1.0 - ao
        mr2.inputs["To Max"].default_value = 1.0
        nt.links.new(an.outputs["AO"], mr2.inputs["Value"])
        cm2 = nt.nodes.new("ShaderNodeCombineColor")
        for i_ in range(3):
            nt.links.new(mr2.outputs["Result"], cm2.inputs[i_])
        m3 = nt.nodes.new("ShaderNodeMix")
        m3.data_type = "RGBA"
        m3.blend_type = "MULTIPLY"
        m3.inputs["Factor"].default_value = 1.0
        nt.links.new(out, m3.inputs["A"])
        nt.links.new(cm2.outputs["Color"], m3.inputs["B"])
        out = m3.outputs["Result"]
    nt.links.new(out, b.inputs["Base Color"])


def fabric(m, kind, scale, strength, dist=0.003):
    """Gewebe/Fasern: feine Wave-Baender (Faden) * Noise (Faserflaum) als zweite Bump-Ebene ueber der bestehenden."""
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    old = b.inputs["Normal"].links[0].from_socket if b.inputs["Normal"].links else None
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "BANDS"
    wv.bands_direction = {"rib": "Z", "twill": "DIAGONAL", "flat": "X"}[kind]
    wv.inputs["Scale"].default_value = scale
    wv.inputs["Distortion"].default_value = 1.5
    wv.inputs["Detail"].default_value = 2
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale * 6
    nz.inputs["Detail"].default_value = 8
    mm = nt.nodes.new("ShaderNodeMath")
    mm.operation = "MULTIPLY_ADD"
    mm.inputs[1].default_value = 0.6
    mm.inputs[2].default_value = 0.4
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], mm.inputs[0])
    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    nt.links.new(wv.outputs["Fac"], m2.inputs[0])
    nt.links.new(mm.outputs["Value"], m2.inputs[1])
    bn = nt.nodes.new("ShaderNodeBump")
    bn.inputs["Strength"].default_value = strength
    bn.inputs["Distance"].default_value = dist
    nt.links.new(m2.outputs["Value"], bn.inputs["Height"])
    if old is not None:
        nt.links.new(old, bn.inputs["Normal"])
    nt.links.new(bn.outputs["Normal"], b.inputs["Normal"])


fabric(M["hoodie"], "flat", 140, 0.25)
fabric(M["denim"], "twill", 200, 0.35)
fabric(M["nylon"], "flat", 220, 0.2)
fabric(M["rib"], "rib", 90, 0.35)
tone(M["hoodie"], 0.86, 4.0, ao=0.5)
tone(M["denim"], 0.78, 5.0, ao=0.45)
tone(M["shoe"], 0.90, 6.0, ao=0.35)
tone(M["shoe2"], 0.92, 6.0, ao=0.3)
tone(M["nylon"], 0.70, 5.0, ao=0.4)
tone(M["skin"], 0.93, 3.0, ao=0.18)
tone(M["rib"], 0.9, 6.0, ao=0.5)
M["hoodie"].node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0.30
M["hoodie"].node_tree.nodes["Principled BSDF"].inputs["Sheen Roughness"].default_value = 0.45

m, nt, hb = new_mat("MAT_Hair")
hb.inputs["Roughness"].default_value = 0.7
hb.inputs["Specular IOR Level"].default_value = 0.18
hb.inputs["Coat Weight"].default_value = 0.0
tc = nt.nodes.new("ShaderNodeTexCoord")
no = nt.nodes.new("ShaderNodeTexNoise")
no.inputs["Scale"].default_value = 3.2
no.inputs["Detail"].default_value = 3
nt.links.new(tc.outputs["Object"], no.inputs["Vector"])
cr = nt.nodes.new("ShaderNodeValToRGB")
cr.color_ramp.elements[0].color = (*lin((0.060, 0.020, 0.010)), 1)
cr.color_ramp.elements[1].color = (*lin((0.26, 0.090, 0.036)), 1)
nt.links.new(no.outputs["Fac"], cr.inputs["Fac"])
_an = nt.nodes.new("ShaderNodeAmbientOcclusion")                       # Haare: Tiefe zwischen den Straehnen
_an.inputs["Distance"].default_value = 0.14
_mr = nt.nodes.new("ShaderNodeMapRange")
_mr.inputs["To Min"].default_value = 0.30
_mr.inputs["To Max"].default_value = 1.0
nt.links.new(_an.outputs["AO"], _mr.inputs["Value"])
_cm = nt.nodes.new("ShaderNodeCombineColor")
for _i in range(3):
    nt.links.new(_mr.outputs["Result"], _cm.inputs[_i])
_mx = nt.nodes.new("ShaderNodeMix")
_mx.data_type = "RGBA"
_mx.blend_type = "MULTIPLY"
_mx.inputs["Factor"].default_value = 1.0
nt.links.new(cr.outputs["Color"], _mx.inputs["A"])
nt.links.new(_cm.outputs["Color"], _mx.inputs["B"])
nt.links.new(_mx.outputs["Result"], hb.inputs["Base Color"])
hb.inputs["Specular IOR Level"].default_value = 0.12
hb.inputs["Sheen Weight"].default_value = 0.25
M["hair"] = m

m, nt, ib = new_mat("MAT_Iris")
ib.inputs["Roughness"].default_value = 0.12
ib.inputs["Coat Weight"].default_value = 1.0
tc = nt.nodes.new("ShaderNodeTexCoord")
gr = nt.nodes.new("ShaderNodeTexGradient")
gr.gradient_type = "SPHERICAL"
nt.links.new(tc.outputs["Generated"], gr.inputs["Vector"])
cr = nt.nodes.new("ShaderNodeValToRGB")
cr.color_ramp.elements[0].position = 0.35
cr.color_ramp.elements[0].color = (*lin((0.12, 0.05, 0.02)), 1)
cr.color_ramp.elements[1].position = 0.85
cr.color_ramp.elements[1].color = (*lin((0.72, 0.38, 0.12)), 1)
nt.links.new(gr.outputs["Fac"], cr.inputs["Fac"])
nt.links.new(cr.outputs["Color"], ib.inputs["Base Color"])
M["iris"] = m

m, nt, sb = new_mat("MAT_Eye_Highlight")
sb.inputs["Base Color"].default_value = (1, 1, 1, 1)
sb.inputs["Emission Color"].default_value = (1, 1, 1, 1)
sb.inputs["Emission Strength"].default_value = 6.0
M["spec"] = m


# ============================================================ Helfer
def finish(obj, material, bone, smooth=True):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    COL.objects.link(obj)
    if material:
        obj.data.materials.append(material)
    if smooth and obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True
    obj["bone"] = bone
    CUR.append(obj)
    return obj


def rbox(name, size, loc, mat_, bone, bevel=0.05, seg=4, rot=(0, 0, 0), cuts=0):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    if cuts:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        ve = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 0.5]
        bmesh.ops.subdivide_edges(bm, edges=ve, cuts=cuts, use_grid_fill=True)
        bm.to_mesh(o.data)
        bm.free()
    o.data.transform(Matrix.Diagonal((*size, 1)))
    o.location = loc
    o.rotation_euler = Euler(rot)
    m = o.modifiers.new("Bevel", "BEVEL")
    m.width = min(bevel, min(size) * 0.49)
    m.segments = seg
    m.limit_method = "ANGLE"
    w = o.modifiers.new("Normals", "WEIGHTED_NORMAL")
    w.keep_sharp = True
    return finish(o, mat_, bone)


def ell(name, axes, loc, mat_, bone, rot=(0, 0, 0), seg=32, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=seg, ring_count=rings)
    o = bpy.context.active_object
    o.name = name
    o.data.transform(Matrix.Diagonal((*axes, 1)))
    o.location = loc
    o.rotation_euler = Euler(rot)
    return finish(o, mat_, bone)


def cyl(name, r, h, loc, mat_, bone, rot=(0, 0, 0), verts=24):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=verts)
    o = bpy.context.active_object
    o.name = name
    o.location = loc
    o.rotation_euler = Euler(rot)
    return finish(o, mat_, bone)


def half_ell(name, axes, loc, mat_, bone, keep="upper", fill=False, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=1.0)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, 1),
                           clear_inner=(keep == "upper"), clear_outer=(keep == "lower"))
    if fill:
        bmesh.ops.edgeloop_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.transform(Matrix.Diagonal((*axes, 1)))
    me.transform(Euler(rot).to_matrix().to_4x4())  # Rotation in die Geometrie einbacken
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    return finish(o, mat_, bone)


def curve(name, pts, radius, mat_, bone, closed_caps=True):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    cu.use_fill_caps = closed_caps
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    return finish(o, mat_, bone, smooth=False)


def bake(o):
    """Modifier/Kurven in Mesh umwandeln, Vertex-Gruppe = Ziel-Knochen."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    for p in me.polygons:
        p.use_smooth = True
    name, mw, bone, keep = o.name, o.matrix_world.copy(), o.get("bone", "root"), o.get("keepgroups", 0)
    bpy.data.objects.remove(o)
    n = bpy.data.objects.new(name, me)
    n.matrix_world = mw
    COL.objects.link(n)
    if not keep:
        vg = n.vertex_groups.new(name=bone)
        vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    n["bone"] = bone
    return n


def seam(name, pts, mat_, bone, target, r=0.0065, off=0.0045, closed=False):
    """Naht: Kurve, per Shrinkwrap exakt auf die Stoffoberflaeche gelegt (liegt nie schwebend/vergraben)."""
    o = curve(name, pts, r, mat_, bone, closed_caps=False)
    CUR.remove(o)
    o.data.resolution_u = 18
    o.data.splines[0].use_cyclic_u = closed
    m = bake(o)
    sw = m.modifiers.new("Wrap", "SHRINKWRAP")
    sw.target = target
    sw.wrap_method = "NEAREST_SURFACEPOINT"
    sw.offset = off
    m["keepgroups"] = 1
    m2 = bake(m)
    CUR.append(m2)
    return m2


def ring_pts(cx, cy, cz, rx, rz, n=10, plane="xz", rot=0.0):
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        u, v = rx * math.cos(a), rz * math.sin(a)
        if plane == "xz":
            out.append((cx + u, cy, cz + v))
        elif plane == "xy":
            out.append((cx + u, cy + rz * math.sin(a), cz))
        else:
            out.append((cx, cy + u, cz + v))
    return out


def merge(name, origin=None):
    objs = list(CUR)
    CUR.clear()
    baked = [bake(o) for o in objs]
    if origin is not None:
        baked.sort(key=lambda x: x.name != origin)
    bpy.ops.object.select_all(action="DESELECT")
    for o in baked:
        o.select_set(True)
    bpy.context.view_layer.objects.active = baked[0]
    if len(baked) > 1:
        bpy.ops.object.join()
    r = bpy.context.view_layer.objects.active
    r.name = name
    r.data.name = name + "_Mesh"
    return r


# ============================================================ Organische Bausteine (v3)
from mathutils import noise as mnoise


def spow(v, m):
    return math.copysign(abs(v) ** m, v)


def ss(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def sblock(name, size, loc, mat_, bone, e=0.5, rot=(0, 0, 0), deform=None, res=(48, 28), smooth_pole=True):
    """Weicher Block (Superellipsoid): e=1 Ellipsoid, e~0.4 rundlicher Block."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=res[0], v_segments=res[1], radius=1.0)
    a, b, c = size[0] / 2, size[1] / 2, size[2] / 2
    for v in bm.verts:
        d = v.co.normalized()
        u = math.atan2(d.y, d.x)
        w = math.asin(max(-1.0, min(1.0, d.z)))
        cw, sw, cu, su = math.cos(w), math.sin(w), math.cos(u), math.sin(u)
        co = Vector((a * spow(cw, e) * spow(cu, e), b * spow(cw, e) * spow(su, e), c * spow(sw, e)))
        v.co = deform(co) if deform else co
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = Euler(rot)
    return finish(o, mat_, bone)


def ridges(o, amp, freq, axis_scale=(1.0, 1.0)):
    """Vertikale Rippen (Buendchen) durch Verschiebung entlang der Normalen."""
    me = o.data
    me.calc_normals() if hasattr(me, "calc_normals") else None
    for v, n in zip(me.vertices, me.vertex_normals):
        ang = math.atan2(v.co.y * axis_scale[1], v.co.x * axis_scale[0])
        v.co += Vector(n.vector) * amp * math.sin(ang * freq)


def blend_merge(name, vox, post=None, smooth=(0.6, 8)):
    """Teile (gleiches Material) zu EINER organischen Huelle verschmelzen: Remesh -> Glaetten -> Gewichte uebertragen."""
    objs = list(CUR)
    CUR.clear()
    pieces = [bake(o) for o in objs]
    bpy.ops.object.select_all(action="DESELECT")
    for o in pieces:
        o.select_set(True)
    bpy.context.view_layer.objects.active = pieces[0]
    if len(pieces) > 1:
        bpy.ops.object.join()
    src = bpy.context.view_layer.objects.active
    src.name = name + "_SRC"
    dst = src.copy()
    dst.data = src.data.copy()
    dst.name = name
    COL.objects.link(dst)
    rm = dst.modifiers.new("Remesh", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = vox
    rm.adaptivity = 0.0
    sm = dst.modifiers.new("Smooth", "SMOOTH")
    sm.factor, sm.iterations = smooth
    dt = dst.modifiers.new("Gewichte", "DATA_TRANSFER")
    dt.object = src
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "NEAREST"
    dt.layers_vgroup_select_src = "ALL"
    dt.layers_vgroup_select_dst = "NAME"
    dst["keepgroups"] = 1
    out = bake(dst)
    bpy.data.objects.remove(src)
    if post:
        me = out.data
        for v, n in zip(me.vertices, me.vertex_normals):
            nn = Vector(n.vector)
            v.co += nn * post(v.co.copy(), nn)
    for p in out.data.polygons:
        p.use_smooth = True
    out["keepgroups"] = 1
    CUR.append(out)
    return out


# ============================================================ Layout (Einheiten)
HZ = 3.17            # Kopfmitte
HW, HD, HH = 1.05, 0.95, 1.0
FY = -HD / 2
F = 1.85
XF = 1.75
EK = 0.86            # Augen kleiner/natuerlicher


def P(x, y, z):
    return (x * XF, FY + (y + 0.25) * F, HZ + z * F)


def A(x, y, z):
    return (x * F, y * F, z * F)


# ============================================================ Kopf (weicher Block, Hals/Nase/Ohren verschmolzen)
def gauss(dx, dz, r):
    return math.exp(-(dx * dx + dz * dz) / (2 * r * r))


def head_def(co):
    x, y, z = co.x, co.y, co.z
    low = 1.0 - ss(-0.5, 0.05, z)                      # 1 am Kinn
    sx = 1.0 - 0.14 * low                               # Kiefer verjuengt sich
    sy = 1.0 - 0.06 * low
    x, y = x * sx, y * sy
    front = ss(-0.05, -0.30, y)                         # nur Gesichtsseite
    ez, mz_ = 0.0185, -0.157
    if front > 0:
        d = 0.0
        d += 0.070 * gauss(abs(x) - 0.30, z - (-0.10), 0.20)            # Wangen (nach vorn)
        d += 0.040 * gauss(x, z - 0.205, 0.40) * ss(0.12, 0.2, 0.5 - abs(x))  # Brauenwulst
        d -= 0.020 * gauss(abs(x) - 0.233, z - ez, 0.12)               # Augenhoehlen
        d += 0.040 * gauss(x, z - (-0.46), 0.14)                        # Kinn
        d += 0.030 * gauss(x, z - 0.06, 0.07)                           # Nasenwurzel
        d -= 0.050 * ss(0.30, 0.5, z)                                   # Stirn rundet nach hinten
        y -= d * front
    return Vector((x, y, z))


MZ_C = HZ + (-0.115 + 0.03) * F           # Oberkante der Mundoeffnung
KOPF = sblock("Kopf", (HW, HD, HH), (0, 0, HZ), M["skin"], "head", e=0.56, deform=head_def, res=(96, 60))
CUTTER = half_ell("Mund_Schnitt", (0.255, 0.16, 0.172), (0, FY - 0.01, MZ_C), M["skin"], "head", keep="lower", fill=True)
CUR.remove(CUTTER)
bm_ = KOPF.modifiers.new("MundSchnitt", "BOOLEAN")
bm_.operation = "DIFFERENCE"
bm_.object = CUTTER
bm_.solver = "EXACT"
for s in (-1, 1):
    sblock(f"Ohr_{s}", (0.10, 0.15, 0.22), (s * (HW / 2 - 0.005), 0.04, HZ - 0.04), M["skin"], "head", e=0.8, res=(24, 16))
sblock("Nase_Ruecken", (0.12, 0.25, 0.28), (0, FY - 0.03, HZ - 0.02), M["skin"], "head", e=0.8, res=(24, 16))
sblock("Nase_Spitze", (0.19, 0.22, 0.16), (0, FY - 0.10, HZ - 0.080), M["skin"], "head", e=0.95, res=(24, 16))
for s_ in (-1, 1):
    sblock(f"Nase_Fluegel_{s_}", (0.10, 0.13, 0.10), (s_ * 0.088, FY - 0.055, HZ - 0.090), M["skin"], "head", e=0.95, res=(16, 12))
curve("Lippe_oben", [(-0.245, FY - 0.012, MZ_C + 0.008), (0, FY - 0.020, MZ_C + 0.012), (0.245, FY - 0.012, MZ_C + 0.008)], 0.034, M["skin"], "head")
curve("Lippe_unten", [(-0.250, FY - 0.010, MZ_C - 0.004), (-0.12, FY - 0.016, MZ_C - 0.150), (0.12, FY - 0.016, MZ_C - 0.150), (0.250, FY - 0.010, MZ_C - 0.004)], 0.037, M["skin"], "head")
for s_ in (-1, 1):
    sblock(f"Wange_{s_}", (0.24, 0.11, 0.20), (s_ * 0.30, FY + 0.02, HZ - 0.13), M["skin"], "head", e=0.8, res=(20, 14))
sblock("Hals", (0.42, 0.40, 0.40), (0, 0.01, 2.66), M["skin"], "neck", e=0.7, res=(32, 20))
SHELL_HEAD = blend_merge("CHR_Main_Head_Haut", 0.013, smooth=(0.5, 6))
bpy.data.objects.remove(CUTTER)

rng = random.Random(11)
n_fr = 0
while n_fr < 40:
    if n_fr < 32:
        s = rng.choice((-1, 1))
        x, z = s * rng.uniform(0.13, 0.235), rng.uniform(-0.125, -0.07)
        if abs(x) < 0.15 and z > -0.09:
            continue
    else:
        x, z = rng.uniform(-0.03, 0.03), rng.uniform(-0.05, -0.01)
    ell(f"Sommersprosse_{n_fr}", A(0.0024, 0.0014, 0.0023), P(x, -0.2503, z), M["freckle"], "head", seg=8, rings=6)
    n_fr += 1
for s_ in (-1, 1):                                                     # plastische Gesichtsfalten (auf die Hautflaeche projiziert)
    seam(f"Nasolabialfalte_{s_}", [(s_ * 0.13, FY - 0.07, HZ - 0.07), (s_ * 0.20, FY - 0.045, HZ - 0.15), (s_ * 0.285, FY - 0.02, HZ - 0.235)], M["skin"], "head", SHELL_HEAD, r=0.0065, off=0.0035)
    seam(f"Augenfalte_unten_{s_}", [(s_ * 0.233 - 0.13, FY - 0.05, HZ - 0.06), (s_ * 0.233, FY - 0.06, HZ - 0.115), (s_ * 0.233 + 0.13, FY - 0.05, HZ - 0.06)], M["skin"], "head", SHELL_HEAD, r=0.0045, off=0.0025)
HEAD = merge("CHR_Main_Head", origin="CHR_Main_Head_Haut")

# ============================================================ Augen, Lider, Brauen
btaper_cu = bpy.data.curves.new("btaper", "CURVE")
sp = btaper_cu.splines.new("POLY")
sp.points.add(3)
for p, c in zip(sp.points, [(0, 0.45, 0, 1), (0.3, 1.0, 0, 1), (0.7, 1.0, 0, 1), (1, 0.4, 0, 1)]):
    p.co = c
btaper = bpy.data.objects.new("btaper", btaper_cu)
bpy.context.scene.collection.objects.link(btaper)

for s, sd in ((-1, "L"), (1, "R")):
    ex, ey, ez = P(s * 0.133, -0.232, 0.01)
    k = EK
    ell(f"Augapfel_{sd}", A(0.104 * k, 0.045, 0.088 * k), (ex, ey - 0.015, ez), M["sclera"], f"eye.{sd}")
    ell(f"Iris_{sd}", A(0.062 * k, 0.014, 0.070 * k), (ex + s * 0.003, P(0, -0.272, 0)[1] - 0.015, ez - 0.006), M["iris"], f"eye.{sd}")
    ell(f"Iris_Ring_{sd}", A(0.067 * k, 0.012, 0.075 * k), (ex + s * 0.003, P(0, -0.272, 0)[1] - 0.015 + 0.003, ez - 0.006), M["lash"], f"eye.{sd}")
    ell(f"Pupille_{sd}", A(0.028 * k, 0.010, 0.032 * k), (ex + s * 0.003, P(0, -0.2815, 0)[1] - 0.015, ez - 0.006), M["pupil"], f"eye.{sd}")
    ell(f"Glanz1_{sd}", A(0.0085, 0.004, 0.0095), (ex + s * 0.030, P(0, -0.288, 0)[1] - 0.015, ez + 0.045), M["spec"], f"eye.{sd}")
    ell(f"Glanz2_{sd}", A(0.0045, 0.0025, 0.005), (ex - s * 0.02, P(0, -0.286, 0)[1] - 0.015, ez - 0.038), M["spec"], f"eye.{sd}")
    merge(f"CHR_Main_Eye_{sd}", origin=f"Augapfel_{sd}")

    half_ell(f"Lid_{sd}", A(0.113 * k, 0.057, 0.100 * k), (ex, ey, ez), M["skin"], f"lid_upper.{sd}", rot=(math.radians(-60), 0, 0))
    curve(f"Lidlinie_{sd}", [(ex - 0.176 * k, ey - 0.052, ez + 0.02), (ex, ey - 0.07, ez + 0.19 * k), (ex + 0.176 * k, ey - 0.052, ez + 0.02)],
          0.005, M["lash"], f"lid_upper.{sd}")
    curve(f"Lidfalte_{sd}", [(ex - 0.16 * k, ey - 0.052, ez + 0.075), (ex, ey - 0.066, ez + 0.215 * k), (ex + 0.16 * k, ey - 0.052, ez + 0.085)], 0.0055, M["skin"], f"lid_upper.{sd}")
    merge(f"CHR_Main_Lid_Upper_{sd}", origin=f"Lid_{sd}")
    half_ell(f"LidU_{sd}", A(0.113 * k, 0.056, 0.100 * k), (ex, ey, ez), M["skin"], f"lid_lower.{sd}", keep="lower", rot=(math.radians(64), 0, 0))
    merge(f"CHR_Main_Lid_Lower_{sd}")

    bx, by, bz = P(s * 0.138, -0.262, 0.145 + (0.015 if s > 0 else 0))
    tilt = -0.10 if s > 0 else -0.05
    pts = [(bx - 0.15, by - 0.02, bz - 0.02), (bx - 0.06, by - 0.03, bz + 0.022), (bx + 0.06, by - 0.03, bz + 0.026), (bx + 0.15, by - 0.02, bz - 0.012)]
    if s < 0:
        pts = [(bx - 0.15, by - 0.02, bz - 0.012), (bx - 0.06, by - 0.03, bz + 0.030), (bx + 0.06, by - 0.03, bz + 0.018), (bx + 0.15, by - 0.02, bz - 0.026)]
    cu = curve(f"Braue_{sd}", pts, 0.037, M["brow"], f"brow.{sd}")
    cu.data.taper_object = btaper
    merge(f"CHR_Main_Brow_{sd}")
bpy.data.objects.remove(btaper)

# Mund: Innenraum sitzt in der real eingeschnittenen Oeffnung
half_ell("Mundhoehle", (0.235, 0.15, 0.156), (0, FY + 0.17, MZ_C - 0.004), M["mouth"], "jaw", keep="lower", fill=True)
sblock("Zaehne_oben", (0.36, 0.03, 0.048), (0, FY + 0.018, MZ_C - 0.026), M["teeth"], "head", e=0.45, res=(24, 12))
sblock("Zunge", (0.17, 0.09, 0.06), (0, FY + 0.10, MZ_C - 0.14), M["tongue"], "jaw", e=0.8, res=(20, 12))
merge("CHR_Main_Mouth", origin="Mundhoehle")

# ============================================================ Haare (Varianten siehe hair_variants.py)
import os
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hair_variants.py")).read(), "hair_variants.py", "exec"), globals())


# ============================================================ Hoodie (weiche Huelle, Schultern/Aermel verschmolzen, Falten)
TZ = 1.995


def torso_def(co):
    low = 1.0 - ss(-0.575, -0.15, co.z)
    z = co.z - 0.13 * ss(0.12, 0.5, abs(co.x)) * ss(0.15, 0.575, co.z)     # Schulterlinie faellt nach aussen ab
    return Vector((co.x * (1 - 0.05 * low), co.y * (1 - 0.04 * low), z))


def sleeve_def(co, s=1):
    # nach unten leicht verjuengt und nach aussen
    t = (0.53 - co.z) / 1.06  # 0 oben, 1 unten
    k = 1.0 - 0.14 * t
    z = co.z - 0.10 * ss(0.25, 0.54, co.z) * 0.8
    return Vector((co.x * k + s * 0.09 * t, co.y * k - 0.20 * ss(0.4, 1.0, t), z))


sblock("Torso", (1.0, 0.62, 1.15), (0, 0, TZ), M["hoodie"], "chest", e=0.5, deform=torso_def, res=(56, 32))
for s in (-1, 1):
    sblock(f"Aermel_{s}", (0.37, 0.43, 1.08), (s * 0.655, 0.0, 2.03), M["hoodie"], f"sleeve.{'L' if s < 0 else 'R'}", e=0.62,
           deform=lambda c, s=s: sleeve_def(c, s), res=(40, 28))
    sblock(f"Tasche_{s}", (0.38, 0.11, 0.44), (s * 0.27, -0.30, 1.80), M["hoodie"], "chest", e=0.55, rot=(0, s * 0.30, 0), res=(24, 16))
# Kapuze (abgelegt): Rueckenwulst + Seitenwuelste + Kragenfluegel, die zum Reissverschluss fuehren
sblock("Kapuze_Sack", (1.00, 0.62, 0.72), (0, 0.25, 2.50), M["hoodie"], "chest", e=0.65, res=(32, 20))
for s in (-1, 1):
    sblock(f"Kapuze_Seite_{s}", (0.34, 0.64, 0.46), (s * 0.40, 0.00, 2.52), M["hoodie"], "chest", e=0.7, res=(24, 16))
    sblock(f"Kragen_Fluegel_{s}", (0.34, 0.20, 0.46), (s * 0.25, -0.265, 2.46), M["hoodie"], "chest", e=0.6, rot=(0.15, s * 0.30, s * 0.08), res=(24, 16))


def hoodie_post(co, n):
    x, y, z = co.x, co.y, co.z
    d = 0.003 * mnoise.noise(co * 16)
    ax = abs(x)
    wob = mnoise.noise(Vector((x * 2.5, y * 2.5, z * 1.2)))
    # Bunchen ueber dem Saum
    if ax < 0.6:
        w = ss(1.56, 1.72, z) * (1 - ss(1.86, 2.0, z))
        d += w * 0.016 * (math.sin(z * 36 + 4 * wob) * 0.5 + 0.5)
    # Brustfalten schraeg zu den Armen
    if y < -0.1 and ax < 0.5:
        w = ss(0.12, 0.32, ax) * (1 - ss(0.40, 0.50, ax)) * ss(1.9, 2.15, z) * (1 - ss(2.35, 2.5, z))
        d += w * 0.012 * math.sin((ax * 1.1 + z * 0.9) * 36 + 3 * wob)
    # Aermel: Ellbogen + Handgelenk
    if ax > 0.48 and z < 2.55:
        w = ss(1.82, 1.95, z) * (1 - ss(2.08, 2.2, z))
        d += w * 0.022 * math.sin(z * 46 + 3 * wob)
        w2 = ss(1.62, 1.72, z) * (1 - ss(1.86, 1.96, z))
        d += w2 * 0.016 * math.sin(z * 58 + 2 * wob)
        w3 = ss(2.3, 2.45, z)  # Achselbereich
        d += w3 * 0.01 * math.sin((z + ax) * 40 + wob * 3)
    if z > 2.45:
        d += 0.005 * mnoise.noise(co * 5) + 0.004 * math.sin(z * 30 + 3 * wob)
        # grosse Stofffalten: Zug vom Reissverschluss zu den Schultern, Ellbogenstauchung, weicher Hangdurchhang
    if ax < 0.55 and 1.7 < z < 2.35 and y < 0:
        d += 0.012 * math.sin((ax * 2.2 - z * 1.3) * 9 + 2 * wob) * ss(0.05, 0.2, ax)
    if ax > 0.5 and 1.7 < z < 2.2:
        d += 0.020 * math.sin(z * 19 + 2.5 * wob) * (1 if y < 0 else 0.4)
    # Ellbogen: Staufalten an der Innenseite + Zugfalten, Bauch: weiche Querfalten ueber dem Saum
    if ax > 0.5 and 1.85 < z < 2.15:
        d += 0.022 * math.sin((z * 30) + 3.5 * wob) * (1.4 if y < 0.02 else 0.6) * ss(1.85, 1.95, z) * (1 - ss(2.05, 2.15, z))
    if ax > 0.5 and 1.65 < z < 1.85:
        d += 0.014 * math.sin(z * 52 + 2 * wob)
    if ax < 0.5 and y < 0 and 1.7 < z < 1.95:
        d += 0.016 * math.sin((z * 24 + 2.5 * wob) + ax * 6) * (1 - ss(0.3, 0.5, ax) * 0.5)
    if ax < 0.55 and y < 0 and 1.78 < z < 2.3:                          # Zugfalten von den Taschen zum Reissverschluss
        d += 0.013 * math.sin((z * 1.2 - ax * 2.0) * 20 + 3 * wob) * ss(1.78, 1.9, z) * (1 - ss(2.2, 2.3, z))
    return d * 3.0


SHELL_H = blend_merge("CHR_Main_Hoodie_Stoff", 0.02, post=hoodie_post, smooth=(0.55, 7))

# Rippen (echte Rillen) + Details
sblock("Saum_Rippe", (1.06, 0.68, 0.19), (0, 0, 1.51), M["rib"], "spine", e=0.55, res=(140, 14))
ridges(CUR[-1], 0.010, 46)
for s, sd in ((-1, "L"), (1, "R")):
    ax = s * 0.69
    sblock(f"Bundchen_{sd}", (0.38, 0.45, 0.19), (s * 0.745, -0.19, 1.585), M["rib"], f"forearm.{sd}", e=0.6, res=(120, 14))
    ridges(CUR[-1], 0.010, 30)
    px = ax + s * 0.20
    sblock(f"Wappen_{sd}", (0.03, 0.22, 0.21), (px + s * 0.01, -0.02, 2.30), M["rib"], f"upper_arm.{sd}", e=0.55, res=(20, 14))
    sblock(f"Krone_Basis_{sd}", (0.03, 0.15, 0.04), (px + s * 0.022, -0.02, 2.235), M["gold"], f"upper_arm.{sd}", e=0.5, res=(16, 10))
    for k in range(3):
        sblock(f"Krone_Zacke_{sd}_{k}", (0.03, 0.04, 0.095 if k == 1 else 0.07), (px + s * 0.022, -0.02 + (k - 1) * 0.05, 2.295),
               M["gold"], f"upper_arm.{sd}", e=0.8, res=(16, 10))
# Reissverschluss: Tape + Zaehne + Schieber
sblock("Zipper_Tape_L", (0.045, 0.03, 1.05), (-0.04, -0.315, 2.0), M["rib"], "chest", e=0.5, res=(12, 24))
sblock("Zipper_Tape_R", (0.045, 0.03, 1.05), (0.04, -0.315, 2.0), M["rib"], "chest", e=0.5, res=(12, 24))
for i in range(34):
    zz = 2.5 - i * 0.03
    sblock(f"Zahn_{i}", (0.038 if i % 2 else 0.032, 0.026, 0.017), ((0.012 if i % 2 else -0.012), -0.331, zz), M["metal"], "chest", e=0.6, res=(10, 8))
sblock("Zipper_Schieber", (0.075, 0.034, 0.13), (0, -0.335, 2.42), M["metal"], "chest", e=0.5, res=(16, 12))
sblock("Zipper_Zuglasche", (0.045, 0.02, 0.15), (0, -0.352, 2.30), M["metal"], "chest", e=0.5, res=(14, 12))
sblock("Zipper_Endstopp", (0.075, 0.03, 0.045), (0, -0.333, 1.505), M["metal"], "chest", e=0.5, res=(12, 10))
# Oesen + Kordeln mit natuerlichem Schwung + Metallenden
for s in (-1, 1):
    sblock(f"Oese_{s}", (0.06, 0.03, 0.06), (s * 0.14, -0.328, 2.40), M["metal"], "chest", e=0.9, res=(16, 10))
    curve(f"Kordel_{s}", [(s * 0.14, -0.335, 2.40), (s * 0.18, -0.372, 2.20), (s * 0.115, -0.383, 2.03), (s * 0.165, -0.375, 1.89), (s * 0.14, -0.368, 1.80)],
          0.024, M["cord"], "chest")
    sblock(f"Kordelende_{s}", (0.065, 0.065, 0.10), (s * 0.14, -0.368, 1.77), M["metal"], "chest", e=0.6, res=(14, 10))
# Naehte: auf die Stoffhuelle projiziert (Schulter, Armloch, Aermel, Taschen, Passe, Saum)
for s_, sd in ((-1, "L"), (1, "R")):
    seam(f"Naht_Armloch_{sd}", ring_pts(s_ * 0.53, 0.0, 2.22, 0.30, 0.26, n=10, plane="yz"), M["thread"], "chest", SHELL_H, closed=True)
    seam(f"Naht_Schulter_{sd}", [(s_ * 0.15, 0.02, 2.56), (s_ * 0.34, 0.02, 2.51), (s_ * 0.56, 0.02, 2.40)], M["thread"], "chest", SHELL_H)
    seam(f"Naht_Aermel_{sd}", [(s_ * (0.86 + 0.07 * t), -0.20 * ss(0.4, 1.0, t) + 0.02, 2.50 - 1.06 * t) for t in (0.12, 0.32, 0.52, 0.72, 0.92)],
         M["thread"], "chest", SHELL_H)
    seam(f"Naht_Seite_{sd}", [(s_ * 0.50, 0.04, 1.98), (s_ * 0.50, 0.04, 1.78), (s_ * 0.50, 0.03, 1.60)], M["thread"], "chest", SHELL_H)
    seam(f"Naht_Tasche_{sd}", ring_pts(s_ * 0.27, -0.36, 1.80, 0.19, 0.21, n=10), M["thread"], "chest", SHELL_H, closed=True)
    seam(f"Naht_Passe_{sd}", [(s_ * 0.07, -0.33, 2.30), (s_ * 0.24, -0.34, 2.29), (s_ * 0.46, -0.31, 2.27)], M["thread"], "chest", SHELL_H)
for s_, sd in ((-1, "L"), (1, "R")):
    seam(f"Steppnaht_Tasche_{sd}", ring_pts(s_ * 0.27, -0.36, 1.80, 0.205, 0.225, n=10), M["thread"], "chest", SHELL_H, r=0.0045, off=0.004, closed=True)
    seam(f"Steppnaht_Schulter_{sd}", [(s_ * 0.15, 0.04, 2.55), (s_ * 0.34, 0.04, 2.49), (s_ * 0.56, 0.04, 2.38)], M["thread"], "chest", SHELL_H, r=0.0045, off=0.004)
    seam(f"Naht_Manschette_{sd}", [(s_ * 0.745 + 0.20 * math.cos(a), -0.19 + 0.225 * math.sin(a) - 0.05, 1.70) for a in [2 * math.pi * i / 10 for i in range(10)]],
         M["thread"], "chest", SHELL_H, r=0.0055, off=0.004, closed=True)
seam("Naht_Reissverschluss_L", [(-0.075, -0.33, 2.48), (-0.075, -0.335, 2.0), (-0.075, -0.33, 1.58)], M["thread"], "chest", SHELL_H, r=0.0045, off=0.004)
seam("Naht_Reissverschluss_R", [(0.075, -0.33, 2.48), (0.075, -0.335, 2.0), (0.075, -0.33, 1.58)], M["thread"], "chest", SHELL_H, r=0.0045, off=0.004)
seam("Naht_Kapuze", [(-0.40, -0.22, 2.60), (-0.42, 0.20, 2.78), (-0.2, 0.50, 2.80), (0.2, 0.50, 2.80), (0.42, 0.20, 2.78), (0.40, -0.22, 2.60)], M["thread"], "chest", SHELL_H, r=0.0055, off=0.005)
seam("Naht_Saum", [(-0.48, -0.31, 1.66), (-0.2, -0.335, 1.66), (0.2, -0.335, 1.66), (0.48, -0.31, 1.66)], M["thread"], "chest", SHELL_H)
HOOD = merge("CHR_Main_Hoodie", origin="CHR_Main_Hoodie_Stoff")


# ============================================================ Haende (organisch, Finger + Daumen verschmolzen)
for s, sd in ((-1, "L"), (1, "R")):
    hx = s * 0.75
    sblock(f"Handflaeche_{sd}", (0.38, 0.34, 0.30), (hx, -0.18, 1.38), M["skin"], f"hand.{sd}", e=0.6, res=(32, 20))
    for k in range(4):
        fx = hx + (k - 1.5) * 0.100
        sblock(f"Finger_{sd}_{k}_a", (0.072, 0.17, 0.115), (fx, -0.37, 1.43), M["skin"], f"finger_{k}.{sd}", e=0.8, res=(20, 14))
        pk = k if s < 0 else 3 - k                               # 0 = kleiner Finger ... 3 = Zeigefinger
        lf = (0.135, 0.165, 0.185, 0.172)[pk]
        wf = (0.064, 0.070, 0.074, 0.072)[pk]
        sblock(f"Finger_{sd}_{k}_b", (wf, 0.115, lf), (fx, -0.435, 1.43 - lf / 2 + 0.010), M["skin"], f"finger_{k}.{sd}", e=0.8, res=(20, 14))
        sblock(f"Knoechel_{sd}_{k}", (wf * 1.02, 0.07, 0.06), (fx, -0.385, 1.505 - 0.004 * pk), M["skin"], f"finger_{k}.{sd}", e=0.8, res=(14, 10))
    sblock(f"Daumen_{sd}", (0.14, 0.24, 0.15), (hx - s * 0.20, -0.33, 1.44), M["skin"], f"thumb.{sd}", e=0.85, rot=(0, s * 0.30, 0), res=(20, 14))
    sblock(f"Daumen_Spitze_{sd}", (0.11, 0.16, 0.11), (hx - s * 0.16, -0.46, 1.47), M["skin"], f"thumb.{sd}", e=0.85, rot=(0, s * 0.30, 0), res=(18, 12))
    sblock(f"Handruecken_{sd}", (0.36, 0.22, 0.22), (hx, -0.10, 1.47), M["skin"], f"hand.{sd}", e=0.6, res=(24, 16))
    blend_merge(f"CHR_Main_Hand_{sd}_Haut", 0.0085, smooth=(0.5, 6))
    merge(f"CHR_Main_Hand_{sd}", origin=f"CHR_Main_Hand_{sd}_Haut")

# ============================================================ Hose (Huefte + Beine verschmolzen, Falten)
sblock("Huefte", (1.05, 0.60, 0.36), (0, 0, 1.40), M["denim"], "pelvis", e=0.55, res=(48, 24))
sblock("Bund", (1.07, 0.62, 0.08), (0, 0, 1.53), M["denim"], "pelvis", e=0.5, res=(48, 12))
for s, sd in ((-1, "L"), (1, "R")):
    lx = s * 0.30
    sblock(f"Bein_{sd}", (0.47, 0.54, 1.20), (lx, 0, 0.82), M["denim"], f"leg.{sd}",
           e=0.55, deform=lambda c: Vector((c.x * (1 + 0.07 * ss(0.1, 0.6, -c.z)), c.y * (1 + 0.06 * ss(0.1, 0.6, -c.z)), c.z)), res=(40, 28))
    px = lx + s * 0.268
    sblock(f"Cargo_{sd}", (0.13, 0.38, 0.42), (px, -0.02, 0.95), M["denim"], f"leg.{sd}", e=0.55, res=(24, 16))
    sblock(f"Cargo_Klappe_{sd}", (0.15, 0.39, 0.13), (px + s * 0.008, -0.02, 1.15), M["denim"], f"leg.{sd}", e=0.55, res=(24, 12))


def pants_post(co, n):
    x, y, z = co.x, co.y, co.z
    d = 0.003 * mnoise.noise(co * 18)
    wob = mnoise.noise(Vector((x * 2, y * 2, z * 1.5)))
    w = ss(0.42, 0.55, z) * (1 - ss(0.75, 0.92, z))                     # Stauchung ueber dem Saum
    d += w * 0.040 * (math.sin(z * 46 + 3 * wob) * 0.5 + 0.5)
    w = ss(0.82, 0.95, z) * (1 - ss(1.1, 1.22, z))                      # Knie
    d += w * 0.014 * math.sin(z * 44 + 2 * wob) * (1 if n.y < 0 else 0.4)
    w = ss(1.12, 1.3, z) * (1 - ss(1.5, 1.62, z))                       # Schritt/Hueftfalten
    d += w * 0.011 * math.sin((abs(x) * 1.0 + z * 0.8) * 34 + 3 * wob)
    return d


SHELL_P = blend_merge("CHR_Main_Pants_Stoff", 0.02, post=pants_post, smooth=(0.55, 7))
# Nahtfaden
for s in (-1, 1):
    bn_ = "leg.L" if s < 0 else "leg.R"
    seam(f"Naht_Cargo_{s}", [(s * 0.59, -0.2, 1.17), (s * 0.59, 0.0, 1.17), (s * 0.59, 0.15, 1.17)], M["seam"], bn_, SHELL_P, r=0.0055, off=0.004)
    seam(f"Naht_Aussen_{s}", [(s * 0.56, 0.0, 1.28), (s * 0.57, 0.0, 0.85), (s * 0.56, 0.0, 0.32)], M["seam"], bn_, SHELL_P, r=0.0055, off=0.004)
    seam(f"Naht_Saum_{s}", ring_pts(s * 0.30, 0.0, 0.31, 0.26, 0.29, n=12, plane="xy"), M["seam"], bn_, SHELL_P, r=0.0055, off=0.004, closed=True)
    seam(f"Naht_Tasche_{s}", [(s * 0.44, -0.28, 1.52), (s * 0.40, -0.31, 1.38), (s * 0.28, -0.325, 1.29), (s * 0.14, -0.32, 1.32)], M["seam"], "pelvis", SHELL_P, r=0.006, off=0.004)
    seam(f"Naht_Tasche2_{s}", [(s * 0.435, -0.28, 1.50), (s * 0.395, -0.31, 1.37), (s * 0.275, -0.325, 1.275), (s * 0.135, -0.32, 1.305)], M["seam"], "pelvis", SHELL_P, r=0.0035, off=0.004)
    for px_, pz_ in ((s * 0.44, 1.50), (s * 0.14, 1.32), (s * 0.59, 1.17)):                                    # Nieten
        seam(f"Niete_{s}_{pz_}", [(px_, -0.30 if abs(px_) < 0.5 else -0.1, pz_), (px_ + 0.002, -0.30 if abs(px_) < 0.5 else -0.1, pz_)], M["metal"], "pelvis", SHELL_P, r=0.013, off=0.006)
    seam(f"Bundschlaufe_{s}_a", [(s * 0.20, -0.31, 1.59), (s * 0.20, -0.325, 1.53), (s * 0.20, -0.31, 1.48)], M["denim"], "pelvis", SHELL_P, r=0.016, off=0.008)
    seam(f"Bundschlaufe_{s}_b", [(s * 0.47, -0.27, 1.59), (s * 0.47, -0.29, 1.53), (s * 0.47, -0.27, 1.48)], M["denim"], "pelvis", SHELL_P, r=0.016, off=0.008)
seam("Hose_Hosenschlitz", [(0, -0.31, 1.50), (0, -0.325, 1.38), (0.05, -0.32, 1.30), (0.10, -0.305, 1.25)], M["seam"], "pelvis", SHELL_P, r=0.005, off=0.004)
seam("Hose_Knopf", [(0, -0.325, 1.505), (0.002, -0.325, 1.505)], M["metal"], "pelvis", SHELL_P, r=0.022, off=0.007)
for s in (-1, 1):
    ell(f"Cargo_Knopf_{s}", (0.03, 0.03, 0.03), (s * (0.30 + 0.268 + 0.07), -0.02, 1.13), M["metal"], "leg.L" if s < 0 else "leg.R", seg=12, rings=8)
merge("CHR_Main_Pants", origin="CHR_Main_Pants_Stoff")

# ============================================================ Schuhe (organisches Obermaterial + Sohle)
for s, sd in ((-1, "L"), (1, "R")):
    fx = s * 0.30
    sblock(f"Schuh_Ober_{sd}", (0.57, 1.08, 0.30), (fx, -0.18, 0.24), M["shoe"], f"foot.{sd}", e=0.6, res=(36, 22))
    sblock(f"Schuh_Kappe_{sd}", (0.55, 0.50, 0.32), (fx, -0.60, 0.21), M["shoe"], f"foot.{sd}", e=0.85, res=(32, 20))
    sblock(f"Schuh_Kragen_{sd}", (0.60, 0.36, 0.15), (fx, 0.19, 0.38), M["shoe"], f"foot.{sd}", e=0.65, res=(28, 16))
    sblock(f"Schuh_Ferse_{sd}", (0.56, 0.30, 0.30), (fx, 0.30, 0.25), M["shoe"], f"foot.{sd}", e=0.7, res=(24, 16))
    sblock(f"Schuh_Zunge_{sd}", (0.34, 0.14, 0.34), (fx, -0.24, 0.43), M["shoe"], f"foot.{sd}", e=0.6, rot=(-0.5, 0, 0), res=(20, 14))
    SHELL_S = blend_merge(f"CHR_Main_Shoe_{sd}_Ober", 0.013, smooth=(0.5, 6))
    sblock(f"Schuh_Zuglasche_{sd}", (0.13, 0.07, 0.17), (fx, 0.50, 0.40), M["shoe"], f"foot.{sd}", e=0.7, res=(16, 12))
    sblock(f"Sohle_Zwischen_{sd}", (0.60, 1.17, 0.062), (fx, -0.20, 0.155), M["rubber_w"], f"foot.{sd}", e=0.4, res=(40, 12))
    sblock(f"Schuh_Gummikappe_{sd}", (0.54, 0.22, 0.16), (fx, -0.72, 0.15), M["rubber_w"], f"foot.{sd}", e=0.7, res=(28, 16))
    sblock(f"Sohle_{sd}", (0.62, 1.20, 0.13), (fx, -0.20, 0.065), M["sole"], f"foot.{sd}", e=0.38, res=(100, 16))
    ridges(CUR[-1], 0.0045, 72, axis_scale=(1.0, 0.52))                            # Sohlenrillen (Profilkante)
    for k in range(3):                                                             # gekreuzte Schnuerung
        y0, y1 = -0.30 - k * 0.09, -0.30 - (k + 1) * 0.09
        z0, z1 = 0.44 - k * 0.028, 0.44 - (k + 1) * 0.028
        curve(f"Kreuz_{sd}_{k}_a", [(fx - 0.17, y0, z0 - 0.02), (fx, (y0 + y1) / 2 + 0.01, (z0 + z1) / 2 + 0.014), (fx + 0.17, y1, z1 - 0.02)], 0.016, M["cord"], f"foot.{sd}")
        curve(f"Kreuz_{sd}_{k}_b", [(fx + 0.17, y0, z0 - 0.02), (fx, (y0 + y1) / 2 + 0.01, (z0 + z1) / 2 + 0.014), (fx - 0.17, y1, z1 - 0.02)], 0.016, M["cord"], f"foot.{sd}")
    for sx_ in (-1, 1):
        seam(f"Panel_Seite_{sd}_{sx_}", [(fx + sx_ * 0.30, -0.50, 0.19), (fx + sx_ * 0.31, -0.22, 0.28), (fx + sx_ * 0.31, 0.12, 0.31), (fx + sx_ * 0.285, 0.34, 0.25)], M["shoe2"], f"foot.{sd}", SHELL_S, r=0.05, off=0.007)
        seam(f"Panel_Schnuerband_{sd}_{sx_}", [(fx + sx_ * 0.20, -0.58, 0.30), (fx + sx_ * 0.205, -0.32, 0.43), (fx + sx_ * 0.20, -0.04, 0.47)], M["shoe2"], f"foot.{sd}", SHELL_S, r=0.03, off=0.008)
    seam(f"Panel_Ferse_{sd}", [(fx - 0.255, 0.36, 0.23), (fx, 0.485, 0.31), (fx + 0.255, 0.36, 0.23)], M["shoe2"], f"foot.{sd}", SHELL_S, r=0.055, off=0.007)
    seam(f"Panel_Kappe_{sd}", [(fx - 0.27, -0.45, 0.17), (fx, -0.63, 0.29), (fx + 0.27, -0.45, 0.17)], M["shoe2"], f"foot.{sd}", SHELL_S, r=0.03, off=0.007)
    seam(f"Naht_Sohle_{sd}", ring_pts(fx, -0.20, 0.16, 0.285, 0.56, n=14, plane="xy"), M["stitch_shoe"], f"foot.{sd}", SHELL_S, r=0.0055, off=0.004, closed=True)
    seam(f"Naht_Ferse_{sd}", [(fx - 0.25, 0.34, 0.20), (fx, 0.47, 0.30), (fx + 0.25, 0.34, 0.20)], M["stitch_shoe"], f"foot.{sd}", SHELL_S, r=0.0055, off=0.004)
    for k in range(4):
        zy = 0.44 - k * 0.028
        curve(f"Senkel_{sd}_{k}", [(fx - 0.17, -0.30 - k * 0.09, zy - 0.03), (fx, -0.28 - k * 0.09, zy + 0.01), (fx + 0.17, -0.30 - k * 0.09, zy - 0.03)],
              0.024, M["cord"], f"foot.{sd}")
        for ss_ in (-1, 1):
            sblock(f"Oese_{sd}_{k}_{ss_}", (0.045, 0.03, 0.03), (fx + ss_ * 0.19, -0.30 - k * 0.09, zy - 0.04), M["metal"], f"foot.{sd}", e=0.9, res=(10, 8))
    seam(f"Naht_Kappe_{sd}", [(fx - 0.26, -0.48, 0.20), (fx - 0.12, -0.60, 0.34), (fx + 0.12, -0.60, 0.34), (fx + 0.26, -0.48, 0.20)], M["stitch_shoe"], f"foot.{sd}", SHELL_S, r=0.006, off=0.004)
    for sx_ in (-1, 1):
        seam(f"Naht_Seite_{sd}_{sx_}", [(fx + sx_ * 0.30, -0.40, 0.17), (fx + sx_ * 0.31, -0.05, 0.27), (fx + sx_ * 0.30, 0.30, 0.22)], M["stitch_shoe"], f"foot.{sd}", SHELL_S, r=0.006, off=0.004)
    sblock(f"Schleife_{sd}", (0.22, 0.07, 0.06), (fx, -0.62, 0.40), M["cord"], f"foot.{sd}", e=0.7, res=(14, 10))
    merge(f"CHR_Main_Shoe_{sd}", origin=f"CHR_Main_Shoe_{sd}_Ober")

# ============================================================ Rucksack (weich gepolstert)
sblock("Hauptfach", (0.88, 0.44, 1.12), (0, 0.55, 2.0), M["nylon"], "chest", e=0.45, res=(40, 26))
sblock("Frontfach", (0.70, 0.16, 0.55), (0, 0.80, 1.72), M["nylon"], "chest", e=0.5, res=(28, 18))
sblock("Klappe", (0.82, 0.17, 0.34), (0, 0.79, 2.28), M["nylon"], "chest", e=0.5, res=(28, 16))
sblock("Griff", (0.28, 0.06, 0.06), (0, 0.55, 2.60), M["nylon"], "chest", e=0.8, res=(16, 10))
for s in (-1, 1):
    sblock(f"Seitentasche_{s}", (0.17, 0.32, 0.55), (s * 0.52, 0.57, 1.68), M["nylon"], "chest", e=0.55, res=(24, 16))
    sblock(f"Gurt_vorn_{s}", (0.10, 0.035, 0.92), (s * 0.33, -0.326, 2.12), M["nylon"], "chest", e=0.4, res=(12, 24))
    sblock(f"Gurt_Schulter_{s}", (0.10, 0.68, 0.075), (s * 0.33, 0.0, 2.61), M["nylon"], "chest", e=0.5, res=(12, 24))
    sblock(f"Gurt_hinten_{s}", (0.10, 0.035, 0.7), (s * 0.33, 0.34, 2.2), M["nylon"], "chest", e=0.4, res=(12, 20))
sblock("Bag_Boden", (0.88, 0.47, 0.09), (0, 0.55, 1.46), M["nylon"], "chest", e=0.45, res=(28, 12))
sblock("Bag_Deckel", (0.90, 0.47, 0.11), (0, 0.55, 2.55), M["nylon"], "chest", e=0.45, res=(28, 12))
for s in (-1, 1):
    sblock(f"Gurt_Polster_{s}", (0.14, 0.05, 0.64), (s * 0.33, -0.338, 2.30), M["nylon"], "chest", e=0.45, res=(12, 20))
SHELL_B = blend_merge("CHR_Main_Backpack_Stoff", 0.02, smooth=(0.5, 5))
seam("Bag_Naht_Klappe", [(-0.38, 1.0, 2.14), (0, 1.0, 2.11), (0.38, 1.0, 2.14), (0.40, 1.0, 2.28), (0.38, 1.0, 2.43), (0, 1.0, 2.45), (-0.38, 1.0, 2.43), (-0.40, 1.0, 2.28)],
     M["stitch_bag"], "chest", SHELL_B, r=0.005, off=0.004, closed=True)
seam("Bag_Naht_Frontfach", [(-0.31, 1.0, 1.52), (0, 1.0, 1.48), (0.31, 1.0, 1.52), (0.33, 1.0, 1.74), (0.31, 1.0, 1.96), (0, 1.0, 1.99), (-0.31, 1.0, 1.96), (-0.33, 1.0, 1.74)],
     M["stitch_bag"], "chest", SHELL_B, r=0.005, off=0.004, closed=True)
for zz_ in (1.60, 1.68, 1.76):                                          # Befestigungsschlaufen (Gurtband) auf dem Frontfach
    seam(f"Bag_Schlaufe_{zz_}", [(-0.25, 1.0, zz_), (0, 1.0, zz_ + 0.004), (0.25, 1.0, zz_)], M["nylon"], "chest", SHELL_B, r=0.014, off=0.008)
seam("Bag_Reissverschluss", [(-0.28, 1.0, 1.90), (0, 1.0, 1.91), (0.28, 1.0, 1.90)], M["metal"], "chest", SHELL_B, r=0.007, off=0.003)
seam("Bag_Reissverschluss_Haupt", [(-0.40, 0.72, 2.52), (-0.2, 0.9, 2.50), (0.2, 0.9, 2.50), (0.40, 0.72, 2.52)], M["metal"], "chest", SHELL_B, r=0.007, off=0.003)
for s_ in (-1, 1):
    seam(f"Bag_Naht_Seitentasche_{s_}", [(s_ * 0.66, 0.44, 1.50), (s_ * 0.66, 0.57, 1.44), (s_ * 0.66, 0.70, 1.50), (s_ * 0.66, 0.72, 1.68), (s_ * 0.66, 0.70, 1.88), (s_ * 0.66, 0.57, 1.93), (s_ * 0.66, 0.44, 1.88), (s_ * 0.66, 0.42, 1.68)],
         M["stitch_bag"], "chest", SHELL_B, r=0.005, off=0.004, closed=True)
    for dx in (-0.032, 0.032):
        seam(f"Bag_Naht_Gurtschulter_{s_}_{dx}", [(s_ * 0.33 + dx, -0.28, 2.66), (s_ * 0.33 + dx, 0.0, 2.67), (s_ * 0.33 + dx, 0.28, 2.66)], M["stitch_bag"], "chest", SHELL_B, r=0.004, off=0.003)
        seam(f"Bag_Naht_Gurtvorn_{s_}_{dx}", [(s_ * 0.33 + dx, -0.38, 2.50), (s_ * 0.33 + dx, -0.38, 2.12), (s_ * 0.33 + dx, -0.38, 1.76)], M["stitch_bag"], "chest", SHELL_B, r=0.004, off=0.003)
for s in (-1, 1):
    sblock(f"Schnalle_{s}", (0.11, 0.05, 0.14), (s * 0.2, 0.885, 2.14), M["metal"], "chest", e=0.5, res=(16, 12))
    sblock(f"Gurt_Schnalle_{s}", (0.12, 0.05, 0.09), (s * 0.33, -0.348, 1.72), M["metal"], "chest", e=0.5, res=(16, 12))
sblock("Bag_Zuglasche_Front", (0.03, 0.025, 0.08), (0.27, 0.905, 1.86), M["metal"], "chest", e=0.6, res=(10, 8))
sblock("Bag_Zuglasche_Haupt", (0.03, 0.025, 0.07), (0.17, 0.915, 2.46), M["metal"], "chest", e=0.6, res=(10, 8))
for s_ in (-1, 1):
    sblock(f"Bag_Klappenband_{s_}", (0.085, 0.028, 0.34), (s_ * 0.2, 0.893, 2.00), M["nylon"], "chest", e=0.4, res=(12, 16))
    sblock(f"Bag_Klappenband_Ende_{s_}", (0.085, 0.03, 0.05), (s_ * 0.2, 0.895, 1.83), M["metal"], "chest", e=0.5, res=(12, 8))
    sblock(f"Bag_Kompressionsband_{s_}", (0.03, 0.40, 0.055), (s_ * 0.614, 0.57, 1.82), M["nylon"], "chest", e=0.4, res=(10, 20))
    sblock(f"Bag_Kompressionsschnalle_{s_}", (0.04, 0.075, 0.07), (s_ * 0.628, 0.46, 1.82), M["metal"], "chest", e=0.5, res=(10, 10))
    sblock(f"Gurt_Versteller_{s_}", (0.12, 0.045, 0.06), (s_ * 0.33, -0.352, 2.30), M["metal"], "chest", e=0.5, res=(12, 10))
merge("CHR_Main_Backpack", origin="CHR_Main_Backpack_Stoff")

# ============================================================ Speichern
bpy.context.scene.unit_settings.system = "METRIC"
bpy.ops.object.select_all(action="DESELECT")
print("OBJECTS", len(COL.objects), "FACES", sum(len(o.data.polygons) for o in COL.objects))
for o in sorted(COL.objects, key=lambda x: x.name):
    print("  ", o.name, len(o.data.vertices), [g.name for g in o.vertex_groups][:6])
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT)
