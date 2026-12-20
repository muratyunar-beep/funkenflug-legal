"""Frisur (Variante 2 - gelofteste Straehnen auf glatter Grundkappe, verbindliche Grundlage).

Handmodellierte Straehnen: Querschnittsringe (breit-oval, spitz auslaufend) entlang einer Spine, die zuerst der Schaedelkruemmung
folgt und sich zur Spitze hin abhebt (lift/flick). Subdivision Surface je Straehne, danach leichtes Remesh/Glaetten, damit die
Straehnen weich mit der Grundkappe verschmelzen.  Wird per exec im Namensraum von build_character.py ausgefuehrt.
"""
hrng = random.Random(7)
HC = Vector((0, 0.10, HZ + 0.30))
HAX = (0.68, 0.60, 0.72)
TOP_Z = 4.70


def frame(th, ph, psi):
    c = Vector((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)))
    south = Vector((math.cos(th) * math.cos(ph), math.cos(th) * math.sin(ph), -math.sin(th)))
    east = Vector((-math.sin(ph), math.cos(ph), 0))
    t = south * math.cos(psi) + east * math.sin(psi)
    return c, t, c.cross(t)


def cap_base(co, k=1.0):
    f_ = ss(0.0, -0.30, co.z)                       # untere Haelfte schmiegt sich an den Kopf
    return Vector((co.x * k * (1 - 0.17 * f_), co.y * k * (1 - (0.22 if co.y < 0 else 0.10) * f_), co.z * k if co.z > 0 else co.z * 0.75 * k))


def hairline(out):
    """Stirn teilweise frei: Haarkante mittig hoch, zu den Schlaefen hin tiefer."""
    if out.y < -0.30:
        cen = 1.0 - ss(0.05, 0.50, abs(out.x))
        out.z = max(out.z, 0.20 - 0.02 * cen * 0 - 0.17 * (1 - cen) * abs(math.sin(out.x * 6.0 + 0.6)) ** 0.8 - 0.03 * math.cos(out.x * 17) * (1 - cen * 0.5))
        out.y = max(out.y, -0.58)
    return out


def spine(th, ph, psi, L, lift, flick, curl, n=14):
    c, t, b = frame(th, ph, psi)
    for _ in range(14):
        d, tt = c.copy(), t.copy()
        step = L / (n - 1)
        pts = []
        for k in range(n):
            s = k / (n - 1)
            k_rad = 0.99 + lift * math.sin(math.pi * s * 0.85) + flick * s ** 3
            pos = HC + Vector((HAX[0] * d.x, HAX[1] * d.y, HAX[2] * d.z)) * k_rad
            pos.z = max(pos.z, HZ - 0.05)
            if pos.y < -0.22 and abs(pos.x) < 0.40:                              # nie vor/unter die Brauen: Augen bleiben frei
                pos.z = max(pos.z, HZ + 0.42)
                pos.y = max(pos.y, FY - 0.06)
            pts.append(pos)
            bb = d.cross(tt)
            tt = (tt + bb * curl * step).normalized()
            tt = (tt - d * tt.dot(d)).normalized()
            d = (d + tt * step).normalized()
        if max(p.z for p in pts) <= TOP_Z:
            break
        flick *= 0.85
        lift *= 0.92
    return pts


