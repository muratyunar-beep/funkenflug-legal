"""Teile des Hauptcharakters (Kopf, Augen, Haare, Hoodie, Haende, Hose, Schuhe, Rucksack).

Noch LEGACY: unveraenderter Code aus build_character.py Zeilen 506-898, als Modul auf oberster Ebene.
Wird von build.py importiert, nachdem ctx/Materialien/LAYOUT gesetzt sind. Schritt 4 der Factory-Roadmap zerlegt es in Funktionen.
"""
import math
import random
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector
from factory.core.context import ctx
from factory.core.helpers import *          # noqa: F401,F403  (Helfer inkl. sblock, seam, merge ...)
from factory.core import helpers as _h
from factory.params import LAYOUT, PARAMS
from factory.clothing.shoes import build_shoes
from factory.accessories.backpack import build_backpack
M = ctx.M
# ============================================================ Layout (Einheiten)
HZ = LAYOUT["HZ"]            # Kopfmitte
HW, HD, HH = LAYOUT["HW"], LAYOUT["HD"], LAYOUT["HH"]
FY = -HD / 2
F = LAYOUT["F"]
XF = LAYOUT["XF"]
EK = LAYOUT["EK"]            # Augen kleiner/natuerlicher


def P(x, y, z):
    return (x * XF, FY + (y + 0.25) * F, HZ + z * F)


def A(x, y, z):
    return (x * F, y * F, z * F)


# ============================================================ Kopf (weicher Block, Hals/Nase/Ohren verschmolzen)
def gauss(dx, dz, r):
    return math.exp(-(dx * dx + dz * dz) / (2 * r * r))


def head_def(co):
    x, y, z = co.x, co.y, co.z
    low = 1.0 - ss(-0.5, 0.05, z)                      # 1 am Kinn
    sx = 1.0 - 0.14 * low                               # Kiefer verjuengt sich
    sy = 1.0 - 0.06 * low
    x, y = x * sx, y * sy
    front = ss(-0.05, -0.30, y)                         # nur Gesichtsseite
    ez, mz_ = 0.0185, -0.157
    if front > 0:
        d = 0.0
        d += 0.070 * gauss(abs(x) - 0.30, z - (-0.10), 0.20)            # Wangen (nach vorn)
        d += 0.040 * gauss(x, z - 0.205, 0.40) * ss(0.12, 0.2, 0.5 - abs(x))  # Brauenwulst
        d -= 0.020 * gauss(abs(x) - 0.233, z - ez, 0.12)               # Augenhoehlen
        d += 0.040 * gauss(x, z - (-0.46), 0.14)                        # Kinn
        d += 0.030 * gauss(x, z - 0.06, 0.07)                           # Nasenwurzel
        d -= 0.050 * ss(0.30, 0.5, z)                                   # Stirn rundet nach hinten
        y -= d * front
    return Vector((x, y, z))


MZ_C = HZ + (-0.115 + 0.03) * F           # Oberkante der Mundoeffnung
KOPF = sblock("Kopf", (HW, HD, HH), (0, 0, HZ), M["skin"], "head", e=0.56, deform=head_def, res=(96, 60))
CUTTER = half_ell("Mund_Schnitt", (0.255, 0.16, 0.172), (0, FY - 0.01, MZ_C), M["skin"], "head", keep="lower", fill=True)
ctx.CUR.remove(CUTTER)
bm_ = KOPF.modifiers.new("MundSchnitt", "BOOLEAN")
bm_.operation = "DIFFERENCE"
bm_.object = CUTTER
bm_.solver = "EXACT"
for s in (-1, 1):
    sblock(f"Ohr_{s}", (0.10, 0.15, 0.22), (s * (HW / 2 - 0.005), 0.04, HZ - 0.04), M["skin"], "head", e=0.8, res=(24, 16))
sblock("Nase_Ruecken", (0.12, 0.25, 0.28), (0, FY - 0.03, HZ - 0.02), M["skin"], "head", e=0.8, res=(24, 16))
sblock("Nase_Spitze", (0.19, 0.22, 0.16), (0, FY - 0.10, HZ - 0.080), M["skin"], "head", e=0.95, res=(24, 16))
for s_ in (-1, 1):
    sblock(f"Nase_Fluegel_{s_}", (0.10, 0.13, 0.10), (s_ * 0.088, FY - 0.055, HZ - 0.090), M["skin"], "head", e=0.95, res=(16, 12))
