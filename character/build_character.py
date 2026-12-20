"""Hauptcharakter (Allrounder) - Blender 5.3 Build-Skript.

Aufruf:  python build_character.py  [ausgabe.blend]
Baut den kompletten Charakter prozedural (Meshes, Materialien, Haare) und speichert eine .blend.
Jedes Teil hat die Custom-Property 'bone' (Ziel-Knochen fuer das spaetere Rig).
"""
import math
import random
import sys


import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

OUT = sys.argv[-1] if sys.argv[-1].endswith(".blend") else "hauptcharakter.blend"

bpy.ops.wm.read_factory_settings(use_empty=True)
COL = bpy.data.collections.new("Hauptcharakter")
bpy.context.scene.collection.children.link(COL)


# ----------------------------------------------------------------- Materialien
def lin(c):
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)


def mat(name, rgb, rough=0.5, bump=None, **inputs):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(rgb), 1)
    b.inputs["Roughness"].default_value = rough
    for k, v in inputs.items():
        b.inputs[k.replace("_", " ")].default_value = v
    if bump:  # (typ, skala, staerke, distanz)
        typ, scale, strength, dist = bump
        tc = nt.nodes.new("ShaderNodeTexCoord")
        if typ == "weave":
            tex = nt.nodes.new("ShaderNodeTexChecker")
            tex.inputs["Scale"].default_value = scale
            out = tex.outputs["Fac"]
        else:
            tex = nt.nodes.new("ShaderNodeTexNoise")
            tex.inputs["Scale"].default_value = scale
            tex.inputs["Detail"].default_value = 6
            out = tex.outputs["Fac"]
        nt.links.new(tc.outputs["Object"], tex.inputs["Vector"])
        bn = nt.nodes.new("ShaderNodeBump")
        bn.inputs["Strength"].default_value = strength
        bn.inputs["Distance"].default_value = dist
        nt.links.new(out, bn.inputs["Height"])
        nt.links.new(bn.outputs["Normal"], b.inputs["Normal"])
    return m


M = {}
M["skin"] = mat("Haut", (0.93, 0.63, 0.45), 0.42, Subsurface_Weight=0.2)
M["skin"].node_tree.nodes["Principled BSDF"].inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
M["freckle"] = mat("Sommersprossen", (0.72, 0.36, 0.22), 0.5)
M["hoodie"] = mat("Hoodie_Stoff", (0.52, 0.015, 0.03), 0.78, bump=("noise", 260, 0.35, 0.004), Sheen_Weight=0.12)
M["hoodie_dark"] = mat("Hoodie_Naht", (0.30, 0.01, 0.025), 0.85)
M["denim"] = mat("Hose_Denim", (0.07, 0.12, 0.26), 0.78, bump=("weave", 420, 0.3, 0.003))
M["shoe"] = mat("Schuh_Kunststoff", (0.93, 0.93, 0.95), 0.38, Coat_Weight=0.3)
M["sole"] = mat("Schuh_Sohle", (0.72, 0.72, 0.76), 0.55)
M["denim_dark"] = mat("Hose_Naht", (0.04, 0.07, 0.16), 0.8)
M["nylon"] = mat("Rucksack_Nylon", (0.05, 0.05, 0.06), 0.7, bump=("weave", 500, 0.25, 0.002))
M["metal"] = mat("Details_Metall", (0.78, 0.76, 0.72), 0.3, Metallic=1.0)
M["gold"] = mat("Logo_Gold", (0.95, 0.68, 0.15), 0.3, Metallic=1.0)
M["cord"] = mat("Kordel_Weiss", (0.95, 0.95, 0.95), 0.8, bump=("noise", 600, 0.3, 0.002))
M["brow"] = mat("Augenbrauen", (0.17, 0.06, 0.03), 0.5)
M["mouth"] = mat("Mundinnen", (0.18, 0.02, 0.03), 0.4)
M["teeth"] = mat("Zaehne", (0.96, 0.95, 0.92), 0.25)
M["tongue"] = mat("Zunge", (0.85, 0.28, 0.32), 0.4)
M["lashline"] = mat("Lidstrich", (0.05, 0.03, 0.02), 0.4)

