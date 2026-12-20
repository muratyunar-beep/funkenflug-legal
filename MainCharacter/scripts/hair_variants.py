"""Haar-Varianten (werden per exec im Namensraum von build_character.py ausgefuehrt).
Auswahl ueber Umgebungsvariable HAIR_VARIANT = 1 | 2 | 3

 1  Sculpt:      EINE dichte Kalotte, wenige grosse Pinselstriche als Verschiebungsfelder (laenglich, Spitze laeuft aus), Remesh.
 2  Loft:        Handmodellierte Straehnen: Querschnittsringe entlang einer der Schaedelkruemmung folgenden Spine (breit, flach-oval,
                spitz auslaufend), Subdivision Surface, KEIN Remesh -> saubere, einzeln lesbare Straehnen auf glatter Kappe.
 3  Voronoi:     Kalotte in laengliche Bueschel-Zellen zerlegt (gewichtetes anisotropes Voronoi), jede Zelle wird ein gewoelbter,
                gerichteter Buschel mit Kerben dazwischen, wenige Spitzen als Akzent, Remesh.
"""
import os

HV = int(os.environ.get("HAIR_VARIANT", "1"))
hrng = random.Random(7)
HC = Vector((0, 0.10, HZ + 0.30))
HAX = (0.62, 0.54, 0.60)
UP = Vector((0, 0, 1))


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
    if out.y < -0.30:                               # Stirn: wellige Haarkante ueber den Brauen
        out.z = max(out.z, 0.07 - 0.10 * abs(math.sin(out.x * 7.5 + 0.8)) ** 0.8 - 0.02 * math.cos(out.x * 21))
        out.y = max(out.y, -0.58)
    return out


def smax(vals, p=12.0):
    vals = [v for v in vals if v > 1e-4]
    if not vals:
        return 0.0
    m = max(vals)
    return m + math.log(sum(math.exp(p * (v - m)) for v in vals)) / p


def ellipsoid_n(d):
    a, b, c = HAX
    return Vector((d.x * a, d.y * b, d.z * c)).normalized()


def dir_of(co):
    a, b, c = HAX
    d = Vector((co.x / a, co.y / b, max(co.z, 0.0) / c))
    return d.normalized() if d.length > 1e-6 else Vector((0, 0, 1))


def side_pieces(tight=True):
    sblock("Haar_Basis_Hinten", (1.12, 0.70, 0.80), (0, 0.27, HZ + 0.12), M["hair"], "head", e=0.8, res=(40, 24))
    for s in (-1, 1):
        sblock(f"Haar_Basis_Seite_{s}", (0.34, 0.66, 0.50), (s * 0.50, 0.06, HZ + 0.30), M["hair"], "head", e=0.8, res=(24, 16))
        sblock(f"Haar_Nacken_{s}", (0.34, 0.30, 0.30), (s * 0.30, 0.50, HZ - 0.30), M["hair"], "head", e=0.8, res=(24, 16))


# ----------------------------------------------------------------------------- Variante 1: Sculpt-Striche
# (theta, phi[deg], psi[deg], Laenge, halbe Breite, Hoehe)  - von Hand gesetzt, bewusst asymmetrisch
STROKES = [
    (0.12, 30, 25, 0.95, 0.30, 0.40), (0.40, 215, -35, 1.00, 0.26, 0.46), (0.38, -55, 55, 0.80, 0.24, 0.34),
    (0.55, 115, 15, 1.00, 0.30, 0.38), (0.62, -5, -25, 0.85, 0.22, 0.44), (0.70, 165, 40, 0.75, 0.20, 0.36),
    (0.85, 70, 0, 0.90, 0.26, 0.32), (0.88, 250, 10, 0.85, 0.24, 0.30), (0.78, -100, 70, 0.60, 0.18, 0.26),
    (0.95, 20, -10, 0.55, 0.10, 0.42), (1.00, 165, 15, 0.55, 0.10, 0.38), (0.80, -150, -20, 0.50, 0.11, 0.36),
    (1.12, -130, 35, 0.50, 0.20, 0.13), (1.10, -100, -25, 0.55, 0.22, 0.12), (1.12, -72, 30, 0.50, 0.20, 0.13), (1.10, -45, -20, 0.50, 0.19, 0.12),
    (1.35, 0, 0, 0.60, 0.22, 0.20), (1.35, 180, 0, 0.60, 0.22, 0.22), (1.15, 90, 0, 0.75, 0.30, 0.24), (1.20, 125, -10, 0.65, 0.22, 0.20),
]