curve("Lippe_oben", [(-0.245, FY - 0.012, MZ_C + 0.008), (0, FY - 0.020, MZ_C + 0.012), (0.245, FY - 0.012, MZ_C + 0.008)], 0.034, M["skin"], "head")
curve("Lippe_unten", [(-0.250, FY - 0.010, MZ_C - 0.004), (-0.12, FY - 0.016, MZ_C - 0.150), (0.12, FY - 0.016, MZ_C - 0.150), (0.250, FY - 0.010, MZ_C - 0.004)], 0.037, M["skin"], "head")
for s_ in (-1, 1):
    sblock(f"Wange_{s_}", (0.24, 0.11, 0.20), (s_ * 0.30, FY + 0.02, HZ - 0.13), M["skin"], "head", e=0.8, res=(20, 14))
sblock("Hals", (0.42, 0.40, 0.40), (0, 0.01, 2.66), M["skin"], "neck", e=0.7, res=(32, 20))
SHELL_HEAD = blend_merge("CHR_Main_Head_Haut", 0.013, smooth=(0.5, 6))
bpy.data.objects.remove(CUTTER)

rng = random.Random(11)
n_fr = 0
while n_fr < 40:
    if n_fr < 32:
        s = rng.choice((-1, 1))
        x, z = s * rng.uniform(0.13, 0.235), rng.uniform(-0.125, -0.07)
        if abs(x) < 0.15 and z > -0.09:
            continue
    else:
        x, z = rng.uniform(-0.03, 0.03), rng.uniform(-0.05, -0.01)
    ell(f"Sommersprosse_{n_fr}", A(0.0024, 0.0014, 0.0023), P(x, -0.2503, z), M["freckle"], "head", seg=8, rings=6)
    n_fr += 1
for s_ in (-1, 1):                                                     # plastische Gesichtsfalten (auf die Hautflaeche projiziert)
    seam(f"Nasolabialfalte_{s_}", [(s_ * 0.13, FY - 0.07, HZ - 0.07), (s_ * 0.20, FY - 0.045, HZ - 0.15), (s_ * 0.285, FY - 0.02, HZ - 0.235)], M["skin"], "head", SHELL_HEAD, r=0.0065, off=0.0035)
    seam(f"Augenfalte_unten_{s_}", [(s_ * 0.233 - 0.13, FY - 0.05, HZ - 0.06), (s_ * 0.233, FY - 0.06, HZ - 0.115), (s_ * 0.233 + 0.13, FY - 0.05, HZ - 0.06)], M["skin"], "head", SHELL_HEAD, r=0.0045, off=0.0025)
HEAD = merge("CHR_Main_Head", origin="CHR_Main_Head_Haut")

# ============================================================ Augen, Lider, Brauen
btaper_cu = bpy.data.curves.new("btaper", "CURVE")
sp = btaper_cu.splines.new("POLY")
sp.points.add(3)
for p, c in zip(sp.points, [(0, 0.45, 0, 1), (0.3, 1.0, 0, 1), (0.7, 1.0, 0, 1), (1, 0.4, 0, 1)]):
    p.co = c
btaper = bpy.data.objects.new("btaper", btaper_cu)
bpy.context.scene.collection.objects.link(btaper)

