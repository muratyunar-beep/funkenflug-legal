"""Erzeugt optimierte Export-Dateien aus einer Quell-.blend (die Quelle wird nie veraendert).
python -I export_optimized.py <quelle.blend> <ausgabeordner>
-> character_model.blend, character_assets.blend, (character_rig.blend nur wenn eine Armature existiert), export_info.json"""
import json, os, sys
import bpy

SRC, OUT = os.path.abspath(sys.argv[-2]), os.path.abspath(sys.argv[-1])
os.makedirs(OUT, exist_ok=True)
assert SRC != os.path.join(OUT, os.path.basename(SRC)), "Quelle darf nicht ueberschrieben werden"

ASSET_GROUPS = {   # Asset-Name -> Objekt-Praefixe
    "Haare": ["CHR_Main_Hair"],
    "Augen_Brauen": ["CHR_Main_Eye", "CHR_Main_Lid", "CHR_Main_Brow"],
    "Kopf_Mund": ["CHR_Main_Head", "CHR_Main_Mouth", "CHR_Main_Freckles"],
    "Jacke_Hoodie": ["CHR_Main_Hoodie"],
    "Hose": ["CHR_Main_Pants"],
    "Schuhe": ["CHR_Main_Shoe"],
    "Rucksack": ["CHR_Main_Backpack"],
    "Haende": ["CHR_Main_Hand"],
}


def info(tag):
    return {"objects": len(bpy.data.objects), "meshes": len(bpy.data.meshes), "materials": len(bpy.data.materials),
            "verts": sum(len(m.vertices) for m in bpy.data.meshes), "tris_faces": sum(len(m.polygons) for m in bpy.data.meshes),
            "armatures": len(bpy.data.armatures), "actions": len(bpy.data.actions), "images": len(bpy.data.images)}


def cleanup():
    removed = {"orphans": 0, "dup_materials": 0}
    # doppelte Materialien (Name.001 etc.) auf das Original umhaengen
    for m in list(bpy.data.materials):
        base = m.name.rsplit(".", 1)[0] if m.name[-4:-3] == "." and m.name[-3:].isdigit() else None
        if base and base in bpy.data.materials:
            m.user_remap(bpy.data.materials[base]); bpy.data.materials.remove(m); removed["dup_materials"] += 1
    # Hilfsobjekte ohne Geometrie (Kameras/Lichter/Empties/Kurven-Reste)
    for o in list(bpy.data.objects):
        if o.type in {"CAMERA", "LIGHT", "EMPTY", "CURVE"}:
            bpy.data.objects.remove(o)
    for _ in range(3):
        before = sum(len(getattr(bpy.data, n)) for n in ("meshes", "materials", "curves", "images", "node_groups", "cameras", "lights"))
        bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
        removed["orphans"] += before - sum(len(getattr(bpy.data, n)) for n in ("meshes", "materials", "curves", "images", "node_groups", "cameras", "lights"))
    return removed


def save(path):
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    return os.path.getsize(path)


rep = {"source": SRC}
bpy.ops.wm.open_mainfile(filepath=SRC)
rep["before"] = info("before")
rep["cleanup"] = cleanup()
rep["after"] = info("after")
rep["has_rig"] = len(bpy.data.armatures) > 0
model = os.path.join(OUT, "character_model.blend")
rep["model_bytes"] = save(model)

if rep["has_rig"]:                                   # nur wenn vorhanden: Rig + Actions als eigene Datei
    rep["rig_bytes"] = save(os.path.join(OUT, "character_rig.blend"))

# ---- Assets: je Bauteil eine Collection, als Asset markiert; Materialien ebenfalls
root = bpy.data.collections.new("CHR_Assets")
bpy.context.scene.collection.children.link(root)
for c in list(bpy.data.collections):
    if c is not root and c.name == "CHR_Main":
        for o in list(c.objects):
            c.objects.unlink(o)
        bpy.data.collections.remove(c)
assigned = set()
for name, prefixes in ASSET_GROUPS.items():
    col = bpy.data.collections.new("ASSET_" + name)
    root.children.link(col)
    for o in bpy.data.objects:
        if any(o.name.startswith(p) for p in prefixes) and o.name not in assigned:
            col.objects.link(o); assigned.add(o.name)
    col.asset_mark()
    col.asset_data.description = "Wiederverwendbarer Bestandteil: " + name
    col.asset_data.tags.new("MainCharacter")
rest = [o for o in bpy.data.objects if o.name not in assigned]
if rest:
    col = bpy.data.collections.new("ASSET_Sonstiges"); root.children.link(col)
    for o in rest:
        col.objects.link(o)
    col.asset_mark()
for m in bpy.data.materials:
    m.asset_mark(); m.asset_data.tags.new("MainCharacter")
rep["asset_collections"] = [c.name for c in root.children]
rep["asset_materials"] = len(bpy.data.materials)
rep["assets_bytes"] = save(os.path.join(OUT, "character_assets.blend"))
json.dump(rep, open(os.path.join(OUT, "export_info.json"), "w"), indent=2)
print("EXPORT_DONE", json.dumps(rep))
