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


def mat(name, rgb, rough=0.5, bump=None, **inp):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*lin(rgb), 1)
    b.inputs["Roughness"].default_value = rough
    for k, v in inp.items():
        b.inputs[k.replace("_", " ")].default_value = v
    if bump:
        bump_for(nt, b, *bump)
    return m


M = {}
M["skin"] = mat("MAT_Skin", (0.93, 0.63, 0.45), 0.5, Subsurface_Weight=0.15)
M["skin"].node_tree.nodes["Principled BSDF"].inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
M["freckle"] = mat("MAT_Freckles", (0.74, 0.38, 0.22), 0.6)
M["hoodie"] = mat("MAT_Hoodie_Red", (0.42, 0.008, 0.02), 0.72, bump=("noise", 40, 0.35, 0.02), Sheen_Weight=0.05)
M["rib"] = mat("MAT_Hoodie_Rib", (0.26, 0.006, 0.018), 0.85, bump=("weave", 90, 0.4, 0.02))
M["cord"] = mat("MAT_Hoodie_Cords", (0.95, 0.95, 0.93), 0.8, bump=("noise", 120, 0.3, 0.01))
M["denim"] = mat("MAT_Denim", (0.07, 0.12, 0.26), 0.8, bump=("weave", 110, 0.35, 0.015))
M["seam"] = mat("MAT_Denim_Seam", (0.05, 0.08, 0.18), 0.85)
M["shoe"] = mat("MAT_Sneakers", (0.92, 0.92, 0.94), 0.5)
M["sole"] = mat("MAT_Sneaker_Sole", (0.72, 0.72, 0.76), 0.6)
M["nylon"] = mat("MAT_Backpack", (0.05, 0.05, 0.06), 0.7, bump=("weave", 130, 0.3, 0.012))
M["metal"] = mat("MAT_Details", (0.75, 0.74, 0.7), 0.4, Metallic=0.8)
M["gold"] = mat("MAT_Logo_Gold", (0.9, 0.62, 0.12), 0.5, Metallic=0.35)
M["brow"] = mat("MAT_Eyebrows", (0.16, 0.055, 0.025), 0.55)
M["mouth"] = mat("MAT_Mouth", (0.17, 0.02, 0.03), 0.5)
M["teeth"] = mat("MAT_Teeth", (0.95, 0.94, 0.9), 0.35)
M["tongue"] = mat("MAT_Tongue", (0.85, 0.28, 0.32), 0.5)
M["lash"] = mat("MAT_Lashline", (0.05, 0.03, 0.02), 0.5)
M["sclera"] = mat("MAT_Eyes", (0.97, 0.97, 0.98), 0.1, Coat_Weight=1.0)
M["pupil"] = mat("MAT_Pupils", (0.01, 0.01, 0.01), 0.1, Coat_Weight=1.0)

m, nt, hb = new_mat("MAT_Hair")
hb.inputs["Roughness"].default_value = 0.55
hb.inputs["Specular IOR Level"].default_value = 0.4
tc = nt.nodes.new("ShaderNodeTexCoord")
no = nt.nodes.new("ShaderNodeTexNoise")
no.inputs["Scale"].default_value = 2.2
no.inputs["Detail"].default_value = 3
nt.links.new(tc.outputs["Object"], no.inputs["Vector"])
cr = nt.nodes.new("ShaderNodeValToRGB")
cr.color_ramp.elements[0].color = (*lin((0.10, 0.032, 0.012)), 1)
cr.color_ramp.elements[1].color = (*lin((0.36, 0.13, 0.05)), 1)
nt.links.new(no.outputs["Fac"], cr.inputs["Fac"])
nt.links.new(cr.outputs["Color"], hb.inputs["Base Color"])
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
    name, mw, bone = o.name, o.matrix_world.copy(), o.get("bone", "root")
    bpy.data.objects.remove(o)
    n = bpy.data.objects.new(name, me)
    n.matrix_world = mw
    COL.objects.link(n)
    vg = n.vertex_groups.new(name=bone)
    vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    n["bone"] = bone
    return n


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


# ============================================================ Layout (Einheiten)
HZ = 3.17            # Kopfmitte
HW, HD, HH = 1.05, 0.95, 1.0
FY = -HD / 2         # Gesichtsebene y=-0.475
F = 1.85             # Skalierung der (frueher kleineren) Gesichtsdetails
XF = 1.75


