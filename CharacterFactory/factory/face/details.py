"""Gesichts-Feindetails als echte Geometrie: Wimpern, einzelne Brauenhaare, Traenenkarunkel, Ohrmuschel-Reliefs,
Zahnfugen, zusaetzliche Sommersprossen. Wird nach dem Aufbau von Kopf/Augen/Mund aufgerufen."""
import math
import random

import bpy
from mathutils import Vector
from factory.core.context import ctx
from factory.core.helpers import curve, ell, merge, ring_pts, seam, sblock


def build_face_details(M, L, only_freckles=False):
    """L: Layout-Werte als dict (P, A, EK, HZ, FY, HW, MZ_C)."""
    P, A, EK, HZ, FY, HW, MZ_C = L["P"], L["A"], L["EK"], L["HZ"], L["FY"], L["HW"], L["MZ_C"]
    rng = random.Random(404)
    k = EK
    head = bpy.data.objects["CHR_Main_Head"]

    for s, sd in (() if only_freckles else ((-1, "L"), (1, "R"))):
        ex, ey, ez = P(s * 0.133, -0.232, 0.01)
        # --- Wimpern: gebogene feine Haare entlang der oberen Lidlinie, aussen laenger
        for i in range(12):
            u = -0.80 + 1.70 * i / 11 + rng.uniform(-0.02, 0.02)
            v = u * s                                           # >0 = zur Schlaefe
            arc = 1 - u * u
            bx_ = ex + u * 0.176 * k
            bz_ = ez + 0.02 + (0.19 * k - 0.02 - 0.045) * arc
            by_ = ey - 0.052 - 0.018 * arc - 0.012
            ln = (0.016 + 0.026 * max(v, 0.0) + rng.uniform(-0.003, 0.003)) * (0.9 + 0.2 * arc)
            dx = s * (0.008 + 0.040 * max(v, -0.2)) + rng.uniform(-0.003, 0.003)
            tip = (bx_ + dx, by_ - 0.016, bz_ + ln * 0.8)
            mid = (bx_ + dx * 0.35, by_ - 0.016, bz_ + ln * 0.55)
            curve(f"Wimper_{sd}_{i}", [(bx_, by_, bz_), mid, tip], 0.0058, M["lash"], f"lid_upper.{sd}")
        # --- untere Wimpern (kurz, fein)
        for i in range(5):
            u = -0.5 + 1.0 * i / 4
            arc = 1 - u * u
            bx_ = ex + u * 0.170 * k
            bz_ = ez - 0.015 - (0.12 * k) * arc
            by_ = ey - 0.060 - 0.010 * arc
            curve(f"WimperU_{sd}_{i}", [(bx_, by_, bz_), (bx_ + s * 0.006, by_ - 0.008, bz_ - 0.016), (bx_ + s * 0.016 * (u * s + 1), by_ - 0.012, bz_ - 0.03)], 0.0030, M["lash"], f"lid_upper.{sd}")
        merge(f"CHR_Main_Lashes_{sd}")
        # --- Traenenkarunkel (rosa Punkt im inneren Augenwinkel)
        ell(f"Karunkel_{sd}", A(0.012, 0.008, 0.016), (ex - s * 0.118, ey - 0.050, ez - 0.012), M["tongue"], f"eye.{sd}", seg=12, rings=8)
        merge(f"CHR_Main_Caruncle_{sd}")

        # --- einzelne Brauenhaare (Fell-Look) entlang der bestehenden Brauenform
        bx, by, bz = P(s * 0.138, -0.262, 0.145 + (0.015 if s > 0 else 0))
        pts = [(bx - 0.15, by - 0.02, bz - 0.02), (bx - 0.06, by - 0.03, bz + 0.022), (bx + 0.06, by - 0.03, bz + 0.026), (bx + 0.15, by - 0.02, bz - 0.012)]
        if s < 0:
            pts = [(bx - 0.15, by - 0.02, bz - 0.012), (bx - 0.06, by - 0.03, bz + 0.030), (bx + 0.06, by - 0.03, bz + 0.018), (bx + 0.15, by - 0.02, bz - 0.026)]
        # Innenseite der Braue = Richtung Nase
        for i in range(70):
            t = rng.random()
            seg = min(int(t * 3), 2)
            f = t * 3 - seg
            p0, p1 = Vector(pts[seg]), Vector(pts[seg + 1])
            pos = p0.lerp(p1, f)
            tap = 0.45 + 0.55 * math.sin(math.pi * min(max(t, 0.03), 0.97)) ** 0.6
            pos.z += rng.uniform(-0.028, 0.028) * tap
            pos.y -= 0.030 * tap + 0.004
            inner = (t < 0.5) if s > 0 else (t > 0.5)
            along = (p1 - p0).normalized()
            if s > 0:
                flow = along
            else:
                flow = along
            out_dir = Vector((s, 0, 0))
            hair_dir = (Vector((-s * 0.0, 0, 0)) + out_dir * (0.7 if ((t * (1 if s > 0 else -1)) is not None) else 0))
            # Fliessrichtung: von der Nasenseite nach aussen, innen leicht nach oben, aussen leicht nach unten
            frac_out = (t if s > 0 else 1 - t)
            dirv = Vector((s * 0.85, -0.05, 0.55 - 1.0 * frac_out)).normalized()
            ln = 0.045 + 0.02 * rng.random()
            a = pos
            b = pos + dirv * ln * 0.5 + Vector((0, -0.004, 0.003))
            c = pos + dirv * ln + Vector((0, -0.006, 0.0))
            curve(f"Brauenhaar_{sd}_{i}", [tuple(a), tuple(b), tuple(c)], 0.0036, M["brow"], f"brow.{sd}")
        merge(f"CHR_Main_BrowHair_{sd}")

        # --- Ohr: Helix-Rand und Gegenleiste als Relief auf der Kopfhaut
        ox = s * (HW / 2 + 0.058)
        helix = [(ox, 0.04 + 0.062 * math.cos(a), HZ - 0.04 + 0.092 * math.sin(a)) for a in [math.radians(d) for d in range(-40, 250, 29)]]
        seam(f"Ohr_Helix_{sd}", helix, M["skin"], "head", head, r=0.0095, off=0.004)
        anti = [(ox - s * 0.01, 0.045 + 0.030 * math.cos(a), HZ - 0.035 + 0.052 * math.sin(a)) for a in [math.radians(d) for d in range(10, 330, 40)]]
        seam(f"Ohr_Gegenleiste_{sd}", anti, M["skin"], "head", head, r=0.0075, off=0.004)
        merge(f"CHR_Main_EarRelief_{sd}")

    # --- Zahnfugen (feine dunkle Linien zwischen den oberen Zaehnen)
    for i, x in enumerate(() if only_freckles else (-0.15, -0.095, -0.032, 0.032, 0.095, 0.15)):
        y = FY + 0.003 + 0.020 * (x / 0.18) ** 2 - 0.0035
        curve(f"Zahnfuge_{i}", [(x, y, MZ_C - 0.026 + 0.021), (x, y - 0.0005, MZ_C - 0.026), (x, y, MZ_C - 0.026 - 0.020)], 0.0017, M["mouth"], "head")
    if not only_freckles:
        merge("CHR_Main_TeethLines")

    # --- Sommersprossen: per Raycast auf die echte Kopfoberflaeche gesetzt (Wangen unter den Augen + Nasenruecken), flach, rotbraun
    from mathutils import Vector as V
    fr = random.Random(909)
    inv = head.matrix_world.inverted()
    n = tries = 0
    while n < 150 and tries < 4000:
        tries += 1
        sx = fr.choice((-1, 1))
        if fr.random() < 0.18:                                  # Nasenruecken
            x, z = fr.uniform(-0.06, 0.06), fr.uniform(-0.08, 0.01)
        else:                                                   # Wangen
            x, z = sx * fr.uniform(0.09, 0.255), fr.uniform(-0.145, -0.035)
        wx, wz = x * 1.75, HZ + z * 1.85
        origin = inv @ V((wx, FY - 0.6, wz))
        hit, loc, nor, _ = head.ray_cast(origin, V((0, 1, 0)))
        if not hit:
            continue
        r = fr.uniform(0.0030, 0.0062)
        o = ell(f"Sommersprosse2_{n}", (r, r * 0.35, r * 0.95), tuple(head.matrix_world @ loc - V((0, 0.0004, 0))), M["freckle"], "head", seg=8, rings=6)
        n += 1
    merge("CHR_Main_Freckles2")
