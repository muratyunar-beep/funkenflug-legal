# Character Factory

Stand: Phase 2 + Schritt 4 (Teile als Funktionen: Schuhe, Rucksack). Die bisherigen Skripte unter `MainCharacter/scripts/` sind unveraendert und bleiben die Referenz.

    python -I build.py <ausgabe.blend> [charakter]        # liest characters/<charakter>.json (Standard: main_character)
    python -I tests/compare_blends.py <ref.blend> <neu.blend>   # Reproduktionstest

| Pfad | Inhalt | Status |
|---|---|---|
| `factory/core/context.py` | Build-Zustand `ctx` (COL, CUR, M) statt Globals | neu |
| `factory/core/helpers.py` | sblock, seam, blend_merge, merge, curve ... (1:1 aus build_character.py) | extrahiert |
| `factory/core/materials.py` | `create_materials()` mit allen 27 MAT_* (1:1) | extrahiert |
| `factory/params.py`, `characters/main_character.json` | Layout-Konstanten HZ, HW/HD/HH, F, XF, EK, TZ | neu (Farben/Stil folgen) |
| `factory/parts/main_character_legacy.py` | Kopf bis Rucksack, unveraendert als Modul | LEGACY, wird in Schritt 4 in Funktionen zerlegt |
| `factory/hair/hair_variants.py` | Haar (Kopie) | LEGACY |
| `factory/clothing/shoes.py` | `build_shoes(M, stance)` | Funktion, Parameter `shoes.stance` |
| `factory/accessories/backpack.py` | `build_backpack(M)` | Funktion, noch ohne Parameter |

Der Reproduktionstest (`tests/compare_blends.py`) meldet nach der Auslagerung von Schuhen und Rucksack weiterhin 0 Abweichungen gegen den Build des alten Skripts.
Naechste Kandidaten (leicht nach schwer): Augen/Brauen, Haare, Hose, Hoodie, Haende, Kopf/Mund.