for s, sd in ((-1, "L"), (1, "R")):
    ex, ey, ez = P(s * 0.133, -0.232, 0.01)
    k = EK
    ell(f"Augapfel_{sd}", A(0.104 * k, 0.045, 0.088 * k), (ex, ey - 0.015, ez), M["sclera"], f"eye.{sd}")
    ell(f"Iris_{sd}", A(0.062 * k, 0.014, 0.070 * k), (ex + s * 0.003, P(0, -0.272, 0)[1] - 0.015, ez - 0.006), M["iris"], f"eye.{sd}")
    ell(f"Iris_Ring_{sd}", A(0.067 * k, 0.012, 0.075 * k), (ex + s * 0.003, P(0, -0.272, 0)[1] - 0.015 + 0.003, ez - 0.006), M["lash"], f"eye.{sd}")
    ell(f"Pupille_{sd}", A(0.028 * k, 0.010, 0.032 * k), (ex + s * 0.003, P(0, -0.2815, 0)[1] - 0.015, ez - 0.006), M["pupil"], f"eye.{sd}")
    ell(f"Glanz1_{sd}", A(0.0085, 0.004, 0.0095), (ex + s * 0.030, P(0, -0.288, 0)[1] - 0.015, ez + 0.045), M["spec"], f"eye.{sd}")
    ell(f"Glanz2_{sd}", A(0.0045, 0.0025, 0.005), (ex - s * 0.02, P(0, -0.286, 0)[1] - 0.015, ez - 0.038), M["spec"], f"eye.{sd}")
    merge(f"CHR_Main_Eye_{sd}", origin=f"Augapfel_{sd}")

    half_ell(f"Lid_{sd}", A(0.113 * k, 0.057, 0.100 * k), (ex, ey, ez), M["skin"], f"lid_upper.{sd}", rot=(math.radians(-60), 0, 0))
    curve(f"Lidlinie_{sd}", [(ex - 0.176 * k, ey - 0.052, ez + 0.02), (ex, ey - 0.07, ez + 0.19 * k), (ex + 0.176 * k, ey - 0.052, ez + 0.02)],
          0.005, M["lash"], f"lid_upper.{sd}")
    curve(f"Lidfalte_{sd}", [(ex - 0.16 * k, ey - 0.052, ez + 0.075), (ex, ey - 0.066, ez + 0.215 * k), (ex + 0.16 * k, ey - 0.052, ez + 0.085)], 0.0055, M["skin"], f"lid_upper.{sd}")
    merge(f"CHR_Main_Lid_Upper_{sd}", origin=f"Lid_{sd}")
    half_ell(f"LidU_{sd}", A(0.113 * k, 0.056, 0.100 * k), (ex, ey, ez), M["skin"], f"lid_lower.{sd}", keep="lower", rot=(math.radians(64), 0, 0))
    merge(f"CHR_Main_Lid_Lower_{sd}")

    bx, by, bz = P(s * 0.138, -0.262, 0.145 + (0.015 if s > 0 else 0))
    tilt = -0.10 if s > 0 else -0.05
    pts = [(bx - 0.15, by - 0.02, bz - 0.02), (bx - 0.06, by - 0.03, bz + 0.022), (bx + 0.06, by - 0.03, bz + 0.026), (bx + 0.15, by - 0.02, bz - 0.012)]
    if s < 0:
        pts = [(bx - 0.15, by - 0.02, bz - 0.012), (bx - 0.06, by - 0.03, bz + 0.030), (bx + 0.06, by - 0.03, bz + 0.018), (bx + 0.15, by - 0.02, bz - 0.026)]
    cu = curve(f"Braue_{sd}", pts, 0.037, M["brow"], f"brow.{sd}")
    cu.data.taper_object = btaper
    merge(f"CHR_Main_Brow_{sd}")
bpy.data.objects.remove(btaper)

# Mund: Innenraum sitzt in der real eingeschnittenen Oeffnung
half_ell("Mundhoehle", (0.235, 0.15, 0.156), (0, FY + 0.17, MZ_C - 0.004), M["mouth"], "jaw", keep="lower", fill=True)
sblock("Zaehne_oben", (0.36, 0.03, 0.048), (0, FY + 0.018, MZ_C - 0.026), M["teeth"], "head", e=0.45, res=(24, 12))
sblock("Zunge", (0.17, 0.09, 0.06), (0, FY + 0.10, MZ_C - 0.14), M["tongue"], "jaw", e=0.8, res=(20, 12))
merge("CHR_Main_Mouth", origin="Mundhoehle")

# ============================================================ Haare (Varianten siehe hair_variants.py)
import os
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hair", "hair_variants.py")).read(), "hair_variants.py", "exec"), globals())


# ============================================================ Hoodie (weiche Huelle, Schultern/Aermel verschmolzen, Falten)
TZ = LAYOUT["TZ"]


def torso_def(co):
    low = 1.0 - ss(-0.575, -0.15, co.z)
    z = co.z - 0.13 * ss(0.12, 0.5, abs(co.x)) * ss(0.15, 0.575, co.z)     # Schulterlinie faellt nach aussen ab
    return Vector((co.x * (1 - 0.05 * low), co.y * (1 - 0.04 * low), z))


