"""Reproduktionstest: vergleicht zwei .blend je Objekt (Vertex-/Face-Zahl, Masse, Vertex-Gruppen, Materialien, Koordinaten-Pruefsumme).
python -I compare_blends.py <referenz.blend> <neu.blend>      Exit 0 = identisch"""
import hashlib, struct, sys
import bpy


def snap(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    d = {}
    for o in bpy.data.objects:
        me = o.data
        h = hashlib.md5()
        for v in me.vertices:
            h.update(struct.pack("3f", *(round(c, 5) for c in v.co)))
        d[o.name] = (len(me.vertices), len(me.polygons), tuple(round(x, 4) for x in o.dimensions),
                     tuple(g.name for g in o.vertex_groups), tuple(s.material.name for s in o.material_slots if s.material), h.hexdigest())
    d["_mats"] = sorted(m.name for m in bpy.data.materials)
    return d


a, b = snap(sys.argv[-2]), snap(sys.argv[-1])
bad = 0
for k in sorted(set(a) | set(b)):
    if a.get(k) != b.get(k):
        bad += 1
        print("UNTERSCHIED", k)
        if k in a and k in b and k != "_mats":
            for i, n in enumerate(("verts", "faces", "dims", "vgroups", "mats", "coord-hash")):
                if a[k][i] != b[k][i]:
                    print("   ", n, a[k][i] if i < 5 else "", "<>", b[k][i] if i < 5 else "")
print("OBJEKTE", len(a) - 1, "ABWEICHUNGEN", bad)
sys.exit(1 if bad else 0)