# Haare: Streifenvariation per Noise -> ColorRamp
hair = bpy.data.materials.new("Haare")
hair.use_nodes = True
nt = hair.node_tree
hb = nt.nodes["Principled BSDF"]
hb.inputs["Roughness"].default_value = 0.6
hb.inputs["Coat Weight"].default_value = 0.0
hb.inputs["Specular IOR Level"].default_value = 0.35
tc = nt.nodes.new("ShaderNodeTexCoord")
no = nt.nodes.new("ShaderNodeTexNoise")
no.inputs["Scale"].default_value = 18
no.inputs["Detail"].default_value = 3
nt.links.new(tc.outputs["Object"], no.inputs["Vector"])
cr = nt.nodes.new("ShaderNodeValToRGB")
cr.color_ramp.elements[0].color = (*lin((0.09, 0.03, 0.012)), 1)
cr.color_ramp.elements[1].color = (*lin((0.36, 0.13, 0.05)), 1)
nt.links.new(no.outputs["Fac"], cr.inputs["Fac"])
nt.links.new(cr.outputs["Color"], hb.inputs["Base Color"])
M["hair"] = hair

# Augen
sclera = mat("Augen_Weiss", (0.97, 0.97, 0.98), 0.08, Coat_Weight=1.0)
M["sclera"] = sclera
iris = bpy.data.materials.new("Augen_Iris")
iris.use_nodes = True
nt = iris.node_tree
ib = nt.nodes["Principled BSDF"]
ib.inputs["Roughness"].default_value = 0.1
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
M["iris"] = iris
M["pupil"] = mat("Augen_Pupille", (0.01, 0.01, 0.01), 0.05, Coat_Weight=1.0)
spec = bpy.data.materials.new("Augen_Glanzpunkt")
spec.use_nodes = True
sb = spec.node_tree.nodes["Principled BSDF"]
sb.inputs["Base Color"].default_value = (1, 1, 1, 1)
sb.inputs["Emission Color"].default_value = (1, 1, 1, 1)
sb.inputs["Emission Strength"].default_value = 6.0
M["spec"] = spec


# ----------------------------------------------------------------- Helfer
def finish(obj, material, bone, smooth=True):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    COL.objects.link(obj)
    if material:
        obj.data.materials.append(material)
    if smooth and hasattr(obj.data, "polygons"):
        for p in obj.data.polygons:
            p.use_smooth = True
    obj["bone"] = bone
    return obj


def rbox(name, size, loc, mat_, bone, bevel=0.025, seg=4, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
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
    bmesh.ops.bisect_plane(
        bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, 1),
        clear_inner=(keep == "upper"), clear_outer=(keep == "lower"))
    if fill:
        edges = [e for e in bm.edges if e.is_boundary]
        bmesh.ops.edgeloop_fill(bm, edges=edges)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.transform(Matrix.Diagonal((*axes, 1)))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = Euler(rot)
    return finish(o, mat_, bone)


# ----------------------------------------------------------------- Kopf
HZ = 1.40  # Kopfmitte
head = rbox("Kopf", (0.65, 0.52, 0.54), (0, 0, HZ), M["skin"], "head", bevel=0.09, seg=6)
rbox("Hals", (0.15, 0.15, 0.12), (0, 0, 1.12), M["skin"], "neck", bevel=0.03)
for s in (-1, 1):
    rbox(f"Ohr_{'L' if s < 0 else 'R'}", (0.035, 0.06, 0.10), (s * 0.335, 0.02, HZ - 0.02), M["skin"], "head", bevel=0.015)