def sleeve_def(co, s=1):
    # nach unten leicht verjuengt und nach aussen
    t = (0.53 - co.z) / 1.06  # 0 oben, 1 unten
    k = 1.0 - 0.14 * t
    z = co.z - 0.10 * ss(0.25, 0.54, co.z) * 0.8
    return Vector((co.x * k + s * 0.09 * t, co.y * k - 0.20 * ss(0.4, 1.0, t), z))


sblock("Torso", (1.0, 0.62, 1.15), (0, 0, TZ), M["hoodie"], "chest", e=0.5, deform=torso_def, res=(56, 32))
for s in (-1, 1):
    sblock(f"Aermel_{s}", (0.37, 0.43, 1.08), (s * 0.655, 0.0, 2.03), M["hoodie"], f"sleeve.{'L' if s < 0 else 'R'}", e=0.62,
           deform=lambda c, s=s: sleeve_def(c, s), res=(40, 28))
    sblock(f"Tasche_{s}", (0.38, 0.11, 0.44), (s * 0.27, -0.30, 1.80), M["hoodie"], "chest", e=0.55, rot=(0, s * 0.30, 0), res=(24, 16))
# Kapuze (abgelegt): Rueckenwulst + Seitenwuelste + Kragenfluegel, die zum Reissverschluss fuehren
sblock("Kapuze_Sack", (1.00, 0.62, 0.72), (0, 0.25, 2.50), M["hoodie"], "chest", e=0.65, res=(32, 20))
for s in (-1, 1):
    sblock(f"Kapuze_Seite_{s}", (0.34, 0.64, 0.46), (s * 0.40, 0.00, 2.52), M["hoodie"], "chest", e=0.7, res=(24, 16))
    sblock(f"Kragen_Fluegel_{s}", (0.34, 0.20, 0.46), (s * 0.25, -0.265, 2.46), M["hoodie"], "chest", e=0.6, rot=(0.15, s * 0.30, s * 0.08), res=(24, 16))


def hoodie_post(co, n):
    x, y, z = co.x, co.y, co.z
    d = 0.003 * mnoise.noise(co * 16)
    ax = abs(x)
    wob = mnoise.noise(Vector((x * 2.5, y * 2.5, z * 1.2)))
    # Bunchen ueber dem Saum
    if ax < 0.6:
        w = ss(1.56, 1.72, z) * (1 - ss(1.86, 2.0, z))
        d += w * 0.016 * (math.sin(z * 36 + 4 * wob) * 0.5 + 0.5)
    # Brustfalten schraeg zu den Armen
    if y < -0.1 and ax < 0.5:
        w = ss(0.12, 0.32, ax) * (1 - ss(0.40, 0.50, ax)) * ss(1.9, 2.15, z) * (1 - ss(2.35, 2.5, z))
        d += w * 0.012 * math.sin((ax * 1.1 + z * 0.9) * 36 + 3 * wob)
    # Aermel: Ellbogen + Handgelenk
    if ax > 0.48 and z < 2.55:
        w = ss(1.82, 1.95, z) * (1 - ss(2.08, 2.2, z))
        d += w * 0.022 * math.sin(z * 46 + 3 * wob)
        w2 = ss(1.62, 1.72, z) * (1 - ss(1.86, 1.96, z))
        d += w2 * 0.016 * math.sin(z * 58 + 2 * wob)
        w3 = ss(2.3, 2.45, z)  # Achselbereich
        d += w3 * 0.01 * math.sin((z + ax) * 40 + wob * 3)
    if z > 2.45:
        d += 0.005 * mnoise.noise(co * 5) + 0.004 * math.sin(z * 30 + 3 * wob)
        # grosse Stofffalten: Zug vom Reissverschluss zu den Schultern, Ellbogenstauchung, weicher Hangdurchhang
    if ax < 0.55 and 1.7 < z < 2.35 and y < 0:
        d += 0.012 * math.sin((ax * 2.2 - z * 1.3) * 9 + 2 * wob) * ss(0.05, 0.2, ax)
    if ax > 0.5 and 1.7 < z < 2.2:
        d += 0.020 * math.sin(z * 19 + 2.5 * wob) * (1 if y < 0 else 0.4)
    # Ellbogen: Staufalten an der Innenseite + Zugfalten, Bauch: weiche Querfalten ueber dem Saum
    if ax > 0.5 and 1.85 < z < 2.15:
        d += 0.022 * math.sin((z * 30) + 3.5 * wob) * (1.4 if y < 0.02 else 0.6) * ss(1.85, 1.95, z) * (1 - ss(2.05, 2.15, z))
    if ax > 0.5 and 1.65 < z < 1.85:
        d += 0.014 * math.sin(z * 52 + 2 * wob)
    if ax < 0.5 and y < 0 and 1.7 < z < 1.95:
        d += 0.016 * math.sin((z * 24 + 2.5 * wob) + ax * 6) * (1 - ss(0.3, 0.5, ax) * 0.5)
    if ax < 0.55 and y < 0 and 1.78 < z < 2.3:                          # Zugfalten von den Taschen zum Reissverschluss
        d += 0.013 * math.sin((z * 1.2 - ax * 2.0) * 20 + 3 * wob) * ss(1.78, 1.9, z) * (1 - ss(2.2, 2.3, z))
    return d * 3.0


