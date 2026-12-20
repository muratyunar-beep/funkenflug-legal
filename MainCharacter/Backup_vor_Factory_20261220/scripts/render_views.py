"""Praesentationsszene + orthografische Kameras.
python render_views.py <MainCharacter.blend> <ausgabeordner> <samples> <aufloesung> <views,..> [clay]
"""
import math
import sys

import bpy

args = [a for a in sys.argv[1:] if not a.startswith("-")]
blend, outdir, samples, res = args[0], args[1], int(args[2]), int(args[3])
views = args[4].split(",")
clay = len(args) > 5 and args[5] == "clay"

bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = samples
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
sc.view_settings.view_transform = "AgX"
for _look in ("AgX - Punchy", "Punchy"):
    try:
        sc.view_settings.look = _look
        break
    except TypeError:
        pass
print("LOOK", sc.view_settings.look)
sc.render.resolution_x = sc.render.resolution_y = res

w = bpy.data.worlds.new("Studio")
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.045, 0.047, 0.052, 1)
bg.inputs["Strength"].default_value = 1.0
sc.world = w
bpy.ops.mesh.primitive_plane_add(size=60)
fl = bpy.context.active_object
fl.name = "Studio_Boden"
fm = bpy.data.materials.new("Studio_Boden")
fm.use_nodes = True
fb = fm.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.045, 0.047, 0.052, 1)
fb.inputs["Roughness"].default_value = 0.6
fl.data.materials.append(fm)

if clay:
    cm = bpy.data.materials.new("Clay")
    cm.use_nodes = True
    cb = cm.node_tree.nodes["Principled BSDF"]
    cb.inputs["Base Color"].default_value = (0.55, 0.55, 0.57, 1)
    cb.inputs["Roughness"].default_value = 0.8
    bpy.context.view_layer.material_override = cm


def track(obj, target):
    c = obj.constraints.new("TRACK_TO")
    c.target = target
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"


def area(name, loc, energy, size, target, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, "AREA")
    d.energy, d.size, d.color = energy, size, color
    o = bpy.data.objects.new(name, d)
    sc.collection.objects.link(o)
    o.location = loc
    track(o, target)


tgt = bpy.data.objects.new("Studio_Ziel", None)
sc.collection.objects.link(tgt)
tgt.location = (0, 0, 2.0)
area("LGT_Key", (-6.5, -8.5, 8.0), 3600, 6, tgt, (1.0, 0.95, 0.88))
area("LGT_Fill", (8.0, -7.5, 4.0), 1500, 8, tgt, (0.85, 0.9, 1.0))
area("LGT_Rim_R", (6.0, 8.0, 6.5), 3600, 3, tgt, (1.0, 0.9, 0.8))
area("LGT_Rim_L", (-6.5, 7.5, 5.5), 2600, 3, tgt, (0.8, 0.85, 1.0))
area("LGT_Top", (0, 0, 10), 1000, 7, tgt)

CAMS = {  # name: (azimut, hoehe_ziel, ortho_scale)
    "CAM_FRONT": (0, 2.1, 5.0),
    "CAM_SIDE": (90, 2.1, 5.0),
    "CAM_BACK": (180, 2.1, 5.0),
    "CAM_3Q": (38, 2.1, 5.0),
    "CAM_FACE": (18, 3.35, 2.1),
    "CAM_HAND": (20, 1.45, 1.5, -0.75),
    "CAM_SHOE": (38, 0.3, 1.5, -0.3),
    "CAM_BAG": (160, 2.0, 2.2, 0.0),
    "CAM_JACKE": (15, 2.0, 2.2, 0.0),
}
cams = {}
for n, vals in CAMS.items():
    az, tz, osc = vals[:3]
    tx = vals[3] if len(vals) > 3 else 0.0
    cd = bpy.data.cameras.new(n)
    cd.type = "ORTHO"
    cd.ortho_scale = osc
    cd.clip_end = 100
    co = bpy.data.objects.new(n, cd)
    sc.collection.objects.link(co)
    a = math.radians(az)
    co.location = (math.sin(a) * 16 + tx, -math.cos(a) * 16, tz)
    cams[n] = (co, tz, tx)

for v in views:
    cname = {"front": "CAM_FRONT", "side": "CAM_SIDE", "back": "CAM_BACK", "q3": "CAM_3Q", "face": "CAM_FACE", "hand": "CAM_HAND", "shoe": "CAM_SHOE", "bag": "CAM_BAG", "jacke": "CAM_JACKE"}[v]
    co, tz, tx = cams[cname]
    tgt.location = (tx, 0, tz)
    for c in co.constraints:
        co.constraints.remove(c)
    track(co, tgt)
    sc.camera = co
    sc.render.filepath = f"{outdir}/{('Clay_' if clay else '')}{cname}.png"
    bpy.ops.render.render(write_still=True)
    print("DONE", cname)
