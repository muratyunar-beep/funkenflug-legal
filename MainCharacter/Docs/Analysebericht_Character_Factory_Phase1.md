# Character Factory – Phase 1: Bestandsanalyse

Stand: Commit nach `ca6aeee`. Analysiert wurden die Skripte und `MainCharacter.blend` (über bpy 5.3.1 ausgelesen).
Es wurde nichts verändert. Sicherung: `MainCharacter/Backup_vor_Factory_20261220/` (scripts/ + MainCharacter.blend).

## 1. Vorhandene Skripte

| Datei | Zeilen | Aufgabe |
|---|---|---|
| `scripts/build_character.py` | 906 | Ein einziges lineares Build-Skript. Es setzt die Szene zurück, baut alle Teile, speichert die .blend. Aufruf: `build_character.py <out.blend>` |
| `scripts/hair_variants.py` | 205 | Nur Haar (Variante 2). Wird per `exec(..., globals())` in das Build-Skript hineingeladen. Es ist kein eigenständiges Modul. |
| `scripts/render_views.py` | 116 | Render-Setup (Kameras, 3-Punkt-Licht, AgX, Cycles). Aufruf: `<blend> <outdir> <samples> <res> <views> [clay]` |

Es gibt keine Konfigurationsdatei, keine Tests und kein Rig-Skript. Namen wie `RIG_MainCharacter` aus der Ursprungsspezifikation existieren nur als Planung.

### Funktionen in build_character.py (tatsächlich vorhanden)
- **Materialien:** `lin, new_mat, bump_for, mat, tone, fabric` (Zeilen 25–256). Dazu das Dict `M[...]` mit 27 prozeduralen PBR-Materialien.
- **Primitive:** `rbox, ell, cyl, half_ell, curve, sblock` (Superellipsoid mit `deform`-Callback), `ridges`.
- **Nähte und Zusammenführung:** `seam` (Kurve auf Zielhülle projiziert), `ring_pts`, `bake`, `merge` (join), `blend_merge` (join, Voxel-Remesh, Glätten, Vertex-Gewichte übertragen).
- **Layout-Helfer:** `P, A, ss, spow, gauss`.
- **Formfunktionen:** `head_def, torso_def, sleeve_def, hoodie_post, pants_post`.

Es gibt **keine** Funktion `build_head()`, `build_hoodie()` usw. Die Körperteile sind Abschnitte im Skript auf oberster Ebene, getrennt nur durch Kommentarzeilen:

| Abschnitt (Zeilen) | Erzeugt |
|---|---|
| Kopf 523–586 | Kopf-Block, Mundschnitt, Nase, Ohren, Wangen, Falten → `CHR_Main_Head` |
| Augen/Lider/Brauen 587–624 | `Eye_L/R`, `Lid_*`, `Brow_*` |
| Mund 625–630 | `CHR_Main_Mouth` |
| Haare 631–635 | `exec` von `hair_variants.py` → `CHR_Main_Hair` |
| Hoodie 636–756 | Hülle, Kapuze, Rippen, Reißverschluss, Kordeln, Nähte → `CHR_Main_Hoodie` |
| Hände 757–774 | `Hand_L/R` |
| Hose 775–818 | `CHR_Main_Pants` |
| Schuhe 819–856 | `Shoe_L/R` |
| Rucksack 857–898 | `CHR_Main_Backpack` |

### Was Proportionen und Materialien steuert
- **Proportionen:** Modulkonstanten wie `HZ`, `FY`, `F`, `XF`, `EK`, `TZ` und `HW/HD/HH`. Dazu viele Zahlenliteral-Positionen direkt in den Aufrufen (z. B. `(s_*0.628, 0.46, 1.82)`). Es gibt keine zentrale Parametertabelle.
- **Materialien:** Farben und Rauigkeit sind im Dict `M` hart codiert. Texturen werden nur prozedural erzeugt.
- **Haar:** Liste `LOCKS` in `hair_variants.py` (Tupel `theta, phi, psi, L, lift, flick, curl, W, pointed`) plus feste Zufalls-Seeds (77, 33).

### Modularität
- **Bereits wiederverwendbar (Funktionen):** `sblock, seam, blend_merge, merge, curve, ring_pts, tone, fabric, mat`. Dazu die Haar-Funktionen `spine` und `loft_lock`.
- **Nicht modular:** Alle Körperteile sind lineare Skriptabschnitte mit globalem Zustand (`CUR`, `COL`, `M`, `SHELL_*`). Teile hängen voneinander ab. Nähte projizieren auf `SHELL_H/P/S/B`, und die Hair-Datei erwartet die Globals des Build-Skripts. Das Skript lässt sich nur als Ganzes ausführen.

## 2. Aktuelle Blender-Szene