ell("Nase", (0.034, 0.03, 0.03), (0, -0.258, HZ - 0.04), M["skin"], "head")

# Augen
for s, sd in ((-1, "L"), (1, "R")):
    ex = s * 0.133
    ez = HZ + 0.01
    ell(f"Auge_{sd}", (0.088, 0.045, 0.10), (ex, -0.232, ez), M["sclera"], f"eye.{sd}")
    ell(f"Iris_{sd}", (0.060, 0.014, 0.072), (ex + s * 0.006, -0.272, ez - 0.004), M["iris"], f"eye.{sd}")
    ell(f"Pupille_{sd}", (0.03, 0.010, 0.037), (ex + s * 0.006, -0.2815, ez - 0.004), M["pupil"], f"eye.{sd}")
    ell(f"Glanz_gross_{sd}", (0.016, 0.006, 0.019), (ex + s * 0.026, -0.288, ez + 0.03), M["spec"], f"eye.{sd}")
    ell(f"Glanz_klein_{sd}", (0.008, 0.004, 0.009), (ex - s * 0.014, -0.286, ez - 0.026), M["spec"], f"eye.{sd}")
    # oberes Lid (Haut-Kappe, drehbar um Augenmitte) - offen = nach oben/hinten weggeklappt
    lid = half_ell(f"Lid_oben_{sd}", (0.094, 0.050, 0.106), (ex, -0.232, ez), M["skin"], f"lid_upper.{sd}",
                   rot=(math.radians(-78), 0, 0))
    lid["open_rot"] = -78.0
    lidl = half_ell(f"Lid_unten_{sd}", (0.094, 0.050, 0.106), (ex, -0.232, ez), M["skin"], f"lid_lower.{sd}",
                    keep="lower", rot=(math.radians(78), 0, 0))
    # dicke Oberlidlinie
    cu = bpy.data.curves.new(f"Lidlinie_{sd}", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.0075
    cu.bevel_resolution = 3
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(2)
    pts = [(ex - 0.093, -0.262, ez + 0.01), (ex, -0.278, ez + 0.101), (ex + 0.093, -0.262, ez + 0.01)]
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    ob = bpy.data.objects.new(f"Lidlinie_{sd}", cu)
    bpy.context.scene.collection.objects.link(ob)
    finish(ob, M["lashline"], f"eye.{sd}", smooth=False)
    # Augenbrauen
    bx = s * 0.138
    rbox(f"Braue_{sd}", (0.15, 0.034, 0.036), (bx, -0.262, HZ + 0.155 + (0.02 if s > 0 else 0)), M["brow"],
         f"brow.{sd}", bevel=0.014, rot=(0, s * -0.22 if s > 0 else s * -0.12, 0))

# Mund (offenes Laecheln): Hohlraum, Zaehne, Zunge
MZ = HZ - 0.115
half_ell("Mund_Innen", (0.135, 0.045, 0.09), (0, -0.234, MZ + 0.03), M["mouth"], "jaw", keep="lower", fill=True)
rbox("Zaehne_oben", (0.22, 0.012, 0.032), (0, -0.276, MZ + 0.016), M["teeth"], "head", bevel=0.005, seg=2)
ell("Zunge", (0.06, 0.012, 0.03), (0, -0.268, MZ - 0.05), M["tongue"], "jaw")
# Lippenlinie
cu = bpy.data.curves.new("Lippenlinie", "CURVE")
cu.dimensions = "3D"
cu.bevel_depth = 0.006
sp = cu.splines.new("BEZIER")
sp.bezier_points.add(3)
for bp, p in zip(sp.bezier_points, [(-0.134, -0.262, MZ + 0.03), (-0.06, -0.276, MZ - 0.055), (0.06, -0.276, MZ - 0.055), (0.134, -0.262, MZ + 0.03)]):
    bp.co = p
    bp.handle_left_type = bp.handle_right_type = "AUTO"
ob = bpy.data.objects.new("Lippenlinie", cu)
bpy.context.scene.collection.objects.link(ob)
finish(ob, M["mouth"], "jaw", smooth=False)

# Sommersprossen
rng = random.Random(11)
for i in range(46):
    if i < 36:
        s = rng.choice((-1, 1))
        x, z = s * rng.uniform(0.14, 0.235), HZ + rng.uniform(-0.125, -0.085)
        if abs(x) < 0.15 and z > HZ - 0.09:
            continue
    else:
        x, z = rng.uniform(-0.03, 0.03), HZ + rng.uniform(-0.055, -0.01)
    ell(f"Sommersprosse_{i}", (0.006, 0.003, 0.0055), (x, -0.2505, z), M["freckle"], "head", seg=8, rings=6)

# ----------------------------------------------------------------- Haare
rbox("Haar_Kappe", (0.67, 0.56, 0.13), (0, 0.0, HZ + 0.235), M["hair"], "head", bevel=0.05, seg=5)
rbox("Haar_Hinterkopf", (0.67, 0.16, 0.38), (0, 0.215, HZ + 0.04), M["hair"], "head", bevel=0.05, seg=5)
for s in (-1, 1):
    rbox(f"Haar_Seite_{s}", (0.04, 0.42, 0.18), (s * 0.327, 0.04, HZ + 0.12), M["hair"], "head", bevel=0.016)

taper_cu = bpy.data.curves.new("taper", "CURVE")
sp = taper_cu.splines.new("POLY")
sp.points.add(3)
for p, c in zip(sp.points, [(0, 0.85, 0, 1), (0.3, 1.0, 0, 1), (0.75, 0.7, 0, 1), (1, 0.06, 0, 1)]):
    p.co = c
taper = bpy.data.objects.new("taper", taper_cu)
bpy.context.scene.collection.objects.link(taper)

strands = []
hrng = random.Random(7)


def strand(root, direction, length, radius, bend=Vector((0, 0, 0)), n=0):
    d = direction.normalized()
    mid = root + d * length * 0.5 + bend * 0.35
    tip = root + d * length + bend
    cu = bpy.data.curves.new(f"hs{n}", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    cu.taper_object = taper
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(2)
    for bp, p in zip(sp.bezier_points, (root - d * 0.02, mid, tip)):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    ob = bpy.data.objects.new(f"hs{n}", cu)
    bpy.context.scene.collection.objects.link(ob)
    strands.append(ob)


C = Vector((0, 0.01, HZ + 0.02))
for i in range(80):
    t = hrng.uniform(0.0, 1.2)
    ph = hrng.uniform(0, 2 * math.pi)
    nrm = Vector((math.sin(t) * math.cos(ph), math.sin(t) * math.sin(ph), math.cos(t)))
    if nrm.y < -0.1 and t > 0.75:
        continue  # Gesichtszone frei lassen
    root = C + Vector((0.315 * nrm.x, 0.27 * nrm.y, 0.265 * nrm.z))
    jitter = Vector((hrng.uniform(-.5, .5), hrng.uniform(-.5, .5), hrng.uniform(0, .5)))
    out = nrm * 1.2 + Vector((0, 0, 1.0)) * (0.9 - t * 0.4) + jitter
    L = hrng.uniform(0.12, 0.2) * (1.1 if t < 0.6 else 1.0)
    bend = Vector((hrng.uniform(-.1, .1), hrng.uniform(-.1, .06), hrng.uniform(-.08, .02)))
    strand(root, out, L, hrng.uniform(0.038, 0.058), bend, i)
# Pony / Stirnfransen, nach vorn-oben-seitlich gekaemmt
for i in range(13):
    x = -0.29 + i * (0.58 / 12)
    root = Vector((x, -0.272, HZ + 0.215))
    out = Vector((x * 1.6 + hrng.uniform(-.2, .2), -0.7, 0.55))
    strand(root, out, hrng.uniform(0.1, 0.17), hrng.uniform(0.04, 0.055), Vector((x * 0.25, -0.01, 0.0)), 200 + i)
# Seitenlocken ueber den Ohren / Nacken
for i in range(18):
    s = hrng.choice((-1, 1))
    root = Vector((s * 0.325, hrng.uniform(-0.1, 0.3), HZ + hrng.uniform(-0.1, 0.2)))
    strand(root, Vector((s * 1.0, hrng.uniform(-.3, .5), hrng.uniform(-.1, .6))), hrng.uniform(0.07, 0.12),
           hrng.uniform(0.04, 0.05), Vector((s * 0.03, 0.02, -0.05)), 300 + i)
for i in range(22):
    root = Vector((hrng.uniform(-0.3, 0.3), 0.28, HZ + hrng.uniform(-0.1, 0.22)))
    strand(root, Vector((hrng.uniform(-.5, .5), 1.0, hrng.uniform(-.2, .7))), hrng.uniform(0.07, 0.13),
           hrng.uniform(0.04, 0.05), Vector((0, 0.03, -0.05)), 400 + i)

bpy.ops.object.select_all(action="DESELECT")
for o in strands:
    o.select_set(True)
bpy.context.view_layer.objects.active = strands[0]
bpy.ops.object.convert(target="MESH")
bpy.ops.object.join()
hobj = bpy.context.active_object
hobj.name = "Haar_Straehnen"
finish(hobj, M["hair"], "head")
bpy.data.objects.remove(taper)

# ----------------------------------------------------------------- Koerper / Hoodie
TZ = 0.88
rbox("Hoodie_Torso", (0.50, 0.27, 0.50), (0, 0, TZ), M["hoodie"], "spine", bevel=0.05, seg=5)
rbox("Hoodie_Saum", (0.51, 0.28, 0.07), (0, 0, 0.655), M["hoodie_dark"], "spine", bevel=0.025)
rbox("Hoodie_Kragen_hinten", (0.34, 0.15, 0.20), (0, 0.11, 1.09), M["hoodie"], "spine", bevel=0.06, seg=5)
for s in (-1, 1):
    rbox(f"Hoodie_Kragen_vorn_{s}", (0.13, 0.07, 0.17), (s * 0.095, -0.115, 1.095), M["hoodie"], "spine", bevel=0.03,
         rot=(0.15, s * 0.0, s * -0.25))
rbox("Hoodie_Kragen_seite_L", (0.07, 0.2, 0.15), (-0.145, 0.0, 1.10), M["hoodie"], "spine", bevel=0.03)
rbox("Hoodie_Kragen_seite_R", (0.07, 0.2, 0.15), (0.145, 0.0, 1.10), M["hoodie"], "spine", bevel=0.03)
# Reissverschluss
rbox("Reissverschluss", (0.014, 0.008, 0.46), (0, -0.131, TZ - 0.02), M["metal"], "spine", bevel=0.003, seg=2)
rbox("Reissverschluss_Zipper", (0.03, 0.012, 0.05), (0, -0.136, 1.03), M["metal"], "spine", bevel=0.006, seg=2)
rbox("Naht_Mitte_L", (0.006, 0.006, 0.46), (-0.012, -0.131, TZ - 0.02), M["hoodie_dark"], "spine", bevel=0.002, seg=1)
rbox("Naht_Mitte_R", (0.006, 0.006, 0.46), (0.012, -0.131, TZ - 0.02), M["hoodie_dark"], "spine", bevel=0.002, seg=1)
# Taschen (schraeg) mit Naht-Rahmen
for s in (-1, 1):
    rbox(f"Tasche_{s}", (0.14, 0.02, 0.15), (s * 0.115, -0.138, 0.76), M["hoodie"], "spine", bevel=0.007, rot=(0, s * 0.3, 0))
    rbox(f"Tasche_Naht_{s}", (0.155, 0.006, 0.015), (s * 0.113, -0.1485, 0.835), M["hoodie_dark"], "spine", bevel=0.002,
         seg=1, rot=(0, s * 0.3, 0))
# Kordeln
for s in (-1, 1):
    ell(f"Oese_{s}", (0.012, 0.006, 0.012), (s * 0.055, -0.138, 1.065), M["metal"], "spine", seg=12, rings=8)
    cyl(f"Kordel_{s}", 0.0095, 0.2, (s * 0.055, -0.143, 0.955), M["cord"], "spine", rot=(0.02, 0, s * 0.04), verts=12)
    cyl(f"Kordel_Ende_{s}", 0.0125, 0.03, (s * 0.062, -0.143, 0.843), M["metal"], "spine", rot=(0.02, 0, s * 0.04), verts=12)
# Aermel + Manschette + Haende + Wappen
for s, sd in ((-1, "L"), (1, "R")):
    ax = s * 0.338
    rbox(f"Aermel_{sd}", (0.165, 0.185, 0.48), (ax, 0.0, 0.875), M["hoodie"], f"arm.{sd}", bevel=0.05, seg=5, rot=(0, s * -0.05, 0))
    rbox(f"Manschette_{sd}", (0.175, 0.195, 0.065), (ax + s * 0.008, 0.0, 0.625), M["hoodie_dark"], f"arm.{sd}", bevel=0.025)
    rbox(f"Hand_{sd}", (0.15, 0.14, 0.13), (ax + s * 0.01, 0.0, 0.54), M["skin"], f"hand.{sd}", bevel=0.03)
    for k in range(4):
        rbox(f"Finger_{sd}_{k}", (0.034, 0.06, 0.095), (ax + s * 0.01 + (k - 1.5) * 0.035, -0.09, 0.53 - 0.004 * abs(k - 1.5)),
             M["skin"], f"finger.{sd}.{k}", bevel=0.011, seg=3)
    rbox(f"Daumen_{sd}", (0.05, 0.055, 0.085), (ax - s * 0.06, -0.07, 0.575), M["skin"], f"thumb.{sd}", bevel=0.014, seg=3,
         rot=(0, s * 0.3, 0))
    # Wappen: rotes Schild + goldene Krone
    px = ax + s * 0.0955
    rbox(f"Wappen_{sd}", (0.008, 0.075, 0.07), (px, -0.01, 0.955), M["hoodie_dark"], f"arm.{sd}", bevel=0.003, seg=2)
    rbox(f"Krone_Basis_{sd}", (0.011, 0.05, 0.012), (px + s * 0.004, -0.01, 0.938), M["gold"], f"arm.{sd}", bevel=0.003, seg=2)
    for k in range(3):
        rbox(f"Krone_Zacke_{sd}_{k}", (0.011, 0.012, 0.03 if k == 1 else 0.022), (px + s * 0.004, -0.01 + (k - 1) * 0.018, 0.96),
             M["gold"], f"arm.{sd}", bevel=0.003, seg=2)

# ----------------------------------------------------------------- Hose / Schuhe
rbox("Hose_Huefte", (0.37, 0.23, 0.10), (0, 0, 0.615), M["denim"], "hips", bevel=0.04)
rbox("Guertel_Naht", (0.375, 0.235, 0.012), (0, 0, 0.665), M["denim_dark"], "hips", bevel=0.004, seg=1)
for s, sd in ((-1, "L"), (1, "R")):
    lx = s * 0.108
    rbox(f"Bein_{sd}", (0.19, 0.21, 0.50), (lx, 0, 0.38), M["denim"], f"leg.{sd}", bevel=0.045, seg=5)
    rbox(f"Hosensaum_{sd}", (0.205, 0.225, 0.06), (lx, 0, 0.17), M["denim"], f"leg.{sd}", bevel=0.025)
    rbox(f"Cargo_Tasche_{sd}", (0.034, 0.13, 0.15), (lx + s * 0.103, -0.005, 0.39), M["denim"], f"leg.{sd}", bevel=0.012)
    rbox(f"Cargo_Klappe_{sd}", (0.038, 0.135, 0.045), (lx + s * 0.105, -0.005, 0.455), M["denim"], f"leg.{sd}", bevel=0.01)
    ell(f"Cargo_Knopf_{sd}", (0.008, 0.008, 0.008), (lx + s * 0.125, -0.005, 0.445), M["metal"], f"leg.{sd}", seg=12, rings=8)
    rbox(f"Hosennaht_{sd}", (0.006, 0.006, 0.45), (lx + s * 0.088, -0.103, 0.39), M["denim_dark"], f"leg.{sd}", bevel=0.002, seg=1)
    # Schuh
    fx = lx
    rbox(f"Sohle_{sd}", (0.22, 0.38, 0.05), (fx, -0.075, 0.025), M["sole"], f"foot.{sd}", bevel=0.018)
    rbox(f"Schuh_{sd}", (0.21, 0.36, 0.14), (fx, -0.075, 0.11), M["shoe"], f"foot.{sd}", bevel=0.05, seg=5)
    ell(f"Schuh_Kappe_{sd}", (0.1, 0.1, 0.07), (fx, -0.185, 0.095), M["shoe"], f"foot.{sd}")
    rbox(f"Schuh_Zunge_{sd}", (0.12, 0.03, 0.09), (fx, 0.02, 0.2), M["shoe"], f"foot.{sd}", bevel=0.012, rot=(-0.4, 0, 0))
    rbox(f"Schuh_Kragen_{sd}", (0.22, 0.13, 0.035), (fx, 0.07, 0.185), M["shoe"], f"foot.{sd}", bevel=0.012)
    for k in range(4):
        cyl(f"Schnuersenkel_{sd}_{k}", 0.007, 0.13, (fx, -0.13 + k * 0.045, 0.182), M["cord"], f"foot.{sd}",
            rot=(0, math.pi / 2, 0), verts=8)
    rbox(f"Schuh_Naht_{sd}", (0.212, 0.006, 0.01), (fx, -0.2, 0.075), M["sole"], f"foot.{sd}", bevel=0.002, seg=1)

# ----------------------------------------------------------------- Rucksack
rbox("Rucksack", (0.38, 0.17, 0.46), (0, 0.215, 0.90), M["nylon"], "spine", bevel=0.045, seg=4)
rbox("Rucksack_Tasche", (0.30, 0.05, 0.24), (0, 0.31, 0.82), M["nylon"], "spine", bevel=0.02)
rbox("Rucksack_Klappe", (0.32, 0.055, 0.12), (0, 0.31, 0.95), M["nylon"], "spine", bevel=0.02)
for s in (-1, 1):
    rbox(f"Rucksack_Schnalle_{s}", (0.035, 0.012, 0.05), (s * 0.08, 0.343, 0.9), M["metal"], "spine", bevel=0.005, seg=2)
    rbox(f"Gurt_Vorne_{s}", (0.04, 0.012, 0.3), (s * 0.175, -0.138, 0.95), M["nylon"], "spine", bevel=0.01, rot=(0, s * -0.03, 0))
    rbox(f"Gurt_Schulter_{s}", (0.045, 0.30, 0.03), (s * 0.175, 0.0, 1.145), M["nylon"], "spine", bevel=0.01)
    rbox(f"Gurt_Schnalle_{s}", (0.035, 0.012, 0.03), (s * 0.175, -0.145, 0.82), M["metal"], "spine", bevel=0.004, seg=2)

# ----------------------------------------------------------------- Speichern
bpy.context.scene.unit_settings.system = "METRIC"
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("OBJECTS", len(COL.objects), "->", OUT)
