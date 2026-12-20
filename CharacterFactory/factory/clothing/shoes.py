"""Sneaker (links/rechts): Obermaterial, Zwischensohle, Sohle, Panels, Schnuerung, Naehte. Code 1:1 aus dem Legacy-Teil."""
import bpy
from mathutils import Vector
from factory.core.context import ctx
from factory.core.helpers import *  # noqa: F401,F403


def build_shoes(M, stance=0.30):
    """Baut CHR_Main_Shoe_L / _R. stance = seitlicher Abstand der Fussmitte von der Mittelachse."""
    for s, sd in ((-1, "L"), (1, "R")):
        fx = s * stance
        sblock(f"Schuh_Ober_{sd}", (0.57, 1.08, 0.30), (fx, -0.18, 0.24), M["shoe"], f"foot.{sd}", e=0.6, res=(36, 22))
        sblock(f"Schuh_Kappe_{sd}", (0.55, 0.50, 0.32), (fx, -0.60, 0.21), M["shoe"], f"foot.{sd}", e=0.85, res=(32, 20))
        sblock(f"Schuh_Kragen_{sd}", (0.60, 0.36, 0.15), (fx, 0.19, 0.38), M["shoe"], f"foot.{sd}", e=0.65, res=(28, 16))
        sblock(f"Schuh_Ferse_{sd}", (0.56, 0.30, 0.30), (fx, 0.30, 0.25), M["shoe"], f"foot.{sd}", e=0.7, res=(24, 16))
        sblock(f"Schuh_Zunge_{sd}", (0.34, 0.14, 0.34), (fx, -0.24, 0.43), M["shoe"], f"foot.{sd}", e=0.6, rot=(-0.5, 0, 0), res=(20, 14))
        SHELL_S = blend_merge(f"CHR_Main_Shoe_{sd}_Ober", 0.013, smooth=(0.5, 6))
        sblock(f"Schuh_Zuglasche_{sd}", (0.13, 0.07, 0.17), (fx, 0.50, 0.40), M["shoe"], f"foot.{sd}", e=0.7, res=(16, 12))
        sblock(f"Sohle_Zwischen_{sd}", (0.60, 1.17, 0.062), (fx, -0.20, 0.155), M["rubber_w"], f"foot.{sd}", e=0.4, res=(40, 12))
        sblock(f"Schuh_Gummikappe_{sd}", (0.54, 0.22, 0.16), (fx, -0.72, 0.15), M["rubber_w"], f"foot.{sd}", e=0.7, res=(28, 16))
        sblock(f"Sohle_{sd}", (0.62, 1.20, 0.13), (fx, -0.20, 0.065), M["sole"], f"foot.{sd}", e=0.38, res=(100, 16))
        ridges(ctx.CUR[-1], 0.0045, 72, axis_scale=(1.0, 0.52))                            # Sohlenrillen (Profilkante)
        for k in range(3):                                                             # gekreuzte Schnuerung
            y0, y1 = -0.30 - k * 0.09, -0.30 - (k + 1) * 0.09
            z0, z1 = 0.44 - k * 0.028, 0.44 - (k + 1) * 0.028
            curve(f"Kreuz_{sd}_{k}_a", [(fx - 0.17, y0, z0 - 0.02), (fx, (y0 + y1) / 2 + 0.01, (z0 + z1) / 2 + 0.014), (fx + 0.17, y1, z1 - 0.02)], 0.016, M["cord"], f"foot.{sd}")
            curve(f"Kreuz_{sd}_{k}_b", [(fx + 0.17, y0, z0 - 0.02), (fx, (y0 + y1) / 2 + 0.01, (z0 + z1) / 2 + 0.014), (fx - 0.17, y1, z1 - 0.02)], 0.016, M["cord"], f"foot.{sd}")
        for sx_ in (-1, 1):
            seam(f"Panel_Seite_{sd}_{sx_}", [(fx + sx_ * 0.30, -0.50, 0.19), (fx + sx_ * 0.31, -0.22, 0.28), (fx + sx_ * 0.31, 0.12, 0.31), (fx + sx_ * 0.285, 0.34, 0.25)], M["shoe2"], f"foot.{sd}", SHELL_S, r=0.05, off=0.007)
            seam(f"Panel_Schnuerband_{sd}_{sx_}", [(fx + sx_ * 0.20, -0.58, 0.30), (fx + sx_ * 0.205, -0.32, 0.43), (fx + sx_ * 0.20, -0.04, 0.47)], M["shoe2"], f"foot.{sd}", SHELL_S, r=0.03, off=0.008)
        seam(f"Panel_Ferse_{sd}", [(fx - 0.255, 0.36, 0.23), (fx, 0.485, 0.31), (fx + 0.255, 0.36, 0.23)], M["shoe2"], f"foot.{sd}", SHELL_S, r=0.055, off=0.007)
        seam(f"Panel_Kappe_{sd}", [(fx - 0.27, -0.45, 0.17), (fx, -0.63, 0.29), (fx + 0.27, -0.45, 0.17)], M["shoe2"], f"foot.{sd}", SHELL_S, r=0.03, off=0.007)
        seam(f"Naht_Sohle_{sd}", ring_pts(fx, -0.20, 0.16, 0.285, 0.56, n=14, plane="xy"), M["stitch_shoe"], f"foot.{sd}", SHELL_S, r=0.0055, off=0.004, closed=True)
        seam(f"Naht_Ferse_{sd}", [(fx - 0.25, 0.34, 0.20), (fx, 0.47, 0.30), (fx + 0.25, 0.34, 0.20)], M["stitch_shoe"], f"foot.{sd}", SHELL_S, r=0.0055, off=0.004)
        for k in range(4):
            zy = 0.44 - k * 0.028
            curve(f"Senkel_{sd}_{k}", [(fx - 0.17, -0.30 - k * 0.09, zy - 0.03), (fx, -0.28 - k * 0.09, zy + 0.01), (fx + 0.17, -0.30 - k * 0.09, zy - 0.03)],
                  0.024, M["cord"], f"foot.{sd}")
            for ss_ in (-1, 1):
                sblock(f"Oese_{sd}_{k}_{ss_}", (0.045, 0.03, 0.03), (fx + ss_ * 0.19, -0.30 - k * 0.09, zy - 0.04), M["metal"], f"foot.{sd}", e=0.9, res=(10, 8))
        seam(f"Naht_Kappe_{sd}", [(fx - 0.26, -0.48, 0.20), (fx - 0.12, -0.60, 0.34), (fx + 0.12, -0.60, 0.34), (fx + 0.26, -0.48, 0.20)], M["stitch_shoe"], f"foot.{sd}", SHELL_S, r=0.006, off=0.004)
        for sx_ in (-1, 1):
            seam(f"Naht_Seite_{sd}_{sx_}", [(fx + sx_ * 0.30, -0.40, 0.17), (fx + sx_ * 0.31, -0.05, 0.27), (fx + sx_ * 0.30, 0.30, 0.22)], M["stitch_shoe"], f"foot.{sd}", SHELL_S, r=0.006, off=0.004)
        sblock(f"Schleife_{sd}", (0.22, 0.07, 0.06), (fx, -0.62, 0.40), M["cord"], f"foot.{sd}", e=0.7, res=(14, 10))
        merge(f"CHR_Main_Shoe_{sd}", origin=f"CHR_Main_Shoe_{sd}_Ober")