def stroke_val(d, S):
    c, t, b, L, W, H, curve = S
    if d.dot(c) <= 0:
        return 0.0
    U, w = d.dot(t), d.dot(b)
    w = w - curve * U * U
    u = U / L
    if u < -0.6 or u > 1.0:
        return 0.0
    rise = ss(-0.6, 0.0, u) if u < 0 else (1.0 - u) ** 1.15
    wid = W * (1.0 - 0.62 * max(u, 0.0))
    q = w / (1.25 * wid)
    if abs(q) >= 1:
        return 0.0
    return H * rise * (1 - q * q) ** 1.4


def build_v1():
    strokes = []
    for (th, ph, psi, L, W, H) in STROKES:
        c, t, b = frame(th, math.radians(ph), math.radians(psi))
        strokes.append((c, t, b, L, W, H, hrng.uniform(-0.25, 0.25)))

    def deform(co):
        base = cap_base(co)
        d = dir_of(co)
        Hh = smax([stroke_val(d, S) for S in strokes])
        return hairline(base + ellipsoid_n(d) * Hh)
    sblock("Haar_Basis_Oben", (HAX[0] * 2, HAX[1] * 2, HAX[2] * 2), HC, M["hair"], "head", e=0.8, deform=deform, res=(170, 100))
    side_pieces()
    blend_merge("CHR_Main_Hair_Masse", 0.02, smooth=(0.5, 7))
    return merge("CHR_Main_Hair", origin="CHR_Main_Hair_Masse")


# ----------------------------------------------------------------------------- Variante 2: gelofteste Straehnen + Subdivision
def spine(th, ph, psi, L, lift, flick, curl, n=13):
    c, t, b = frame(th, ph, psi)
    d, tt = c.copy(), t.copy()
    step = L / (n - 1)
    pts = []
    for k in range(n):
        s = k / (n - 1)
        k_rad = 0.93 + lift * math.sin(math.pi * s * 0.85) + flick * s ** 3
        pos = HC + Vector((HAX[0] * d.x, HAX[1] * d.y, HAX[2] * d.z)) * k_rad
        pos.z = max(pos.z, HZ - 0.05)
        pts.append(pos)
        bb = d.cross(tt)
        tt = (tt + bb * curl * step).normalized()
        tt = (tt - d * tt.dot(d)).normalized()
        d = (d + tt * step).normalized()
    return pts


def loft_lock(name, pts, W, T):
    bm = bmesh.new()
    n = len(pts)
    rings = []
    seg = 12
    for k, p in enumerate(pts):
        s = k / (n - 1)
        tg = (pts[min(k + 1, n - 1)] - pts[max(k - 1, 0)]).normalized()
        out = (p - HC).normalized()
        a = tg.cross(out)
        a = a.normalized() if a.length > 1e-4 else Vector((1, 0, 0))
        bn = a.cross(tg).normalized()
        prof = (1.0 - s ** 2.2) ** 0.75 * (0.62 + 0.38 * ss(0.0, 0.22, s)) * (0.97 if k < n - 1 else 0.0)
        ring = []
        for j in range(seg):
            an = 2 * math.pi * j / seg
            ring.append(bm.verts.new(p + a * (math.cos(an) * W * prof) + bn * (math.sin(an) * T * prof * (1.0 if math.sin(an) > 0 else 0.7))))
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


# (theta, phi, psi, Laenge, lift, flick, curl, halbe Breite)  Winkel in Grad
LOCKS = [
    (0.10, 20, 30, 1.00, 0.16, 0.22, 0.4, 0.17), (0.35, 150, -20, 1.05, 0.14, 0.25, -0.5, 0.19), (0.40, -60, 50, 0.90, 0.12, 0.20, 0.3, 0.16),
    (0.55, 95, 10, 1.15, 0.14, 0.18, 0.6, 0.20), (0.62, -10, -30, 1.00, 0.13, 0.22, -0.4, 0.17), (0.70, 200, 35, 0.95, 0.12, 0.20, 0.5, 0.16),
    (0.85, 60, -15, 1.10, 0.10, 0.18, 0.3, 0.19), (0.90, 250, 20, 1.05, 0.10, 0.16, -0.3, 0.18), (0.80, -120, 60, 0.75, 0.10, 0.14, 0.4, 0.15),
    (1.00, 15, 0, 0.80, 0.08, 0.30, 0.5, 0.10), (1.05, 170, 10, 0.75, 0.08, 0.28, -0.5, 0.10),
    (1.10, -128, 35, 0.60, 0.05, 0.10, 0.3, 0.15), (1.08, -98, -30, 0.65, 0.05, 0.10, -0.3, 0.16), (1.10, -70, 30, 0.60, 0.05, 0.10, 0.3, 0.15), (1.08, -42, -25, 0.60, 0.05, 0.10, -0.2, 0.14),
    (1.30, 5, 0, 0.75, 0.06, 0.12, 0.2, 0.17), (1.30, 178, 0, 0.75, 0.06, 0.12, -0.2, 0.17), (1.20, 90, 0, 0.90, 0.07, 0.14, 0.3, 0.20), (1.25, 130, -10, 0.80, 0.07, 0.14, 0.2, 0.17),
]