def loft_lock(name, pts, W, T, pointed=False):
    bm = bmesh.new()
    ph0, ph1 = hrng.uniform(0, 6.28), hrng.uniform(0, 6.28)
    n = len(pts)
    rings = []
    seg = 16
    for k, p in enumerate(pts):
        s = k / (n - 1)
        tg = (pts[min(k + 1, n - 1)] - pts[max(k - 1, 0)]).normalized()
        out = (p - HC).normalized()
        a = tg.cross(out)
        a = a.normalized() if a.length > 1e-4 else Vector((1, 0, 0))
        bn = a.cross(tg).normalized()
        flare = 1.0 + 0.45 * (1.0 - ss(0.0, 0.25, s))                       # breiter Ansatz -> geht ins Grundvolumen ueber
        prof = (1.0 - s ** 2.3) ** (0.62 if pointed else 0.5) * (0.78 + 0.22 * ss(0.0, 0.22, s))      # breites Band, weich auslaufende Spitze
        prof *= flare * (1.0 + 0.10 * math.sin(s * 5.0 + ph0) + 0.05 * math.sin(s * 9.0 + ph1)) * (0.97 if k < n - 1 else 0.0)
        ring = []
        for j in range(seg):
            an = 2 * math.pi * j / seg
            gr = 1.0 + 0.075 * math.cos(4 * an + ph0) * ss(0.08, 0.35, s)            # Haarfurchen entlang der Straehne
            ring.append(bm.verts.new(p + a * (math.cos(an) * W * prof * gr) + bn * (math.sin(an) * T * prof * gr * (1.0 if math.sin(an) > 0 else 0.7) - 0.22 * W * prof * math.cos(an) ** 2)))
        rings.append(ring)
    apex = bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * 0.03)
    for k in range(len(rings) - 1):
        for j in range(seg):
            r0, r1 = rings[k], rings[k + 1]
            try:
                bm.faces.new((r0[j], r0[(j + 1) % seg], r1[(j + 1) % seg], r1[j]))
            except ValueError:
                pass
    for j in range(seg):
        try:
            bm.faces.new((rings[-1][j], rings[-1][(j + 1) % seg], apex))
        except ValueError:
            pass
    try:
        bm.faces.new(list(reversed(rings[0])))
    except ValueError:
        pass
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    md = o.modifiers.new("Subsurf", "SUBSURF")
    md.levels = md.render_levels = 2
    return finish(o, M["hair"], "head")


# (theta, phi[deg], psi[deg], Laenge, lift, flick, curl, halbe Breite, spitz)  - von Hand gesetzt, bewusst asymmetrisch.
# phi: -90 = vorn, 90 = hinten, 0 = rechts (+x), 180 = links.  psi 0 = nach unten am Schaedel, +-90 = seitlich entlang.
LOCKS = [
    # Krone: lange, unterschiedlich breite Straehnen, Spitzen nach oben/zur Seite
    (0.18, 205, 20, 1.45, 0.10, 0.45, 0.10, 0.100, False),
    (0.38, -15, -60, 1.00, 0.09, 0.40, -0.15, 0.066, False),      # zentrale Strähne: ~20 % schlanker, Haken entfernt
    (0.33, -52, -22, 0.80, 0.08, 0.34, 0.20, 0.048, True),         # in 3 unterschiedliche Strähnen aufgeteilt
    (0.44, 12, -85, 0.70, 0.08, 0.30, 0.15, 0.040, False),
    (0.45, 100, 15, 1.60, 0.09, 0.28, 0.4, 0.14, False),
    (0.52, -155, 65, 1.25, 0.10, 0.40, 0.05, 0.09, False),
    (0.70, 35, 5, 1.45, 0.08, 0.50, -0.4, 0.13, False),
    (0.80, 175, 10, 1.30, 0.08, 0.42, 0.5, 0.11, True),
    # Hinterkopf / Nacken: ruhiger, tiefer fallend, unterschiedlich lang
    (1.00, 250, 5, 1.40, 0.05, 0.18, 0.3, 0.14, False),
    (0.98, 62, -5, 1.60, 0.05, 0.22, -0.4, 0.15, False),
    (1.22, 100, 0, 1.15, 0.03, 0.12, 0.2, 0.14, True),
    (1.20, 155, 10, 0.95, 0.04, 0.14, -0.2, 0.12, False),
    # Seiten ueber den Ohren: Spitzen nach aussen
    (1.25, 5, 0, 0.95, 0.04, 0.30, 0.3, 0.11, True),
    (1.28, 183, 0, 0.85, 0.04, 0.26, -0.3, 0.10, False),
    # Stirn: Straehnen laufen seitlich ueber den Haaransatz, Stirnmitte bleibt teilweise frei
    (0.96, -125, 70, 0.95, 0.12, 0.42, 0.4, 0.062, True),
    (0.94, -104, -40, 0.80, 0.11, 0.36, -0.3, 0.075, False),
    (0.97, -82, 60, 1.05, 0.12, 0.44, 0.5, 0.068, False),
    (0.95, -60, -65, 0.75, 0.11, 0.38, -0.4, 0.058, True),
    (1.00, -40, 50, 0.70, 0.10, 0.34, 0.3, 0.064, False),
    # gezielte Akzente: Spitzen nach oben/seitlich
    (0.55, 62, 40, 0.80, 0.12, 0.60, 0.0, 0.11, True),
    (0.72, -125, -50, 0.75, 0.12, 0.55, 0.0, 0.10, True),
    # Hinterkopf: weitere, unterschiedlich lange Straehnen, wachsen aus dem Grundvolumen
    (0.85, 40, 8, 1.00, 0.05, 0.20, 0.3, 0.085, False),
    (0.88, 135, -10, 0.90, 0.05, 0.18, -0.3, 0.075, True),
    (1.05, 80, 6, 1.20, 0.04, 0.16, 0.2, 0.095, False),
    (1.12, 125, -8, 0.80, 0.04, 0.14, -0.3, 0.07, False),
    (1.10, 55, 12, 0.85, 0.04, 0.15, 0.3, 0.08, True),
    # kleine, unregelmaessige Straehnen: Hinterkopf aufbrechen (bewusst nicht spiegelsymmetrisch)
    (0.60, 75, 25, 0.70, 0.07, 0.22, 0.3, 0.038, False),
    (0.66, 118, -30, 0.55, 0.07, 0.30, -0.2, 0.034, True),
    (0.92, 95, 15, 0.62, 0.05, 0.16, 0.4, 0.040, False),
    (0.78, 150, 20, 0.80, 0.06, 0.20, -0.3, 0.042, False),
    (0.95, 28, -20, 0.58, 0.05, 0.24, 0.2, 0.036, True),
    (1.08, 112, 30, 0.50, 0.04, 0.14, -0.2, 0.034, False),
    (0.72, 240, -15, 0.72, 0.06, 0.18, 0.3, 0.040, False),
    (1.02, 165, -25, 0.48, 0.04, 0.20, 0.3, 0.032, True),
]
# Unterlage: breite, flache Straehnen unter den grossen (Staffelung / Tiefe)
for th_, ph_, psi_, L_, W_ in ((0.55, 20, 10, 0.8, 0.13), (0.65, 95, -10, 0.9, 0.14), (0.60, 160, 15, 0.8, 0.12), (0.75, 230, -8, 0.9, 0.13), (0.85, 60, 5, 0.9, 0.12), (0.95, 130, -5, 0.8, 0.13),
                               (0.70, -30, 15, 0.7, 0.11), (1.10, 20, 0, 0.7, 0.11), (1.12, 200, 0, 0.7, 0.12)):
    LOCKS.append((th_, ph_, psi_, L_, 0.015, 0.06, 0.15, W_, False))
