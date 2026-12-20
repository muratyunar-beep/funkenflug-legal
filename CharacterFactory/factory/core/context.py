"""Gemeinsamer Build-Zustand (vorher globale Variablen COL / CUR / M in build_character.py)."""
import bpy


class _Ctx:
    COL = None   # Ziel-Collection
    CUR = []     # Teile, die als naechstes zusammengefuehrt werden
    M = {}       # Materialien

    def reset(self, collection="CHR_Main"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.COL = bpy.data.collections.new(collection)
        bpy.context.scene.collection.children.link(self.COL)
        self.CUR = []
        self.M = {}
        return self


ctx = _Ctx()