def build_v2():
    sblock("Haar_Basis_Oben", (HAX[0] * 2 * 0.93, HAX[1] * 2 * 0.93, HAX[2] * 2 * 0.93), HC, M["hair"], "head", e=0.8,
           deform=lambda co: hairline(cap_base(co)), res=(64, 40))
    side_pieces()
    for i, (th, ph, psi, L, lift, flick, curl, W) in enumerate(LOCKS):
        pts = spine(th, math.radians(ph), math.radians(psi), L * 1.1, lift * 1.9 + 0.05, flick * 1.6, curl)
        loft_lock(f"Straehne_{i}", pts, W * 1.15, W * 1.15)
    return merge("CHR_Main_Hair", origin="Haar_Basis_Oben")


# ----------------------------------------------------------------------------- Variante 3: Voronoi-Bueschel
def build_v3():
    seeds = []
    tries = 0
    while len(seeds) < 17 and tries < 5000:
        tries += 1
        th, ph = hrng.uniform(0.05, 1.45), hrng.uniform(0, 2 * math.pi)
        if th > 1.0 and -2.3 < ph < -0.8:
            continue
        c, t, b = frame(th, ph, hrng.uniform(-1.1, 1.1))
        if any((c - q[0]).length < 0.5 for q in seeds):
            continue
        h = hrng.uniform(0.20, 0.42) * (1.0 if th < 0.9 else 0.65)
        seeds.append((c, t, b, hrng.uniform(0.34, 0.60), hrng.uniform(0.20, 0.32), h))
    for k in range(9):                                                                     # Randzellen: kein Absatz am Kalottenrand
        c, t, b = frame(1.55, 2 * math.pi * k / 9 + 0.2, hrng.uniform(-0.5, 0.5))
        if not (c.y < -0.5):
            seeds.append((c, t, b, 0.5, 0.3, 0.10))
    for ph_deg, psi in ((-128, 0.5), (-100, -0.3), (-72, 0.4), (-44, -0.4)):          # niedrige Stirnbuschel
        c, t, b = frame(1.1, math.radians(ph_deg), psi)
        seeds.append((c, t, b, 0.40, 0.22, 0.12))
    spikes = []
    for th, ph, psi in ((0.95, 20, 0), (1.0, 165, 10), (0.7, 110, -15), (0.85, -25, 20)):
        c, t, b = frame(th, math.radians(ph), math.radians(psi))
        spikes.append((c, t, b, 0.55, 0.10, hrng.uniform(0.30, 0.42), 0.0))

    def deform(co):
        base = cap_base(co)
        d = dir_of(co)
        ds = []
        for (c, t, b, La, Wa, h) in seeds:
            if d.dot(c) < -0.1:
                ds.append((9.0, 0.0, 0.0))
                continue
            u, w = (d - c).dot(t) / La, (d - c).dot(b) / Wa
            ds.append((math.hypot(u, w), h, u))
        o = sorted(ds, key=lambda x: x[0])
        d1, h1, u1 = o[0]
        gap = o[1][0] - d1
        Hh = h1 * (1 - min(1.0, d1 / 1.25) ** 2) * ss(0.0, 0.30, gap) ** 0.8 * (0.8 + 0.2 * max(-1.0, min(1.0, u1 + 0.5)))
        Hh = smax([Hh] + [stroke_val(d, S) for S in spikes])
        return hairline(base + ellipsoid_n(d) * Hh)
    sblock("Haar_Basis_Oben", (HAX[0] * 2, HAX[1] * 2, HAX[2] * 2), HC, M["hair"], "head", e=0.8, deform=deform, res=(170, 100))
    side_pieces()
    blend_merge("CHR_Main_Hair_Masse", 0.02, smooth=(0.5, 6))
    return merge("CHR_Main_Hair", origin="CHR_Main_Hair_Masse")


HAIR = {1: build_v1, 2: build_v2, 3: build_v3}[HV]()