- **1 Collection** `CHR_Main` mit **18 Objekten**, alle `MESH`. Keine Empties, Kameras oder Lichter in der .blend (die setzt `render_views.py` zur Renderzeit).
- **Keine Parent-Beziehungen**, keine Modifier, keine Constraints, kein Custom-Property außer `bone`.
- **Render-Engine** in der Datei: EEVEE (Cycles wird nur im Render-Skript gesetzt).
- **27 Materialien**, keine Bilddateien, keine externen Texturen. `Textures/` und `Materials/` sind leer.
- Die Größen stammen aus der Skriptausgabe. Der Hoodie hat über 57.000 Vertices, das Haar über 82.000.

| Objekt | Vertices | UV | Vertex-Gruppen (Auswahl) |
|---|---:|---|---|
| CHR_Main_Head | 40.666 | ja | head, neck, head.001 |
| CHR_Main_Hair | 82.226 | **nein** | head |
| CHR_Main_Hoodie | 57.546 | ja | chest, spine, upper_arm/forearm/sleeve L/R, chest.001 |
| CHR_Main_Pants | 28.512 | ja | pelvis, leg.L/R, leg.L/R.001, pelvis.001 |
| CHR_Main_Shoe_L / _R | je 29.616 | ja | foot.L/R, foot.L/R.001 |
| CHR_Main_Backpack | 29.588 | ja | chest, chest.001 |
| CHR_Main_Hand_L / _R | je 16.320 | **nein** | hand, finger_0–3, thumb |
| Eye_L/R, Lid_Upper/Lower_L/R, Brow_L/R, Mouth | klein | teils | eye, lid_*, brow, jaw |

## 3. Rig-Status

**Es ist kein Rig vorhanden.**
- 0 Armatures, 0 Bones, 0 Actions, 0 Shape Keys, 0 Constraints.
- Es gibt nur **Skinning-Vorbereitung**: Vertex-Gruppen mit künftigen Bone-Namen (43 Gruppen).
- Die Gruppen sind noch nicht auf Gewichtsqualität geprüft. Sie wurden über `blend_merge` per Transfer erzeugt.
- **Auffälligkeit:** Gruppen mit Suffix `.001` (`chest.001`, `pelvis.001`, `head.001`, `leg.L.001`, `foot.R.001` usw.). Das sind sehr wahrscheinlich Namens-Duplikate aus dem Join/Transfer. Sie müssen vor dem Rigging bereinigt oder zusammengeführt werden.
- Es gibt keine Gruppen für Finger-Gelenke (nur je Finger eine Gruppe), keine für Zehen/Kapuze/Kordeln.
- **Haare, Brauen, Augen und Lider** haben nur eine Gruppe oder ein `bone`-Property. Das reicht für starres Parenting, aber nicht für Verformung.
- **15 Gesichts-Shape-Keys** (Spezifikation): nicht vorhanden. Die Topologie der Kopfhaut ist ein per Voxel-Remesh neu erzeugtes Netz. Shape Keys sind damit nur auf **diesem** Netz sinnvoll und nicht auf andere Charaktere übertragbar.

## 4. Wiederverwendbare Bestandteile (Asset-Potenzial)

| Asset | Heute | Ablösbar? | Anmerkung |
|---|---|---|---|
| Haare | eigenes Objekt, eigenes Skript, Parameter in `LOCKS` | **Gut** | Als `HairStyle` (Parameterliste + Farbe) speicherbar. Hängt noch an `HZ` und der Schädelform. |
| Augen (+Lider, Brauen) | je 1 Objekt, parametrisch aus `EK`, `XF` | **Gut** | Klar abgegrenzt. Lidform hängt aber an Kopfloch-Geometrie. |
| Mund/Zähne/Zunge | 1 Objekt | **Mittel** | Sitzt im Schnitt der Kopfhaut. Muss mit dem Kopf zusammen gebaut werden. |
| Kopf/Gesicht | verschmolzene Hülle | **Schwer** | Nase, Ohren, Wangen und Falten sind in der Hülle verschmolzen. Variation nur über Parameter von `head_def`. |
| Jacke (Hoodie) | 1 Objekt | **Mittel** | Hülle hängt an `torso_def/sleeve_def` und `SHELL_H`. Als Asset speicherbar, aber nur für diese Körpergröße passend. |
| Hose | 1 Objekt | **Mittel** | Wie Jacke. |
| Schuhe | je 1 Objekt (L/R) | **Gut** | Eigenständig und leicht zu isolieren. L/R werden gespiegelt gebaut. |
| Rucksack | 1 Objekt | **Gut** | Hängt nur an Brustposition (`chest`). |
| Hände | je 1 Objekt | **Gut** | Aber ohne UVs, und die Form ist noch nicht faustartig. |
| Materialien | 27 prozedural | **Sehr gut** | Per Bibliothek (`M`-Dict → eigene Modul-Datei oder .blend-Asset-Library). Keine Abhängigkeit von Geometrie. |
| Render-Setup | `render_views.py` | **Sehr gut** | Bereits eigenständig. |