# feine Spitzen / einzelne lose Haare (sehr schmal, spitz) fuer die Silhouette
for th_, ph_, psi_ in ():
    LOCKS.append((th_, ph_, psi_, 0.75, 0.10, 0.45, 0.25, 0.022, True))
_lr = random.Random(77)                                  # zweite, dichte Lage duenner Straehnen (Staffelung/Tiefe)
for _ in range(0):
    th_, ph_ = _lr.uniform(0.3, 1.2), _lr.uniform(-170, 190)
    if -170 < ph_ < -10 and th_ < 1.1:
        continue
    LOCKS.append((th_, ph_, _lr.uniform(-60, 60), _lr.uniform(0.4, 0.7), _lr.uniform(0.03, 0.07), _lr.uniform(0.05, 0.18), _lr.uniform(-0.4, 0.4), _lr.uniform(0.045, 0.07), _lr.random() < 0.25))
_fr = random.Random(33)
for _ in range(0):                                   # schmale Fuellstraehnen zwischen den grossen
    th_ = _fr.uniform(0.35, 1.05)
    ph_ = _fr.uniform(-170, 190)
    if -170 < ph_ < -10 and th_ < 1.1:
        continue
    LOCKS.append((th_, ph_, _fr.uniform(-55, 55), _fr.uniform(0.6, 0.95), 0.06, _fr.uniform(0.18, 0.34), _fr.uniform(-0.4, 0.4), _fr.uniform(0.040, 0.058), _fr.random() < 0.4))


# ---- Referenz-Frisur: dichte Masse kurzer, kraeftiger, spitzer Buescheln (Crown nach oben/aussen, Pony seitlich, Seiten/Nacken nach unten)
SPIKY = True
LOCKS = []
_sr = random.Random(2024)
def _add(n, th, ph, L, lift, flick, W, psi=(-40, 40), pointed=True, curl=0.25):
    for _ in range(n):
        LOCKS.append((_sr.uniform(*th), _sr.uniform(*ph), _sr.uniform(*psi), _sr.uniform(*L), lift * _sr.uniform(0.8, 1.2), flick * _sr.uniform(0.8, 1.2), _sr.uniform(-curl, curl), _sr.uniform(*W), pointed))
