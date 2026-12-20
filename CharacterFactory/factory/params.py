"""Laedt die Charakter-Parameter (characters/<name>.json). Wird vor den Teilen importiert."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHARACTER = os.environ.get("FACTORY_CHARACTER", "main_character")
with open(os.path.join(ROOT, "characters", CHARACTER + ".json")) as _f:
    PARAMS = json.load(_f)
LAYOUT = PARAMS["layout"]
