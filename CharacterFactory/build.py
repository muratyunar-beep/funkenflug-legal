"""Character Factory - Build-Einstieg.   python build.py <ausgabe.blend> [charakter]

Phase 2: Core (context/helpers/materials) und Layout-Parameter sind ausgelagert; die Teile laufen noch als Legacy-Modul.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out.blend")
if len(sys.argv) > 2:
    os.environ["FACTORY_CHARACTER"] = sys.argv[2]

import bpy  # noqa: E402
from factory.core.context import ctx  # noqa: E402

ctx.reset("CHR_Main")
from factory.core.materials import create_materials  # noqa: E402

ctx.M.update(create_materials())
import factory.parts.main_character_legacy  # noqa: E402,F401  (baut alle Teile beim Import)

bpy.context.scene.unit_settings.system = "METRIC"
bpy.ops.object.select_all(action="DESELECT")
print("OBJECTS", len(ctx.COL.objects), "FACES", sum(len(o.data.polygons) for o in ctx.COL.objects))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT)