def P(x, y, z):  # alte Gesichtskoordinaten -> neue
    return (x * XF, FY + (y + 0.25) * F, HZ + z * F)


def A(x, y, z):
    return (x * F, y * F, z * F)


# ============================================================ Kopf
rbox("Kopf", (HW, HD, HH), (0, 0, HZ), M["skin"], "head", bevel=0.2, seg=7)
for s in (-1, 1):
    rbox(f"Ohr_{s}", (0.07, 0.13, 0.2), (s * (HW / 2 + 0.01), 0.04, HZ - 0.04), M["skin"], "head", bevel=0.03)
ell("Nase", A(0.029, 0.028, 0.028), P(0, -0.258, -0.04), M["skin"], "head")
rng = random.Random(11)
n_fr = 0
while n_fr < 52:
    if n_fr < 40:
        s = rng.choice((-1, 1))
        x, z = s * rng.uniform(0.14, 0.235), rng.uniform(-0.125, -0.085)
        if abs(x) < 0.15 and z > -0.09:
            continue
    else:
        x, z = rng.uniform(-0.028, 0.028), rng.uniform(-0.055, -0.012)
    ell(f"Sommersprosse_{n_fr}", A(0.0042, 0.002, 0.0038), P(x, -0.2505, z), M["freckle"], "head", seg=8, rings=6)
    n_fr += 1
HEAD = merge("CHR_Main_Head")

# Augen, Lider, Brauen (je Seite getrennt animierbar)
EYE = {}
for s, sd in ((-1, "L"), (1, "R")):
    ex, ey, ez = P(s * 0.133, -0.232, 0.01)
    ell(f"Augapfel_{sd}", A(0.088, 0.045, 0.10), (ex, ey, ez), M["sclera"], f"eye.{sd}")
    ell(f"Iris_{sd}", A(0.060, 0.014, 0.072), (ex + s * 0.011, P(0, -0.272, 0)[1], ez - 0.007), M["iris"], f"eye.{sd}")
    ell(f"Pupille_{sd}", A(0.03, 0.010, 0.037), (ex + s * 0.011, P(0, -0.2815, 0)[1], ez - 0.007), M["pupil"], f"eye.{sd}")
    ell(f"Glanz1_{sd}", A(0.016, 0.006, 0.019), (ex + s * 0.048, P(0, -0.288, 0)[1], ez + 0.055), M["spec"], f"eye.{sd}")
    ell(f"Glanz2_{sd}", A(0.008, 0.004, 0.009), (ex - s * 0.026, P(0, -0.286, 0)[1], ez - 0.048), M["spec"], f"eye.{sd}")
    EYE[sd] = merge(f"CHR_Main_Eye_{sd}", origin=f"Augapfel_{sd}")

    half_ell(f"Lid_{sd}", A(0.094, 0.050, 0.106), (ex, ey, ez), M["skin"], f"lid_upper.{sd}", rot=(math.radians(-78), 0, 0))
    curve(f"Lidlinie_{sd}", [(ex - 0.172, ey - 0.055, ez + 0.02), (ex, ey - 0.085, ez + 0.187), (ex + 0.172, ey - 0.055, ez + 0.02)],
          0.014, M["lash"], f"lid_upper.{sd}")
    merge(f"CHR_Main_Lid_Upper_{sd}", origin=f"Lid_{sd}")
    half_ell(f"LidU_{sd}", A(0.094, 0.050, 0.106), (ex, ey, ez), M["skin"], f"lid_lower.{sd}", keep="lower", rot=(math.radians(78), 0, 0))
    merge(f"CHR_Main_Lid_Lower_{sd}")

    bx, by, bz = P(s * 0.138, -0.262, 0.155 + (0.02 if s > 0 else 0))
    rbox(f"Braue_{sd}", A(0.155, 0.036, 0.038), (bx, by, bz), M["brow"], f"brow.{sd}", bevel=0.026,
         rot=(0, s * (-0.22 if s > 0 else -0.12), 0))
    merge(f"CHR_Main_Brow_{sd}")