# ---- Referenz-Frisur: von Hand gesetzte, geschwungene Buescheln (4 Kontrollpunkte je Bueschel, relativ zur Kopfmitte HZ; x>0 = rechts im Bild)
BLADE = False
REFHAIR = True
LOCKS = []                                   # prozedurale Strähnen nur noch fuer Hinterkopf (unten)
_sr = random.Random(31)
for i in range(9):
    LOCKS.append((_sr.uniform(1.0, 1.3), 25 + i * 14 + _sr.uniform(-5, 5), _sr.uniform(-10, 10), _sr.uniform(0.4, 0.55), 0.10, 0.30, 0.0, _sr.uniform(0.13, 0.17), True))


for i in range(22):                                   # Deckschicht: dicke, kurze Buescheln, damit die Kappe nicht sichtbar ist (Volumen wie in der Referenz)
    LOCKS.append((_sr.uniform(0.25, 1.05), -95 + i * (360.0 / 22) + _sr.uniform(-8, 8), _sr.uniform(-25, 25), _sr.uniform(0.60, 0.95), 0.07, _sr.uniform(0.20, 0.35), _sr.uniform(-0.35, 0.35), _sr.uniform(0.12, 0.17), True))


for i in range(26):                                   # untere Lage: Seiten/Nacken mit fliessenden Buescheln bedecken (keine sichtbare Kappe)
    LOCKS.append((_sr.uniform(0.95, 1.40), -35 + i * (270.0 / 26) + _sr.uniform(-6, 6), _sr.uniform(-12, 12), _sr.uniform(0.45, 0.72), 0.05, _sr.uniform(0.12, 0.28), _sr.uniform(-0.25, 0.25), _sr.uniform(0.11, 0.16), True))


for i in range(16):                                   # Nacken: unterste Lage
    LOCKS.append((_sr.uniform(1.30, 1.62), 15 + i * (165.0 / 16) + _sr.uniform(-5, 5), _sr.uniform(-8, 8), _sr.uniform(0.35, 0.55), 0.04, _sr.uniform(0.08, 0.2), _sr.uniform(-0.2, 0.2), _sr.uniform(0.12, 0.17), True))


def _mx(pts):
    return [(-x, y, z) for x, y, z in pts]


# (Punkte, halbe Breite, Dicke-Faktor)
HAND = [
    # Stirnpony: dicke Buescheln schwingen ueber die Stirn, Spitzen knapp ueber den Brauen
    ([(0.10, -0.10, 0.90), (0.13, -0.40, 0.80), (0.11, -0.57, 0.60), (0.05, -0.60, 0.42)], 0.17, 0.65),
    ([(-0.10, -0.06, 0.90), (-0.26, -0.33, 0.80), (-0.41, -0.49, 0.62), (-0.48, -0.53, 0.43)], 0.15, 0.65),
    ([(0.22, -0.06, 0.88), (0.35, -0.32, 0.77), (0.45, -0.47, 0.60), (0.48, -0.52, 0.44)], 0.14, 0.65),
    ([(-0.30, 0.00, 0.84), (-0.50, -0.14, 0.70), (-0.59, -0.20, 0.50), (-0.58, -0.22, 0.30)], 0.11, 0.65),
    ([(0.32, 0.00, 0.82), (0.52, -0.14, 0.68), (0.60, -0.20, 0.48), (0.59, -0.22, 0.28)], 0.11, 0.65),
    # Krone: drei grosse, nach oben stehende, leicht gebogene Spitzen
    ([(0.05, 0.00, 0.92), (0.09, 0.00, 1.10), (0.06, 0.02, 1.28), (-0.01, 0.04, 1.30)], 0.16, 0.70),
    ([(-0.20, 0.05, 0.90), (-0.29, 0.05, 1.04), (-0.39, 0.06, 1.16), (-0.50, 0.06, 1.23)], 0.14, 0.70),
    ([(0.28, 0.05, 0.88), (0.38, 0.05, 1.00), (0.49, 0.05, 1.08), (0.60, 0.05, 1.11)], 0.14, 0.70),
    ([(-0.05, 0.22, 0.92), (-0.04, 0.26, 1.08), (-0.10, 0.28, 1.20), (-0.20, 0.30, 1.28)], 0.14, 0.70),
    ([(0.15, 0.20, 0.92), (0.22, 0.24, 1.06), (0.30, 0.26, 1.16), (0.40, 0.27, 1.20)], 0.13, 0.70),
    # Seiten: nach aussen geflippte Spitzen ueber den Ohren
    ([(-0.50, 0.02, 0.60), (-0.64, 0.02, 0.56), (-0.76, 0.02, 0.58), (-0.86, 0.02, 0.68)], 0.13, 0.65),
    ([(0.50, 0.02, 0.60), (0.64, 0.02, 0.56), (0.76, 0.02, 0.58), (0.86, 0.02, 0.68)], 0.13, 0.65),
    # Koteletten-Spitzen
    ([(-0.54, 0.08, 0.42), (-0.62, 0.08, 0.28), (-0.62, 0.08, 0.12), (-0.58, 0.08, -0.02)], 0.085, 0.65),
    ([(0.54, 0.08, 0.42), (0.62, 0.08, 0.28), (0.62, 0.08, 0.12), (0.58, 0.08, -0.02)], 0.085, 0.65),
]