SHELL_H = blend_merge("CHR_Main_Hoodie_Stoff", 0.02, post=hoodie_post, smooth=(0.55, 7))

# Rippen (echte Rillen) + Details
sblock("Saum_Rippe", (1.06, 0.68, 0.19), (0, 0, 1.51), M["rib"], "spine", e=0.55, res=(140, 14))
ridges(ctx.CUR[-1], 0.010, 46)
for s, sd in ((-1, "L"), (1, "R")):
    ax = s * 0.69
    sblock(f"Bundchen_{sd}", (0.38, 0.45, 0.19), (s * 0.745, -0.19, 1.585), M["rib"], f"forearm.{sd}", e=0.6, res=(120, 14))
    ridges(ctx.CUR[-1], 0.010, 30)
    px = ax + s * 0.20
    sblock(f"Wappen_{sd}", (0.03, 0.22, 0.21), (px + s * 0.01, -0.02, 2.30), M["rib"], f"upper_arm.{sd}", e=0.55, res=(20, 14))
    sblock(f"Krone_Basis_{sd}", (0.03, 0.15, 0.04), (px + s * 0.022, -0.02, 2.235), M["gold"], f"upper_arm.{sd}", e=0.5, res=(16, 10))
    for k in range(3):
        sblock(f"Krone_Zacke_{sd}_{k}", (0.03, 0.04, 0.095 if k == 1 else 0.07), (px + s * 0.022, -0.02 + (k - 1) * 0.05, 2.295),
               M["gold"], f"upper_arm.{sd}", e=0.8, res=(16, 10))
# Reissverschluss: Tape + Zaehne + Schieber
sblock("Zipper_Tape_L", (0.045, 0.03, 1.05), (-0.04, -0.315, 2.0), M["rib"], "chest", e=0.5, res=(12, 24))
sblock("Zipper_Tape_R", (0.045, 0.03, 1.05), (0.04, -0.315, 2.0), M["rib"], "chest", e=0.5, res=(12, 24))
for i in range(34):
    zz = 2.5 - i * 0.03
    sblock(f"Zahn_{i}", (0.038 if i % 2 else 0.032, 0.026, 0.017), ((0.012 if i % 2 else -0.012), -0.331, zz), M["metal"], "chest", e=0.6, res=(10, 8))
sblock("Zipper_Schieber", (0.075, 0.034, 0.13), (0, -0.335, 2.42), M["metal"], "chest", e=0.5, res=(16, 12))
sblock("Zipper_Zuglasche", (0.045, 0.02, 0.15), (0, -0.352, 2.30), M["metal"], "chest", e=0.5, res=(14, 12))
sblock("Zipper_Endstopp", (0.075, 0.03, 0.045), (0, -0.333, 1.505), M["metal"], "chest", e=0.5, res=(12, 10))
# Oesen + Kordeln mit natuerlichem Schwung + Metallenden
for s in (-1, 1):
    sblock(f"Oese_{s}", (0.06, 0.03, 0.06), (s * 0.14, -0.328, 2.40), M["metal"], "chest", e=0.9, res=(16, 10))
    curve(f"Kordel_{s}", [(s * 0.14, -0.335, 2.40), (s * 0.18, -0.372, 2.20), (s * 0.115, -0.383, 2.03), (s * 0.165, -0.375, 1.89), (s * 0.14, -0.368, 1.80)],
          0.024, M["cord"], "chest")
    sblock(f"Kordelende_{s}", (0.065, 0.065, 0.10), (s * 0.14, -0.368, 1.77), M["metal"], "chest", e=0.6, res=(14, 10))