# Mund (eigenes Mesh: Hoehle, Zaehne, Zunge, Lippenlinie -> Shape Keys)
MZ = HZ - 0.115 * F
mx, my, mz = P(0, -0.234, -0.115 + 0.03)
half_ell("Mundhoehle", A(0.135, 0.045, 0.09), (0, my, mz), M["mouth"], "jaw", keep="lower", fill=True)
rbox("Zaehne_oben", A(0.22, 0.012, 0.032), P(0, -0.276, -0.115 + 0.016), M["teeth"], "head", bevel=0.01, seg=2)
ell("Zunge", A(0.06, 0.012, 0.03), P(0, -0.268, -0.115 - 0.05), M["tongue"], "jaw")
curve("Lippenlinie", [P(-0.134, -0.262, -0.085), P(-0.06, -0.276, -0.17), P(0.06, -0.276, -0.17), P(0.134, -0.262, -0.085)],
      0.011, M["mouth"], "jaw")
merge("CHR_Main_Mouth", origin="Mundhoehle")

# ============================================================ Haare
hrng = random.Random(7)
HC = Vector((0, 0.04, HZ + 0.30))
# Grundvolumen (Halbellipsoide) unter den Haarbueschen
half_ell("Haar_Basis_Oben", (0.58, 0.52, 0.30), HC, M["hair"], "head")
ell("Haar_Basis_Hinten", (0.57, 0.36, 0.55), (0, 0.27, HZ + 0.0), M["hair"], "head")
for s in (-1, 1):
    ell(f"Haar_Basis_Seite_{s}", (0.14, 0.34, 0.26), (s * 0.52, 0.06, HZ + 0.30), M["hair"], "head")

taper_cu = bpy.data.curves.new("taper", "CURVE")
sp = taper_cu.splines.new("POLY")
sp.points.add(3)
for p, c in zip(sp.points, [(0, 0.9, 0, 1), (0.25, 1.0, 0, 1), (0.7, 0.62, 0, 1), (1, 0.05, 0, 1)]):
    p.co = c
taper = bpy.data.objects.new("taper", taper_cu)
bpy.context.scene.collection.objects.link(taper)
SI = [0]


