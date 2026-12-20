"""Praesentationsszene + Renderings.  python render_views.py datei.blend ausgabeordner [samples]"""
import math
import sys

import bpy
from mathutils import Vector

blend, outdir = sys.argv[-3] if len(sys.argv) > 3 and sys.argv[-1].isdigit() else sys.argv[-2], None
args = [a for a in sys.argv[1:] if not a.startswith("-")]
blend, outdir = args[0], args[1]
samples = int(args[2]) if len(args) > 2 else 48
views = args[3].split(",") if len(args) > 3 else ["front", "q34", "side", "back", "face"]

bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = samples
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 6
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"

# Welt + Boden (neutral grau, weiche Schatten)
w = bpy.data.worlds.new("Studio")
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.20, 0.205, 0.22, 1)
bg.inputs["Strength"].default_value = 0.8
sc.world = w
bpy.ops.mesh.primitive_plane_add(size=30)
fl = bpy.context.active_object
fl.name = "Boden"
m = bpy.data.materials.new("Boden")
m.use_nodes = True
m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.22, 0.225, 0.24, 1)
m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.55
fl.data.materials.append(m)


def look_at(obj, target):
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
    look_at(o, target)


tgt = bpy.data.objects.new("Ziel", None)
sc.collection.objects.link(tgt)
tgt.location = (0, 0, 0.85)
area("Key", (-2.6, -3.4, 3.2), 520, 2.5, tgt, (1.0, 0.95, 0.88))
area("Fill", (3.2, -3.0, 1.6), 220, 3.5, tgt, (0.85, 0.9, 1.0))
area("Rim_R", (2.4, 3.2, 2.6), 550, 1.2, tgt, (1.0, 0.9, 0.8))
area("Rim_L", (-2.6, 3.0, 2.2), 380, 1.2, tgt, (0.8, 0.85, 1.0))
area("Top", (0, 0, 4.2), 150, 3, tgt)

cam_d = bpy.data.cameras.new("Cam")
cam_d.lens = 85
cam = bpy.data.objects.new("Cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
look_at(cam, tgt)

VIEWS = {  # name: (azimut, entfernung, ziel_z, res)
    "front": (0, 5.4, 0.85, (800, 1000)),
    "q34": (38, 5.4, 0.85, (800, 1000)),
    "side": (90, 5.4, 0.85, (800, 1000)),
    "back": (180, 5.4, 0.85, (800, 1000)),
    "face": (22, 2.5, 1.40, (1000, 1000)),
}
for name in views:
    az, dist, tz, res = VIEWS[name]
    tgt.location = (0, 0, tz)
    a = math.radians(az)
    cam.location = (math.sin(a) * dist, -math.cos(a) * dist, tz + 0.05)
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = f"{outdir}/{name}.png"
    bpy.ops.render.render(write_still=True)
    print("DONE", name)