## 5. Fehlende Komponenten

1. Armature, Bone-Hierarchie, Skin-Weights (geprüft), IK/FK-Controller.
2. 15 Gesichts-Shape-Keys und deren Treiber.
3. Gesunde Vertex-Gruppen (Duplikate `.001` bereinigen).
4. UVs für Haare, Hände, Lider unten, Mund (für Export und Texturierung).
5. Zentrale Parameter-Datei (Proportionen, Farben, Stil) und eine Schnittstelle zum Austauschen von Teilen.
6. Trennung "Körper-Basis" gegenüber "Kleidung/Haare/Accessoires" in Funktionen, nicht in Skriptabschnitten.
7. Asset-Export (`.blend`-Bibliothek, FBX/glTF), Validierung (Tests) und Turnaround-Automatisierung als Pipeline.
8. `Animations/`, `Exports/`, `Textures/`, `Materials/` sind leer. Ein Charaktersheet-Render in 1920×1920 existiert noch nicht.
9. Rest des Dorfs: Es ist kein weiterer Charakter gebaut, nur der Hauptcharakter.

## 6. Vorschlag: Character Factory

### Ordnerstruktur (neu; bestehende Skripte bleiben unverändert)
```
MainCharacter/                         (bleibt, Referenzcharakter)
  scripts/                             (bleibt unverändert)
  Backup_vor_Factory_20261220/         (Sicherung)
  Docs/
CharacterFactory/                      (neu)
  factory/
    core/        helpers.py            (sblock, seam, blend_merge, merge, curve, ...)
                 materials.py          (Materialbibliothek, parametrisiert)
                 context.py            (Collection, CUR, Ablage statt globaler Zustand)
    body/        head.py  hands.py  base_body.py
    face/        eyes.py  brows.py  mouth.py
    hair/        hair_style.py         (aus hair_variants.py)
    clothing/    hoodie.py  pants.py  shoes.py
    accessories/ backpack.py
    rig/         armature.py  weights.py  shapekeys.py
    qa/          checks.py             (Vertex-Gruppen, Normalen, Maße, Rig-Test)
    render/      views.py              (aus render_views.py)
  characters/    main_character.json   (Proportionen, Farben, Stil-Auswahl)
  assets/        hair/  clothing/  shoes/  accessories/   (.blend-Bibliotheken)
  build.py                              (liest JSON, ruft Module auf)
  tests/
```

### Grundprinzipien
- **Parameter statt Konstanten:** `characters/<name>.json` mit Proportionen, Haut-/Haarfarbe, Kleidungsfarben, Stilwahl.
- **Jedes Modul** hat die Signatur `build(ctx, params) -> [objects]`, ohne globalen Zustand außer `ctx`.
- **Ein Referenz-Check:** Der neu strukturierte Build des Hauptcharakters muss das bisherige Ergebnis reproduzieren (Vertexzahl, Maße, Renderbild). Ohne diese Probe wird nichts umgestellt.

## 7. Empfohlene Reihenfolge

1. **Entscheidung:** Das Bestandsmodell einfrieren (liegt bereits in der Sicherung) und nur im neuen Ordner weiterarbeiten.
2. **Core extrahieren:** Helfer und Materialien in Module verschieben, `build.py` ruft sie nur noch auf. Test: Hauptcharakter identisch.
3. **Parameter-Datei** für Proportionen und Farben (JSON). Test: gleiche Zahlen wie im Skript.
4. **Teile in Funktionen** zerlegen, in dieser Reihenfolge: Schuhe, Rucksack, Augen/Brauen, Haare, Hose, Hoodie, Hände, Kopf/Mund (von leicht nach schwer).
5. **QA-Modul:** Vertex-Gruppen-Duplikate bereinigen, UVs ergänzen, Maße prüfen.
6. **Rig:** Armature `RIG_MainCharacter`, Gewichte, einfache IK, Test mit Posen (Gehen, Winken).
7. **Shape Keys:** 15 Gesichts-Ausdrücke auf dem Kopfnetz.
8. **Asset-Bibliothek:** Haare, Kleidung, Schuhe, Accessoires als einzelne .blend-Assets exportieren.
9. **Ein zweiter Charakter** (Dorfbewohner) nur über JSON und Assets bauen, um die Wiederverwendung zu beweisen.
10. **Export:** FBX/glTF, Turnaround-Automatisierung.

## Offene Risiken
- Die verschmolzene Kopfhülle (Voxel-Remesh) ist nicht für Gesichtsvariationen und Shape Keys gemacht. Eventuell braucht das Gesicht eine eigene saubere Topologie, bevor weitere Charaktere gebaut werden.
- Die Hand- und Haarqualität sind laut letztem Review noch nicht final.
- Die Build-Zeit ist hoch. Ein Rendern der Detailansichten dauert über 10 Minuten (CPU, ohne GPU).