def _crom(P, n=12):
    P = [Vector(p) for p in P]
    ext = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for k in range(n):
        t = k / (n - 1) * (len(P) - 1)
        i = min(int(t), len(P) - 2)
        u = t - i
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return out


def build():
    sblock("Haar_Basis_Oben", (HAX[0] * 2 * 0.99, HAX[1] * 2 * 0.99, HAX[2] * 2 * 0.99), HC, M["hair"], "head", e=0.8,
           deform=lambda co: hairline(cap_base(co)), res=(64, 40))
    sblock("Haar_Basis_Hinten", (1.12, 0.70, 0.80), (0, 0.27, HZ + 0.12), M["hair"], "head", e=0.8, res=(40, 24))
    for s in (-1, 1):
        sblock(f"Haar_Basis_Seite_{s}", (0.34, 0.66, 0.50), (s * 0.50, 0.06, HZ + 0.30), M["hair"], "head", e=0.8, res=(24, 16))
        jr = random.Random(5)
    for j, (cp, Wc, Tc) in enumerate(HAND):
        pts = [Vector((p.x, p.y, HZ + p.z)) for p in _crom(cp)]
        loft_lock(f"Buescheln_{j}", pts, Wc * 1.45, Wc * 1.45 * 0.40, True)
    for i, (th, ph, psi, L, lift, flick, curl, W, pointed) in enumerate(LOCKS):
        L, W, psi = L * jr.uniform(0.9, 1.12), W * jr.uniform(0.85, 1.2), psi + jr.uniform(-12, 12)
        crown = th < 0.9 and not SPIKY
        lift = lift if SPIKY else lift * 2.2 + (0.05 if crown else 0.03)
        flick = flick * (1.0 if SPIKY else 0.42)
        front = -170 < ph < -10 or ph > 350
        if crown:                                   # Krone: kuerzer, steiler, Spitzen heben ab -> Volumen statt Haengen
            L, lift, flick, W = L * 0.85, lift * 1.3, flick * 0.75, W * 1.7
        elif not front and not SPIKY:
            W = W * 1.25                             # Seiten/Hinterkopf: nicht ueber die Ohren/den Nacken haengen
            L = L * 0.72
        pts = spine(th, math.radians(ph), math.radians(psi), L * (1.0 if SPIKY else 0.9), lift, flick, curl * 0.45)
        loft_lock(f"Straehne_{i}", pts, W * 1.3, W * 1.3 * 0.40 * jr.uniform(0.9, 1.1), pointed)      # flacher/breiter: weniger Schlauch
    fl = random.Random(21)                                           # einzelne abstehende Haare (Flyaways)
    for i in range(0):
        th_, ph_ = fl.uniform(0.15, 0.95), fl.uniform(-70, 250)
        if -170 < ph_ < -10 and th_ > 0.7:
            continue
        pts_ = spine(th_, math.radians(ph_), math.radians(fl.uniform(-50, 50)), fl.uniform(0.35, 0.65), 0.12, 0.35, fl.choice((-0.6, 0.6)) * fl.uniform(0.5, 1.0))
        curve(f"Flyaway_{i}", pts_[::2] if len(pts_) > 8 else pts_, 0.0042, M["hair"], "head")
    return merge("CHR_Main_Hair", origin="Haar_Basis_Oben")


HAIR = build()