# Naehte: auf die Stoffhuelle projiziert (Schulter, Armloch, Aermel, Taschen, Passe, Saum)
for s_, sd in ((-1, "L"), (1, "R")):
    seam(f"Naht_Armloch_{sd}", ring_pts(s_ * 0.53, 0.0, 2.22, 0.30, 0.26, n=10, plane="yz"), M["thread"], "chest", SHELL_H, closed=True)
    seam(f"Naht_Schulter_{sd}", [(s_ * 0.15, 0.02, 2.56), (s_ * 0.34, 0.02, 2.51), (s_ * 0.56, 0.02, 2.40)], M["thread"], "chest", SHELL_H)
    seam(f"Naht_Aermel_{sd}", [(s_ * (0.86 + 0.07 * t), -0.20 * ss(0.4, 1.0, t) + 0.02, 2.50 - 1.06 * t) for t in (0.12, 0.32, 0.52, 0.72, 0.92)],
         M["thread"], "chest", SHELL_H)
    seam(f"Naht_Seite_{sd}", [(s_ * 0.50, 0.04, 1.98), (s_ * 0.50, 0.04, 1.78), (s_ * 0.50, 0.03, 1.60)], M["thread"], "chest", SHELL_H)
    seam(f"Naht_Tasche_{sd}", ring_pts(s_ * 0.27, -0.36, 1.80, 0.19, 0.21, n=10), M["thread"], "chest", SHELL_H, closed=True)
    seam(f"Naht_Passe_{sd}", [(s_ * 0.07, -0.33, 2.30), (s_ * 0.24, -0.34, 2.29), (s_ * 0.46, -0.31, 2.27)], M["thread"], "chest", SHELL_H)
for s_, sd in ((-1, "L"), (1, "R")):
    seam(f"Steppnaht_Tasche_{sd}", ring_pts(s_ * 0.27, -0.36, 1.80, 0.205, 0.225, n=10), M["thread"], "chest", SHELL_H, r=0.0045, off=0.004, closed=True)
    seam(f"Steppnaht_Schulter_{sd}", [(s_ * 0.15, 0.04, 2.55), (s_ * 0.34, 0.04, 2.49), (s_ * 0.56, 0.04, 2.38)], M["thread"], "chest", SHELL_H, r=0.0045, off=0.004)
    seam(f"Naht_Manschette_{sd}", [(s_ * 0.745 + 0.20 * math.cos(a), -0.19 + 0.225 * math.sin(a) - 0.05, 1.70) for a in [2 * math.pi * i / 10 for i in range(10)]],
         M["thread"], "chest", SHELL_H, r=0.0055, off=0.004, closed=True)
seam("Naht_Reissverschluss_L", [(-0.075, -0.33, 2.48), (-0.075, -0.335, 2.0), (-0.075, -0.33, 1.58)], M["thread"], "chest", SHELL_H, r=0.0045, off=0.004)
seam("Naht_Reissverschluss_R", [(0.075, -0.33, 2.48), (0.075, -0.335, 2.0), (0.075, -0.33, 1.58)], M["thread"], "chest", SHELL_H, r=0.0045, off=0.004)
seam("Naht_Kapuze", [(-0.40, -0.22, 2.60), (-0.42, 0.20, 2.78), (-0.2, 0.50, 2.80), (0.2, 0.50, 2.80), (0.42, 0.20, 2.78), (0.40, -0.22, 2.60)], M["thread"], "chest", SHELL_H, r=0.0055, off=0.005)
seam("Naht_Saum", [(-0.48, -0.31, 1.66), (-0.2, -0.335, 1.66), (0.2, -0.335, 1.66), (0.48, -0.31, 1.66)], M["thread"], "chest", SHELL_H)
HOOD = merge("CHR_Main_Hoodie", origin="CHR_Main_Hoodie_Stoff")