def tuft(root, direction, length, radius, bend):
    d = direction.normalized()
    side = d.cross(Vector((0, 0, 1)))
    if side.length < 1e-3:
        side = Vector((1, 0, 0))
    side.normalize()
    curl = hrng.uniform(-1, 1) * length * 0.22
    pts = [root - d * 0.10,
           root + d * length * 0.38 + side * curl,
           root + d * length * 0.75 - side * curl * 0.5 + bend * 0.5,
           root + d * length + bend]
    cu = bpy.data.curves.new("ht", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 4
    cu.taper_object = taper
    cu.use_fill_caps = True
    spl = cu.splines.new("BEZIER")
    spl.bezier_points.add(3)
    for bp, p in zip(spl.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    SI[0] += 1
    o = bpy.data.objects.new(f"ht{SI[0]}", cu)
    bpy.context.scene.collection.objects.link(o)
    finish(o, M["hair"], "head", smooth=False)


def surf(t, ph, c=HC, ax=(0.58, 0.52, 0.30)):
    n = Vector((math.sin(t) * math.cos(ph), math.sin(t) * math.sin(ph), math.cos(t)))
    return n, c + Vector((ax[0] * n.x, ax[1] * n.y, ax[2] * n.z))


# Bueschel mit gemeinsamer Fliessrichtung: oben nach aussen/hinten gekaemmt, Spitzen leicht nach rechts gedreht
for size, cnt, (r0, r1), (l0, l1) in (("gross", 24, (0.12, 0.15), (0.38, 0.55)),
                                      ("mittel", 44, (0.09, 0.12), (0.30, 0.45)),
                                      ("klein", 26, (0.065, 0.09), (0.2, 0.32))):
    for _ in range(cnt):
        t = hrng.uniform(0.05, 1.3)
        ph = hrng.uniform(0, 2 * math.pi)
        n, root = surf(t, ph)
        if n.y < -0.2 and t > 0.85:
            continue
        flow = Vector((0.55 * (1 if root.x > 0 else -1) * min(1.0, abs(root.x) * 2.5 + 0.2), -0.35 + 0.5 * n.y, 0.25))
        out = n * 0.9 + flow + Vector((hrng.uniform(-.25, .25), hrng.uniform(-.25, .25), hrng.uniform(-.05, .2)))
        out.z = min(out.z, 0.55 * out.length)
        bend = Vector((flow.x * 0.12, flow.y * 0.1, -0.05)) + Vector((hrng.uniform(-.05, .05), hrng.uniform(-.05, .05), 0))
        tuft(root, out, hrng.uniform(l0, l1), hrng.uniform(r0, r1), bend)
# Pony: nach vorn/oben/seitlich gekaemmte Spitzen ueber der Stirn
for i in range(12):
    x = -0.50 + i * (1.0 / 11)
    root = Vector((x, FY - 0.0, HZ + 0.37))
    out = Vector((x * 1.4 + hrng.uniform(-.2, .2), -0.7, 0.3 + hrng.uniform(0, .25)))
    tuft(root, out, hrng.uniform(0.2, 0.32), hrng.uniform(0.085, 0.11), Vector((x * 0.3, -0.04, 0.05)))
# Hinterkopf / Nacken (gelockte Masse)
for _ in range(34):
    root = Vector((hrng.uniform(-0.52, 0.52), hrng.uniform(0.3, 0.6), HZ + hrng.uniform(-0.35, 0.35)))
    tuft(root, Vector((hrng.uniform(-.5, .5), 1.0, hrng.uniform(-.5, .3))), hrng.uniform(0.18, 0.3),
         hrng.uniform(0.085, 0.115), Vector((0, 0.04, -0.1)))
# Seiten ueber den Ohren
for _ in range(20):
    s = hrng.choice((-1, 1))
    root = Vector((s * 0.54, hrng.uniform(-0.15, 0.35), HZ + hrng.uniform(0.0, 0.4)))
    tuft(root, Vector((s * 1.0, hrng.uniform(-.3, .4), hrng.uniform(0.0, .7))), hrng.uniform(0.16, 0.28),
         hrng.uniform(0.08, 0.105), Vector((s * 0.06, 0.02, -0.1)))
HAIR = merge("CHR_Main_Hair", origin="Haar_Basis_Oben")
bpy.data.objects.remove(taper)

# ============================================================ Koerper
TZ = 1.995
rbox("Torso_Hoodie", (1.0, 0.62, 1.15), (0, 0, TZ), M["hoodie"], "chest", bevel=0.14, seg=5)
rbox("Saum_Rippe", (1.04, 0.66, 0.17), (0, 0, 1.505), M["rib"], "spine", bevel=0.05)
rbox("Hals", (0.34, 0.34, 0.30), (0, 0, 2.68), M["skin"], "neck", bevel=0.06)
rbox("Kapuze_hinten", (0.80, 0.38, 0.50), (0, 0.25, 2.62), M["hoodie"], "chest", bevel=0.14, seg=5)
rbox("Kapuze_seite_L", (0.18, 0.50, 0.40), (-0.36, 0.0, 2.62), M["hoodie"], "chest", bevel=0.07)
rbox("Kapuze_seite_R", (0.18, 0.50, 0.40), (0.36, 0.0, 2.62), M["hoodie"], "chest", bevel=0.07)
for s in (-1, 1):
    rbox(f"Kapuze_vorn_{s}", (0.32, 0.16, 0.40), (s * 0.22, -0.265, 2.60), M["hoodie"], "chest", bevel=0.06,
         rot=(0.12, 0, s * -0.25))
rbox("Zipper_Band", (0.04, 0.02, 1.05), (0, -0.315, 2.0), M["metal"], "chest", bevel=0.008, seg=2)
rbox("Zipper_Schieber", (0.08, 0.03, 0.13), (0, -0.325, 2.42), M["metal"], "chest", bevel=0.015, seg=2)
rbox("Naht_Mitte_L", (0.014, 0.014, 1.05), (-0.035, -0.312, 2.0), M["rib"], "chest", bevel=0.004, seg=1)
rbox("Naht_Mitte_R", (0.014, 0.014, 1.05), (0.035, -0.312, 2.0), M["rib"], "chest", bevel=0.004, seg=1)
for s in (-1, 1):
    rbox(f"Tasche_{s}", (0.34, 0.05, 0.38), (s * 0.28, -0.33, 1.80), M["hoodie"], "chest", bevel=0.02, rot=(0, s * 0.32, 0))
    rbox(f"Tasche_Naht_{s}", (0.37, 0.016, 0.03), (s * 0.275, -0.36, 1.985), M["rib"], "chest", bevel=0.006, seg=1,
         rot=(0, s * 0.32, 0))
    ell(f"Oese_{s}", (0.03, 0.014, 0.03), (s * 0.14, -0.33, 2.40), M["metal"], "chest", seg=12, rings=8)
    curve(f"Kordel_{s}", [(s * 0.14, -0.335, 2.40), (s * 0.165, -0.365, 2.16), (s * 0.125, -0.36, 1.97), (s * 0.15, -0.355, 1.84)],
          0.022, M["cord"], "chest")
    cyl(f"Kordelende_{s}", 0.032, 0.09, (s * 0.15, -0.355, 1.80), M["metal"], "chest", rot=(0.05, 0, 0), verts=12)
TORSO = merge("CHR_Main_Hoodie", origin="Torso_Hoodie")

for s, sd in ((-1, "L"), (1, "R")):
    ax = s * 0.69
    rbox(f"Aermel_{sd}", (0.38, 0.44, 1.06), (ax, 0.0, 2.04), M["hoodie"], f"sleeve.{sd}", bevel=0.11, seg=5, cuts=7)
    rbox(f"Bundchen_{sd}", (0.41, 0.47, 0.17), (ax, 0.0, 1.595), M["rib"], f"forearm.{sd}", bevel=0.05)
    px = ax + s * 0.195
    rbox(f"Wappen_{sd}", (0.02, 0.21, 0.20), (px, -0.02, 2.30), M["rib"], f"upper_arm.{sd}", bevel=0.01, seg=2)
    rbox(f"Krone_Basis_{sd}", (0.026, 0.15, 0.035), (px + s * 0.008, -0.02, 2.24), M["gold"], f"upper_arm.{sd}", bevel=0.01, seg=2)
    for k in range(3):
        rbox(f"Krone_Zacke_{sd}_{k}", (0.026, 0.036, 0.09 if k == 1 else 0.065),
             (px + s * 0.008, -0.02 + (k - 1) * 0.05, 2.30), M["gold"], f"upper_arm.{sd}", bevel=0.01, seg=2)
    merge(f"CHR_Main_Sleeve_{sd}", origin=f"Aermel_{sd}")

    hx = ax + s * 0.015
    rbox(f"Hand_{sd}", (0.38, 0.38, 0.34), (hx, 0.0, 1.35), M["skin"], f"hand.{sd}", bevel=0.09, seg=4)
    for k in range(4):
        rbox(f"Finger_{sd}_{k}", (0.082, 0.17, 0.27), (hx + (k - 1.5) * 0.09, -0.25, 1.32 - 0.008 * abs(k - 1.5)), M["skin"],
             f"finger_{k}.{sd}", bevel=0.035, seg=3)
    rbox(f"Daumen_{sd}", (0.13, 0.15, 0.22), (hx - s * 0.2, -0.2, 1.43), M["skin"], f"thumb.{sd}", bevel=0.045, seg=3,
         rot=(0, s * 0.3, 0))
    merge(f"CHR_Main_Hand_{sd}", origin=f"Hand_{sd}")


# ============================================================ Hose
rbox("Huefte", (0.98, 0.60, 0.32), (0, 0, 1.40), M["denim"], "pelvis", bevel=0.1, seg=4)
rbox("Bund", (1.0, 0.62, 0.07), (0, 0, 1.52), M["seam"], "pelvis", bevel=0.02)
for s in (-1, 1):
    rbox(f"Hosentasche_Naht_{s}", (0.30, 0.018, 0.018), (s * 0.28, -0.305, 1.40), M["seam"], "pelvis", bevel=0.004, seg=1,
         rot=(0, s * -0.7, 0))
PELVIS = merge("CHR_Main_Pants_Hip", origin="Huefte")
for s, sd in ((-1, "L"), (1, "R")):
    lx = s * 0.255
    rbox(f"Bein_{sd}", (0.46, 0.53, 1.16), (lx, 0, 0.84), M["denim"], f"leg.{sd}", bevel=0.12, seg=5, cuts=7)
    rbox(f"Saum_{sd}", (0.50, 0.57, 0.17), (lx, 0, 0.365), M["denim"], f"shin.{sd}", bevel=0.06)
    rbox(f"Saum_Naht_{sd}", (0.505, 0.575, 0.02), (lx, 0, 0.30), M["seam"], f"shin.{sd}", bevel=0.005, seg=1)
    px = lx + s * 0.27
    rbox(f"Cargo_{sd}", (0.10, 0.36, 0.42), (px, -0.02, 0.95), M["denim"], f"leg.{sd}", bevel=0.035)
    rbox(f"Cargo_Klappe_{sd}", (0.115, 0.37, 0.13), (px + s * 0.008, -0.02, 1.15), M["denim"], f"leg.{sd}", bevel=0.03)
    ell(f"Cargo_Knopf_{sd}", (0.026, 0.026, 0.026), (px + s * 0.07, -0.02, 1.13), M["metal"], f"leg.{sd}", seg=12, rings=8)
    rbox(f"Seitennaht_{sd}", (0.014, 0.014, 1.0), (lx + s * 0.232, 0.18, 0.9), M["seam"], f"leg.{sd}", bevel=0.004, seg=1)
    merge(f"CHR_Main_Pants_Leg_{sd}", origin=f"Bein_{sd}")

# ============================================================ Schuhe
for s, sd in ((-1, "L"), (1, "R")):
    fx = s * 0.255
    rbox(f"Sohle_{sd}", (0.56, 1.06, 0.11), (fx, -0.16, 0.055), M["sole"], f"foot.{sd}", bevel=0.045)
    rbox(f"Obermaterial_{sd}", (0.52, 0.98, 0.24), (fx, -0.15, 0.22), M["shoe"], f"foot.{sd}", bevel=0.11, seg=5)
    ell(f"Kappe_{sd}", (0.26, 0.27, 0.17), (fx, -0.50, 0.21), M["shoe"], f"foot.{sd}")
    rbox(f"Kragen_{sd}", (0.54, 0.30, 0.10), (fx, 0.22, 0.35), M["shoe"], f"foot.{sd}", bevel=0.04)
    rbox(f"Zunge_{sd}", (0.30, 0.08, 0.24), (fx, -0.25, 0.37), M["shoe"], f"foot.{sd}", bevel=0.03, rot=(-0.45, 0, 0))
    for k in range(3):
        cyl(f"Senkel_{sd}_{k}", 0.02, 0.34, (fx, -0.33 - k * 0.1, 0.36 - k * 0.025), M["cord"], f"foot.{sd}", rot=(0, math.pi / 2, 0), verts=8)
    rbox(f"Schuhnaht_{sd}", (0.53, 0.015, 0.025), (fx, -0.58, 0.17), M["sole"], f"foot.{sd}", bevel=0.005, seg=1)
    merge(f"CHR_Main_Shoe_{sd}", origin=f"Sohle_{sd}")

# ============================================================ Rucksack
rbox("Hauptfach", (0.88, 0.42, 1.12), (0, 0.55, 2.0), M["nylon"], "chest", bevel=0.11, seg=4)
rbox("Frontfach", (0.70, 0.14, 0.55), (0, 0.80, 1.72), M["nylon"], "chest", bevel=0.05)
rbox("Klappe", (0.82, 0.15, 0.32), (0, 0.79, 2.28), M["nylon"], "chest", bevel=0.05)
rbox("Griff", (0.26, 0.05, 0.05), (0, 0.55, 2.60), M["nylon"], "chest", bevel=0.015)
for s in (-1, 1):
    rbox(f"Seitentasche_{s}", (0.15, 0.30, 0.55), (s * 0.52, 0.57, 1.68), M["nylon"], "chest", bevel=0.05)
    rbox(f"Schnalle_{s}", (0.10, 0.04, 0.14), (s * 0.2, 0.885, 2.14), M["metal"], "chest", bevel=0.012, seg=2)
    rbox(f"Gurt_vorn_{s}", (0.10, 0.025, 0.92), (s * 0.33, -0.328, 2.12), M["nylon"], "chest", bevel=0.012)
    rbox(f"Gurt_Schulter_{s}", (0.10, 0.66, 0.06), (s * 0.33, 0.0, 2.61), M["nylon"], "chest", bevel=0.02)
    rbox(f"Gurt_Schnalle_{s}", (0.12, 0.05, 0.09), (s * 0.33, -0.345, 1.72), M["metal"], "chest", bevel=0.015, seg=2)
    rbox(f"Gurt_hinten_{s}", (0.10, 0.025, 0.7), (s * 0.33, 0.34, 2.2), M["nylon"], "chest", bevel=0.012)
merge("CHR_Main_Backpack", origin="Hauptfach")

# ============================================================ Speichern
bpy.context.scene.unit_settings.system = "METRIC"
bpy.ops.object.select_all(action="DESELECT")
tris = sum(len(o.data.polygons) for o in COL.objects)
print("OBJECTS", len(COL.objects), "FACES", tris)
for o in sorted(COL.objects, key=lambda x: x.name):
    print("  ", o.name, len(o.data.vertices))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT)
