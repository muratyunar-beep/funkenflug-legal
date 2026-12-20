"""Geometrie-Helfer, 1:1 aus build_character.py (Zeilen 257-505). Zustand liegt in factory.core.context.ctx."""
import math
import random
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector
from mathutils import noise as mnoise
from .context import ctx

# ============================================================ Helfer
def finish(obj, material, bone, smooth=True):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    ctx.COL.objects.link(obj)
    if material:
        obj.data.materials.append(material)
    if smooth and obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True
    obj["bone"] = bone
    ctx.CUR.append(obj)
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
    ctx.COL.objects.link(n)
    if not keep:
        vg = n.vertex_groups.new(name=bone)
        vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    n["bone"] = bone
    return n


def seam(name, pts, mat_, bone, target, r=0.0065, off=0.0045, closed=False):
    """Naht: Kurve, per Shrinkwrap exakt auf die Stoffoberflaeche gelegt (liegt nie schwebend/vergraben)."""
    o = curve(name, pts, r, mat_, bone, closed_caps=False)
    ctx.CUR.remove(o)
    o.data.resolution_u = 18
    o.data.splines[0].use_cyclic_u = closed
    m = bake(o)
    sw = m.modifiers.new("Wrap", "SHRINKWRAP")
    sw.target = target
    sw.wrap_method = "NEAREST_SURFACEPOINT"
    sw.offset = off
    m["keepgroups"] = 1
    m2 = bake(m)
    ctx.CUR.append(m2)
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
    objs = list(ctx.CUR)
    ctx.CUR.clear()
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
    objs = list(ctx.CUR)
    ctx.CUR.clear()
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
    ctx.COL.objects.link(dst)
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
    ctx.CUR.append(out)
    return out