# ============================================================ Haende (organisch, Finger + Daumen verschmolzen)
for s, sd in ((-1, "L"), (1, "R")):
    hx = s * 0.75
    sblock(f"Handflaeche_{sd}", (0.38, 0.34, 0.30), (hx, -0.18, 1.38), M["skin"], f"hand.{sd}", e=0.6, res=(32, 20))
    for k in range(4):
        fx = hx + (k - 1.5) * 0.100
        sblock(f"Finger_{sd}_{k}_a", (0.072, 0.17, 0.115), (fx, -0.37, 1.43), M["skin"], f"finger_{k}.{sd}", e=0.8, res=(20, 14))
        pk = k if s < 0 else 3 - k                               # 0 = kleiner Finger ... 3 = Zeigefinger
        lf = (0.135, 0.165, 0.185, 0.172)[pk]
        wf = (0.064, 0.070, 0.074, 0.072)[pk]
        sblock(f"Finger_{sd}_{k}_b", (wf, 0.115, lf), (fx, -0.435, 1.43 - lf / 2 + 0.010), M["skin"], f"finger_{k}.{sd}", e=0.8, res=(20, 14))
        sblock(f"Knoechel_{sd}_{k}", (wf * 1.02, 0.07, 0.06), (fx, -0.385, 1.505 - 0.004 * pk), M["skin"], f"finger_{k}.{sd}", e=0.8, res=(14, 10))
    sblock(f"Daumen_{sd}", (0.14, 0.24, 0.15), (hx - s * 0.20, -0.33, 1.44), M["skin"], f"thumb.{sd}", e=0.85, rot=(0, s * 0.30, 0), res=(20, 14))
    sblock(f"Daumen_Spitze_{sd}", (0.11, 0.16, 0.11), (hx - s * 0.16, -0.46, 1.47), M["skin"], f"thumb.{sd}", e=0.85, rot=(0, s * 0.30, 0), res=(18, 12))
    sblock(f"Handruecken_{sd}", (0.36, 0.22, 0.22), (hx, -0.10, 1.47), M["skin"], f"hand.{sd}", e=0.6, res=(24, 16))
    blend_merge(f"CHR_Main_Hand_{sd}_Haut", 0.0085, smooth=(0.5, 6))
    merge(f"CHR_Main_Hand_{sd}", origin=f"CHR_Main_Hand_{sd}_Haut")

# ============================================================ Hose (Huefte + Beine verschmolzen, Falten)
sblock("Huefte", (1.05, 0.60, 0.36), (0, 0, 1.40), M["denim"], "pelvis", e=0.55, res=(48, 24))
sblock("Bund", (1.07, 0.62, 0.08), (0, 0, 1.53), M["denim"], "pelvis", e=0.5, res=(48, 12))
for s, sd in ((-1, "L"), (1, "R")):
    lx = s * 0.30
    sblock(f"Bein_{sd}", (0.47, 0.54, 1.20), (lx, 0, 0.82), M["denim"], f"leg.{sd}",
           e=0.55, deform=lambda c: Vector((c.x * (1 + 0.07 * ss(0.1, 0.6, -c.z)), c.y * (1 + 0.06 * ss(0.1, 0.6, -c.z)), c.z)), res=(40, 28))
    px = lx + s * 0.268
    sblock(f"Cargo_{sd}", (0.13, 0.38, 0.42), (px, -0.02, 0.95), M["denim"], f"leg.{sd}", e=0.55, res=(24, 16))
    sblock(f"Cargo_Klappe_{sd}", (0.15, 0.39, 0.13), (px + s * 0.008, -0.02, 1.15), M["denim"], f"leg.{sd}", e=0.55, res=(24, 12))


