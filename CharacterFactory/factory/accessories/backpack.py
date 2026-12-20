"""Rucksack mit Gurten, Taschen, Schnallen, Reissverschluessen. Code 1:1 aus dem Legacy-Teil."""
import bpy
from mathutils import Vector
from factory.core.context import ctx
from factory.core.helpers import *  # noqa: F401,F403


def build_backpack(M):
    """Baut CHR_Main_Backpack (Bone-Gruppe: chest)."""
    sblock("Hauptfach", (0.88, 0.44, 1.12), (0, 0.55, 2.0), M["nylon"], "chest", e=0.45, res=(40, 26))
    sblock("Frontfach", (0.70, 0.16, 0.55), (0, 0.80, 1.72), M["nylon"], "chest", e=0.5, res=(28, 18))
    sblock("Klappe", (0.82, 0.17, 0.34), (0, 0.79, 2.28), M["nylon"], "chest", e=0.5, res=(28, 16))
    sblock("Griff", (0.28, 0.06, 0.06), (0, 0.55, 2.60), M["nylon"], "chest", e=0.8, res=(16, 10))
    for s in (-1, 1):
        sblock(f"Seitentasche_{s}", (0.17, 0.32, 0.55), (s * 0.52, 0.57, 1.68), M["nylon"], "chest", e=0.55, res=(24, 16))
        sblock(f"Gurt_vorn_{s}", (0.10, 0.035, 0.92), (s * 0.33, -0.326, 2.12), M["nylon"], "chest", e=0.4, res=(12, 24))
        sblock(f"Gurt_Schulter_{s}", (0.10, 0.68, 0.075), (s * 0.33, 0.0, 2.61), M["nylon"], "chest", e=0.5, res=(12, 24))
        sblock(f"Gurt_hinten_{s}", (0.10, 0.035, 0.7), (s * 0.33, 0.34, 2.2), M["nylon"], "chest", e=0.4, res=(12, 20))
    sblock("Bag_Boden", (0.88, 0.47, 0.09), (0, 0.55, 1.46), M["nylon"], "chest", e=0.45, res=(28, 12))
    sblock("Bag_Deckel", (0.90, 0.47, 0.11), (0, 0.55, 2.55), M["nylon"], "chest", e=0.45, res=(28, 12))
    for s in (-1, 1):
        sblock(f"Gurt_Polster_{s}", (0.14, 0.05, 0.64), (s * 0.33, -0.338, 2.30), M["nylon"], "chest", e=0.45, res=(12, 20))
    SHELL_B = blend_merge("CHR_Main_Backpack_Stoff", 0.02, smooth=(0.5, 5))
    seam("Bag_Naht_Klappe", [(-0.38, 1.0, 2.14), (0, 1.0, 2.11), (0.38, 1.0, 2.14), (0.40, 1.0, 2.28), (0.38, 1.0, 2.43), (0, 1.0, 2.45), (-0.38, 1.0, 2.43), (-0.40, 1.0, 2.28)],
         M["stitch_bag"], "chest", SHELL_B, r=0.005, off=0.004, closed=True)
    seam("Bag_Naht_Frontfach", [(-0.31, 1.0, 1.52), (0, 1.0, 1.48), (0.31, 1.0, 1.52), (0.33, 1.0, 1.74), (0.31, 1.0, 1.96), (0, 1.0, 1.99), (-0.31, 1.0, 1.96), (-0.33, 1.0, 1.74)],
         M["stitch_bag"], "chest", SHELL_B, r=0.005, off=0.004, closed=True)
    for zz_ in (1.60, 1.68, 1.76):                                          # Befestigungsschlaufen (Gurtband) auf dem Frontfach
        seam(f"Bag_Schlaufe_{zz_}", [(-0.25, 1.0, zz_), (0, 1.0, zz_ + 0.004), (0.25, 1.0, zz_)], M["nylon"], "chest", SHELL_B, r=0.014, off=0.008)
    seam("Bag_Reissverschluss", [(-0.28, 1.0, 1.90), (0, 1.0, 1.91), (0.28, 1.0, 1.90)], M["metal"], "chest", SHELL_B, r=0.007, off=0.003)
    seam("Bag_Reissverschluss_Haupt", [(-0.40, 0.72, 2.52), (-0.2, 0.9, 2.50), (0.2, 0.9, 2.50), (0.40, 0.72, 2.52)], M["metal"], "chest", SHELL_B, r=0.007, off=0.003)
    for s_ in (-1, 1):
        seam(f"Bag_Naht_Seitentasche_{s_}", [(s_ * 0.66, 0.44, 1.50), (s_ * 0.66, 0.57, 1.44), (s_ * 0.66, 0.70, 1.50), (s_ * 0.66, 0.72, 1.68), (s_ * 0.66, 0.70, 1.88), (s_ * 0.66, 0.57, 1.93), (s_ * 0.66, 0.44, 1.88), (s_ * 0.66, 0.42, 1.68)],
             M["stitch_bag"], "chest", SHELL_B, r=0.005, off=0.004, closed=True)
        for dx in (-0.032, 0.032):
            seam(f"Bag_Naht_Gurtschulter_{s_}_{dx}", [(s_ * 0.33 + dx, -0.28, 2.66), (s_ * 0.33 + dx, 0.0, 2.67), (s_ * 0.33 + dx, 0.28, 2.66)], M["stitch_bag"], "chest", SHELL_B, r=0.004, off=0.003)
            seam(f"Bag_Naht_Gurtvorn_{s_}_{dx}", [(s_ * 0.33 + dx, -0.38, 2.50), (s_ * 0.33 + dx, -0.38, 2.12), (s_ * 0.33 + dx, -0.38, 1.76)], M["stitch_bag"], "chest", SHELL_B, r=0.004, off=0.003)
    for s in (-1, 1):
        sblock(f"Schnalle_{s}", (0.11, 0.05, 0.14), (s * 0.2, 0.885, 2.14), M["metal"], "chest", e=0.5, res=(16, 12))
        sblock(f"Gurt_Schnalle_{s}", (0.12, 0.05, 0.09), (s * 0.33, -0.348, 1.72), M["metal"], "chest", e=0.5, res=(16, 12))
    sblock("Bag_Zuglasche_Front", (0.03, 0.025, 0.08), (0.27, 0.905, 1.86), M["metal"], "chest", e=0.6, res=(10, 8))
    sblock("Bag_Zuglasche_Haupt", (0.03, 0.025, 0.07), (0.17, 0.915, 2.46), M["metal"], "chest", e=0.6, res=(10, 8))
    for s_ in (-1, 1):
        sblock(f"Bag_Klappenband_{s_}", (0.085, 0.028, 0.34), (s_ * 0.2, 0.893, 2.00), M["nylon"], "chest", e=0.4, res=(12, 16))
        sblock(f"Bag_Klappenband_Ende_{s_}", (0.085, 0.03, 0.05), (s_ * 0.2, 0.895, 1.83), M["metal"], "chest", e=0.5, res=(12, 8))
        sblock(f"Bag_Kompressionsband_{s_}", (0.03, 0.40, 0.055), (s_ * 0.614, 0.57, 1.82), M["nylon"], "chest", e=0.4, res=(10, 20))
        sblock(f"Bag_Kompressionsschnalle_{s_}", (0.04, 0.075, 0.07), (s_ * 0.628, 0.46, 1.82), M["metal"], "chest", e=0.5, res=(10, 10))
        sblock(f"Gurt_Versteller_{s_}", (0.12, 0.045, 0.06), (s_ * 0.33, -0.352, 2.30), M["metal"], "chest", e=0.5, res=(12, 10))
    merge("CHR_Main_Backpack", origin="CHR_Main_Backpack_Stoff")