def pants_post(co, n):
    x, y, z = co.x, co.y, co.z
    d = 0.003 * mnoise.noise(co * 18)
    wob = mnoise.noise(Vector((x * 2, y * 2, z * 1.5)))
    w = ss(0.42, 0.55, z) * (1 - ss(0.75, 0.92, z))                     # Stauchung ueber dem Saum
    d += w * 0.040 * (math.sin(z * 46 + 3 * wob) * 0.5 + 0.5)
    w = ss(0.82, 0.95, z) * (1 - ss(1.1, 1.22, z))                      # Knie
    d += w * 0.014 * math.sin(z * 44 + 2 * wob) * (1 if n.y < 0 else 0.4)
    w = ss(1.12, 1.3, z) * (1 - ss(1.5, 1.62, z))                       # Schritt/Hueftfalten
    d += w * 0.011 * math.sin((abs(x) * 1.0 + z * 0.8) * 34 + 3 * wob)
    return d


SHELL_P = blend_merge("CHR_Main_Pants_Stoff", 0.02, post=pants_post, smooth=(0.55, 7))
# Nahtfaden
for s in (-1, 1):
    bn_ = "leg.L" if s < 0 else "leg.R"
    seam(f"Naht_Cargo_{s}", [(s * 0.59, -0.2, 1.17), (s * 0.59, 0.0, 1.17), (s * 0.59, 0.15, 1.17)], M["seam"], bn_, SHELL_P, r=0.0055, off=0.004)
    seam(f"Naht_Aussen_{s}", [(s * 0.56, 0.0, 1.28), (s * 0.57, 0.0, 0.85), (s * 0.56, 0.0, 0.32)], M["seam"], bn_, SHELL_P, r=0.0055, off=0.004)
    seam(f"Naht_Saum_{s}", ring_pts(s * 0.30, 0.0, 0.31, 0.26, 0.29, n=12, plane="xy"), M["seam"], bn_, SHELL_P, r=0.0055, off=0.004, closed=True)
    seam(f"Naht_Tasche_{s}", [(s * 0.44, -0.28, 1.52), (s * 0.40, -0.31, 1.38), (s * 0.28, -0.325, 1.29), (s * 0.14, -0.32, 1.32)], M["seam"], "pelvis", SHELL_P, r=0.006, off=0.004)
    seam(f"Naht_Tasche2_{s}", [(s * 0.435, -0.28, 1.50), (s * 0.395, -0.31, 1.37), (s * 0.275, -0.325, 1.275), (s * 0.135, -0.32, 1.305)], M["seam"], "pelvis", SHELL_P, r=0.0035, off=0.004)
    for px_, pz_ in ((s * 0.44, 1.50), (s * 0.14, 1.32), (s * 0.59, 1.17)):                                    # Nieten
        seam(f"Niete_{s}_{pz_}", [(px_, -0.30 if abs(px_) < 0.5 else -0.1, pz_), (px_ + 0.002, -0.30 if abs(px_) < 0.5 else -0.1, pz_)], M["metal"], "pelvis", SHELL_P, r=0.013, off=0.006)
    seam(f"Bundschlaufe_{s}_a", [(s * 0.20, -0.31, 1.59), (s * 0.20, -0.325, 1.53), (s * 0.20, -0.31, 1.48)], M["denim"], "pelvis", SHELL_P, r=0.016, off=0.008)
    seam(f"Bundschlaufe_{s}_b", [(s * 0.47, -0.27, 1.59), (s * 0.47, -0.29, 1.53), (s * 0.47, -0.27, 1.48)], M["denim"], "pelvis", SHELL_P, r=0.016, off=0.008)
seam("Hose_Hosenschlitz", [(0, -0.31, 1.50), (0, -0.325, 1.38), (0.05, -0.32, 1.30), (0.10, -0.305, 1.25)], M["seam"], "pelvis", SHELL_P, r=0.005, off=0.004)
seam("Hose_Knopf", [(0, -0.325, 1.505), (0.002, -0.325, 1.505)], M["metal"], "pelvis", SHELL_P, r=0.022, off=0.007)
for s in (-1, 1):
    ell(f"Cargo_Knopf_{s}", (0.03, 0.03, 0.03), (s * (0.30 + 0.268 + 0.07), -0.02, 1.13), M["metal"], "leg.L" if s < 0 else "leg.R", seg=12, rings=8)
merge("CHR_Main_Pants", origin="CHR_Main_Pants_Stoff")

# ============================================================ Schuhe / Rucksack (ausgelagert in Funktionen)
build_shoes(M, **PARAMS.get("shoes", {}))
build_backpack(M)
