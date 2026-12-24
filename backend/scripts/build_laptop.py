"""Open laptop - detailed representative educational model (original geometry)."""
from __future__ import annotations

import math

from model_kit import (
    Builder, CHIP, COPPER, DARK_GLASS, GOLD, GUNMETAL, HOT, PCB, SCREEN, SILVER, STEEL,
    box, cyl, merge, move, plate_xy, plate_xz, plate_yz, ring_xy, ring_xz, rot, sphere, torus, tube,
)

DECK = 0.159  # top surface of the base deck


def _fan(cx, cz, R, hub_r, blades, y=0.112):
    parts = [
        torus(R - 0.022, 0.026, cx, y, cz, axis="y", major_sections=40, minor_sections=10),
        cyl(hub_r, 0.05, cx, y, cz, axis="y", sections=28),
        cyl(hub_r * 0.45, 0.062, cx, y, cz, axis="y", sections=20),
    ]
    length = R - hub_r - 0.01
    for k in range(blades):
        a = 2 * math.pi * k / blades
        blade = box(length, 0.02, 0.052, x=hub_r + 0.004 + length / 2, y=0.0, z=0.0)
        rot(blade, 0.62, [1, 0, 0])
        rot(blade, a, [0, 1, 0])
        parts.append(move(blade, cx, y, cz))
    return parts


def build_laptop(profile: dict | None = None, slug: str = "laptop"):
    p = profile or {}
    b = Builder()
    bezel = float(p.get("bezel", 0.10))
    has_notch = bool(p.get("notch", False))
    has_trackpoint = bool(p.get("trackpoint", False))
    has_buttons = bool(p.get("buttons", False))
    tp_w, tp_d = p.get("trackpad", (1.12, 0.62))
    panel_w = 3.18 - 2 * bezel
    panel_h = 1.92 - 2 * bezel

    # ---- chassis: bottom tray, perimeter rim, inset deck, side ports and feet
    chassis = [
        plate_xz(3.22, 2.14, 0.05, 0.10, y=0.035),
        ring_xz(3.3, 2.2, 0.09, 0.10, 0.08, y=0.105),
        plate_xz(3.16, 2.06, 0.024, 0.05, y=0.147),
    ]
    for z, d, h in [(-0.55, 0.09, 0.032), (-0.38, 0.09, 0.032), (-0.12, 0.15, 0.05), (0.10, 0.16, 0.048)]:
        chassis.append(plate_yz(d, h, 0.022, min(h, d) * 0.42, x=1.654, y=0.105, z=z))
    for z, d, h in [(-0.30, 0.09, 0.032), (-0.10, 0.09, 0.032)]:
        chassis.append(plate_yz(d, h, 0.022, 0.014, x=-1.654, y=0.105, z=z))
    chassis.append(cyl(0.024, 0.026, -1.658, 0.105, 0.42, axis="x", sections=24))
    for sx in (-1.35, 1.35):
        for sz in (-0.85, 0.85):
            chassis.append(cyl(0.07, 0.026, sx, 0.0, sz, axis="y", sections=24))
    # rear exhaust vent slots, bottom service screws and port tongues
    for i in range(12):
        chassis.append(box(0.14, 0.008, 0.02, -0.55, 0.075 + i * 0.011, 1.10))
    for sx, sz in ((-1.45, -0.9), (1.45, -0.9), (-1.45, 0.9), (1.45, 0.9), (0.0, 1.0), (0.0, -1.0)):
        chassis.append(cyl(0.022, 0.008, sx, 0.008, sz, axis="y", sections=12))
    for z in (-0.55, -0.38, -0.12, 0.10):
        chassis.append(box(0.02, 0.018, 0.09, 1.664, 0.105, z))
    chassis += [
        box(0.04, 0.02, 1.0, 1.60, 0.155, 0.55),   # side vent grille strip
        box(0.04, 0.02, 0.42, -1.60, 0.155, 0.55),
    ]
    b.add("chassis", merge(chassis), SILVER)

    # ---- screen lid: shell, rear bulge, display bezel, webcam and bumpers
    lid = [
        plate_xy(3.3, 2.04, 0.055, 0.10, y=1.17, z=-1.085),
        plate_xy(3.22, 1.96, 0.022, 0.07, y=1.17, z=-1.114),
        ring_xy(3.2, 1.94, 0.03, 0.07, bezel, y=1.17, z=-1.047),
        cyl(0.022, 0.014, 0.0, 2.085, -1.04, sections=24),
        cyl(0.012, 0.008, 0.0, 2.085, -1.031, sections=20),
        torus(0.024, 0.005, 0.0, 2.085, -1.031, major_sections=24, minor_sections=6),
        cyl(0.006, 0.008, -0.09, 2.085, -1.032, sections=10),
        cyl(0.006, 0.008, 0.09, 2.085, -1.032, sections=10),
        sphere(0.02, -1.25, 2.06, -1.03, subdiv=2),
        sphere(0.02, 1.25, 2.06, -1.03, subdiv=2),
        torus(0.115, 0.008, 0.0, 1.22, -1.132, major_sections=36, minor_sections=6),   # rear emblem ring
        plate_xy(0.10, 0.03, 0.005, 0.012, y=1.22, z=-1.134),
        box(1.4, 0.012, 0.02, 0.0, 0.19, -1.09),
    ]
    for hx in (-1.05, 1.05):
        lid.append(ring_xy(0.24, 0.10, 0.024, 0.04, 0.03, x=hx, y=0.19, z=-1.03))
    if has_notch:
        lid.append(plate_xy(0.30, 0.064, 0.02, 0.02, x=0.0, y=1.17 + panel_h / 2 - 0.026, z=-1.039))
    b.add("screen_lid", merge(lid), SILVER)

    # ---- display panel: thin panel plus active layer set inside the bezel
    b.add("display_panel", merge([
        plate_xy(panel_w, panel_h, 0.012, 0.035, y=1.17, z=-1.058),
        plate_xy(panel_w - 0.08, panel_h - 0.08, 0.005, 0.03, y=1.17, z=-1.049),
    ]), SCREEN)

    # ---- hinge: two barrels with knuckles and mounts
    hinge = []
    for hx in (-1.05, 1.05):
        hinge += [
            cyl(0.058, 0.5, hx, 0.168, -1.055, axis="x", sections=32),
            cyl(0.068, 0.13, hx - 0.17, 0.168, -1.055, axis="x", sections=28),
            cyl(0.068, 0.13, hx + 0.17, 0.168, -1.055, axis="x", sections=28),
            box(0.56, 0.032, 0.18, hx, 0.128, -0.99),
        ]
    b.add("hinge", merge(hinge), GUNMETAL)

    # ---- keyboard: function row, five staggered key rows and a wide space bar
    keys = []
    U = 0.2
    GAP = 0.018
    X0 = -1.42

    def _key_row(z, units, depth=0.166, height=0.012):
        out = []
        x = X0
        for units_w in units:
            w = units_w * U - GAP
            cx_ = x + units_w * U / 2
            out.append(plate_xz(w, depth, height, 0.028, x=cx_, y=DECK + 0.007, z=z))
            out.append(plate_xz(w * 0.8, depth * 0.74, 0.006, 0.022, x=cx_, y=DECK + 0.014, z=z))
            x += units_w * U
        return out

    keys += _key_row(-0.86, [1.2] + [1] * 12 + [0.8], depth=0.112, height=0.010)
    keys += _key_row(-0.665, [1] * 12 + [2])
    keys += _key_row(-0.4725, [1.5] + [1] * 11 + [1.5])
    keys += _key_row(-0.28, [1.75] + [1] * 11 + [1.25])
    keys += _key_row(-0.0875, [2.25] + [1] * 10 + [1.75])
    keys += _key_row(0.105, [1.25, 1, 1, 1.25, 5.25, 1.25, 1, 1, 0.5, 0.5, 0.5])
    if has_trackpoint:
        keys += [
            cyl(0.030, 0.012, -0.132, DECK + 0.020, -0.184, axis="y", sections=20),
            cyl(0.024, 0.022, -0.132, DECK + 0.032, -0.184, axis="y", sections=20),
            cyl(0.012, 0.006, -0.132, DECK + 0.046, -0.184, axis="y", sections=14),
        ]
    if has_buttons:
        keys += [plate_xz(0.14, 0.05, 0.008, 0.015, x=-0.14, y=DECK + 0.006, z=0.262),
                 plate_xz(0.14, 0.05, 0.008, 0.015, x=0.01, y=DECK + 0.006, z=0.262),
                 plate_xz(0.14, 0.05, 0.008, 0.015, x=0.16, y=DECK + 0.006, z=0.262)]
    b.add("keyboard", merge(keys), CHIP)

    # ---- trackpad: inset pad with a surrounding trim ring
    tp_z = 0.60 if has_buttons else 0.62
    b.add("trackpad", merge([
        plate_xz(tp_w, tp_d, 0.008, 0.06, y=DECK + 0.005, z=tp_z),
        ring_xz(tp_w + 0.06, tp_d + 0.06, 0.006, 0.07, 0.03, y=DECK + 0.001, z=tp_z),
        box(tp_w, 0.004, 0.006, 0.0, DECK + 0.0095, tp_z - tp_d / 2 - 0.005),
    ]), DARK_GLASS)

    # ---- speakers: grille strips with perforation marks
    spk = []
    for sx in (-1.48, 1.48):
        spk.append(plate_xz(0.12, 1.36, 0.006, 0.04, x=sx, y=DECK + 0.003, z=0.05))
        for i in range(38):
            spk.append(cyl(0.010, 0.007, sx, DECK + 0.006, -0.6 + i * 0.036, axis="y", sections=10))
        spk.append(plate_xz(0.10, 0.2, 0.05, 0.02, x=sx, y=0.095, z=-0.55))
        spk.append(torus(0.062, 0.012, sx, 0.125, -0.55, major_sections=28, minor_sections=8))
        spk.append(cyl(0.05, 0.016, sx, 0.128, -0.55, axis="y", sections=24))
        spk.append(cyl(0.022, 0.024, sx, 0.138, -0.55, axis="y", sections=16))
    b.add("speakers", merge(spk), GUNMETAL)

    # ---- battery: three pouch cells, management board and cable
    bat = [
        plate_xz(0.88, 0.70, 0.046, 0.045, x=-0.94, y=0.098, z=0.60),
        plate_xz(0.88, 0.70, 0.046, 0.045, x=0.0, y=0.098, z=0.60),
        plate_xz(0.88, 0.70, 0.046, 0.045, x=0.94, y=0.098, z=0.60),
        plate_xz(0.24, 0.46, 0.006, 0.03, x=-0.94, y=0.124, z=0.60),
        plate_xz(0.24, 0.46, 0.006, 0.03, x=0.0, y=0.124, z=0.60),
        plate_xz(0.24, 0.46, 0.006, 0.03, x=0.94, y=0.124, z=0.60),
        plate_xz(0.10, 0.26, 0.016, 0.02, x=0.47, y=0.126, z=0.36),
        box(0.62, 0.006, 0.05, x=-0.94, y=0.122, z=0.27),
        box(0.62, 0.006, 0.05, x=0.0, y=0.122, z=0.27),
        box(0.62, 0.006, 0.05, x=0.94, y=0.122, z=0.27),
        tube([(0.47, 0.128, 0.30), (0.46, 0.128, 0.05), (0.30, 0.12, -0.27)], 0.013, sections=10),
        box(0.05, 0.016, 0.06, 0.44, 0.138, 0.28),
        box(0.05, 0.016, 0.06, 0.51, 0.138, 0.38),
        box(0.06, 0.012, 0.03, 0.47, 0.138, 0.44),
        tube([(0.47, 0.13, 0.34), (0.47, 0.13, 0.48), (0.36, 0.13, 0.55), (0.30, 0.13, 0.72)], 0.007, sections=8),
        tube([(0.49, 0.13, 0.34), (0.49, 0.13, 0.50), (0.38, 0.13, 0.57), (0.32, 0.13, 0.76)], 0.007, sections=8),
    ]
    for cx in (-0.94, 0.0, 0.94):
        bat += [box(0.72, 0.008, 0.014, cx, 0.123, 0.40), box(0.72, 0.008, 0.014, cx, 0.123, 0.80),
                box(0.014, 0.008, 0.47, cx - 0.32, 0.123, 0.60), box(0.014, 0.008, 0.47, cx + 0.32, 0.123, 0.60)]
    b.add("battery", merge(bat), GUNMETAL)

    # ---- motherboard: PCB with power stages, connectors, passives and ICs
    mb = [plate_xz(2.12, 0.70, 0.014, 0.03, x=0.19, y=0.088, z=-0.62)]
    for i in range(5):
        mb.append(box(0.065, 0.05, 0.065, -0.85 + i * 0.085, 0.118, -0.86))
    for cx in (-0.42, -0.35, -0.28):
        mb.append(cyl(0.02, 0.046, cx, 0.118, -0.86, axis="y", sections=18))
    mb += [
        box(0.18, 0.052, 0.06, -0.72, 0.121, -0.935),
        box(0.14, 0.052, 0.06, -0.50, 0.121, -0.935),
        box(0.16, 0.03, 0.05, 0.55, 0.11, -0.295),
        box(0.20, 0.028, 0.04, 0.25, 0.11, -0.955),
        box(0.03, 0.02, 0.215, -0.635, 0.105, -0.36),
        box(0.07, 0.022, 0.05, 0.95, 0.104, -0.46),
        box(0.07, 0.022, 0.05, -0.78, 0.104, -0.42),
        plate_xz(0.10, 0.08, 0.012, 0.01, x=1.06, y=0.101, z=-0.40),
        plate_xz(0.09, 0.07, 0.012, 0.01, x=1.06, y=0.101, z=-0.32),
        plate_xz(0.08, 0.08, 0.012, 0.01, x=0.38, y=0.101, z=-0.56),
        plate_xz(0.07, 0.06, 0.012, 0.01, x=-0.62, y=0.101, z=-0.34),
        cyl(0.018, 0.012, -0.82, 0.10, -0.32, axis="y", sections=16),
        cyl(0.018, 0.012, 1.20, 0.10, -0.32, axis="y", sections=16),
        cyl(0.018, 0.012, 1.20, 0.10, -0.92, axis="y", sections=16),
        ring_xz(0.30, 0.20, 0.016, 0.022, 0.012, x=-0.82, y=0.104, z=-0.55),
        ring_xz(0.30, 0.20, 0.016, 0.022, 0.012, x=1.12, y=0.104, z=-0.86),
        plate_xz(0.70, 0.06, 0.032, 0.012, x=0.58, y=0.108, z=-0.36),
        plate_xz(0.70, 0.06, 0.032, 0.012, x=0.58, y=0.108, z=-0.19),
        plate_xz(0.62, 0.05, 0.028, 0.012, x=-0.32, y=0.108, z=-0.25),
    ]
    # dense SMD network and small IC packages around the board
    smd_specs = [
        (-0.76, -0.78, 0.05, 0.035, 0.010), (-0.66, -0.76, 0.03, 0.05, 0.010),
        (-0.36, -0.84, 0.05, 0.035, 0.010), (-0.26, -0.80, 0.035, 0.05, 0.010),
        (-0.14, -0.90, 0.06, 0.03, 0.010), (-0.05, -0.86, 0.04, 0.04, 0.012),
        (0.24, -0.90, 0.05, 0.035, 0.010), (0.33, -0.86, 0.035, 0.05, 0.010),
        (0.42, -0.82, 0.055, 0.035, 0.012), (0.52, -0.90, 0.04, 0.04, 0.010),
        (0.64, -0.82, 0.05, 0.05, 0.012), (0.78, -0.88, 0.06, 0.03, 0.010),
        (0.92, -0.62, 0.05, 0.04, 0.010), (1.04, -0.60, 0.035, 0.05, 0.010),
        (1.12, -0.52, 0.05, 0.035, 0.010), (1.16, -0.38, 0.04, 0.04, 0.010),
        (0.86, -0.48, 0.03, 0.05, 0.010), (0.96, -0.44, 0.05, 0.03, 0.010),
        (-0.80, -0.46, 0.045, 0.035, 0.010), (-0.70, -0.40, 0.03, 0.05, 0.010),
        (-0.80, -0.68, 0.04, 0.04, 0.010), (0.28, -0.76, 0.03, 0.03, 0.010),
        (0.36, -0.74, 0.04, 0.03, 0.010), (0.74, -0.62, 0.05, 0.035, 0.010),
        (0.20, -0.52, 0.035, 0.035, 0.010), (-0.24, -0.50, 0.03, 0.04, 0.010),
    ]
    for mx, mz, mw, md, mh in smd_specs:
        mb.append(box(mw, mh, md, mx, 0.095 + mh / 2, mz))
    for cx in (-0.62, -0.48, -0.34, 0.44, 0.72, 0.98):
        mb.append(cyl(0.014, 0.03, cx, 0.110, -0.92, axis="y", sections=10))
    mb += [
        cyl(0.034, 0.012, 0.90, 0.101, -0.90, axis="y", sections=24),      # CMOS coin cell
        torus(0.038, 0.004, 0.90, 0.101, -0.90, major_sections=24, minor_sections=6),
        plate_xz(0.24, 0.18, 0.008, 0.012, x=1.18, y=0.103, z=-0.50),       # Wi-Fi module
        plate_xz(0.11, 0.10, 0.007, 0.012, x=1.18, y=0.112, z=-0.50),
        box(0.04, 0.006, 0.05, 1.28, 0.111, -0.58),
        cyl(0.014, 0.01, 1.06, 0.105, -0.50, axis="y", sections=10),
        tube([(1.10, 0.113, -0.54), (0.60, 0.118, -0.80), (0.20, 0.120, -0.92)], 0.006, sections=8),
        tube([(1.10, 0.113, -0.46), (0.62, 0.118, -0.72), (0.24, 0.120, -0.86)], 0.006, sections=8),
        tube([(0.34, 0.105, -0.93), (0.10, 0.120, -0.96), (-0.40, 0.135, -0.99)], 0.010, sections=8),
        box(0.26, 0.012, 0.05, -0.20, 0.100, -0.96),
    ]
    b.add("motherboard", merge(mb), PCB)

    # ---- processor and graphics chip: substrate plus heat spreader
    b.add("cpu", merge([
        plate_xz(0.30, 0.30, 0.014, 0.02, x=-0.55, y=0.101, z=-0.60),
        plate_xz(0.22, 0.22, 0.02, 0.03, x=-0.55, y=0.118, z=-0.60),
        plate_xz(0.16, 0.16, 0.008, 0.02, x=-0.55, y=0.131, z=-0.60),
        box(0.03, 0.005, 0.03, -0.66, 0.136, -0.71),
    ] + [cyl(0.009, 0.006, -0.55 + dx_, 0.136, -0.60 + dz_, sections=8)
         for dx_, dz_ in ((-0.062, -0.062), (0.062, -0.062), (-0.062, 0.062), (0.062, 0.062))]), CHIP)
    b.add("gpu", merge([
        plate_xz(0.28, 0.26, 0.014, 0.02, x=0.02, y=0.101, z=-0.62),
        plate_xz(0.20, 0.18, 0.018, 0.025, x=0.02, y=0.116, z=-0.62),
        plate_xz(0.075, 0.10, 0.012, 0.016, x=0.165, y=0.108, z=-0.66),
        plate_xz(0.075, 0.10, 0.012, 0.016, x=0.165, y=0.108, z=-0.54),
        plate_xz(0.075, 0.10, 0.012, 0.016, x=-0.125, y=0.108, z=-0.66),
        plate_xz(0.075, 0.10, 0.012, 0.016, x=-0.125, y=0.108, z=-0.54),
        box(0.025, 0.004, 0.025, -0.07, 0.127, -0.71),
    ]), CHIP)

    # ---- memory: two SO-DIMM sticks with chips
    ram = []
    for rz in (-0.44, -0.27):
        ram.append(plate_xz(0.62, 0.15, 0.012, 0.015, x=0.58, y=0.103, z=rz))
        for cx in (0.37, 0.51, 0.65, 0.79):
            ram.append(plate_xz(0.115, 0.105, 0.010, 0.014, x=cx, y=0.114, z=rz))
        for k in range(9):
            ram.append(box(0.04, 0.004, 0.010, 0.292, 0.111, rz - 0.056 + k * 0.014))
        ram.append(box(0.03, 0.006, 0.02, 0.885, 0.110, rz + 0.045))
    b.add("ram", merge(ram), PCB)

    # ---- solid-state drive: M.2 module with two packages and label
    ssd = [
        plate_xz(0.60, 0.20, 0.010, 0.02, x=-0.32, y=0.108, z=-0.36),
        plate_xz(0.17, 0.14, 0.008, 0.014, x=-0.46, y=0.117, z=-0.36),
        plate_xz(0.17, 0.14, 0.008, 0.014, x=-0.20, y=0.117, z=-0.36),
        plate_xz(0.13, 0.10, 0.004, 0.01, x=-0.33, y=0.123, z=-0.36),
        plate_xz(0.09, 0.09, 0.007, 0.012, x=-0.59, y=0.116, z=-0.36),
        box(0.20, 0.004, 0.11, -0.33, 0.126, -0.36),
    ]
    for k in range(8):
        ssd.append(box(0.04, 0.004, 0.010, -0.062, 0.111, -0.415 + k * 0.015))
    ssd.append(cyl(0.016, 0.012, -0.02, 0.111, -0.36, axis="y", sections=12))
    b.add("ssd", merge(ssd), GUNMETAL)

    # ---- cooling fans: two axial fans with shrouds, hubs and pitched blades
    fan = _fan(-1.17, -0.70, 0.25, 0.08, 11, y=0.115)
    fan += _fan(1.04, -0.78, 0.19, 0.062, 9, y=0.112)
    for cx, cz, rr in ((-1.17, -0.70, 0.25), (1.04, -0.78, 0.19)):
        for dx_, dz_ in ((-rr * 1.06, -rr * 1.06), (rr * 1.06, -rr * 1.06), (-rr * 1.06, rr * 1.06), (rr * 1.06, rr * 1.06)):
            fan.append(cyl(0.022, 0.06, cx + dx_, 0.115, cz + dz_, axis="y", sections=12))
        fan.append(cyl(0.03, 0.012, cx, 0.148, cz, axis="y", sections=12))
    fan += [
        tube([(-0.98, 0.142, -0.52), (-0.72, 0.120, -0.44), (-0.55, 0.108, -0.58)], 0.006, sections=8),
        tube([(0.88, 0.140, -0.64), (0.62, 0.115, -0.58), (0.48, 0.105, -0.64)], 0.006, sections=8),
    ]
    b.add("cooling_fan", merge(fan), GUNMETAL)

    # ---- heat pipes: copper tubes from both chips to the fan shrouds
    pipes = [
        tube([(-0.55, 0.131, -0.60), (-0.95, 0.131, -0.63), (-1.17, 0.131, -0.70)], 0.019, sections=12),
        tube([(0.02, 0.131, -0.62), (-0.30, 0.131, -0.74), (-0.80, 0.131, -0.77), (-1.10, 0.131, -0.74)], 0.018, sections=12),
        tube([(0.02, 0.131, -0.62), (0.35, 0.131, -0.84), (0.80, 0.131, -0.86), (1.02, 0.131, -0.80)], 0.018, sections=12),
        plate_xz(0.20, 0.09, 0.012, 0.02, x=-0.55, y=0.128, z=-0.60),
        plate_xz(0.18, 0.08, 0.012, 0.02, x=0.02, y=0.128, z=-0.62),
    ]
    # copper fin stack beside the left fan and pipe clamps
    for i in range(8):
        pipes.append(box(0.34, 0.05, 0.007, -0.90, 0.118, -0.94 + i * 0.022))
    pipes.append(box(0.34, 0.045, 0.20, -0.90, 0.092, -0.86))
    for cx in (-0.80, -1.00):
        pipes.append(box(0.022, 0.03, 0.22, cx, 0.135, -0.70))
    # right fin stack and an extra heat pipe from the GPU to the right fan
    for i in range(8):
        pipes.append(box(0.26, 0.05, 0.007, 1.24, 0.118, -0.95 + i * 0.022))
    pipes.append(box(0.26, 0.045, 0.20, 1.24, 0.092, -0.88))
    pipes.append(tube([(0.20, 0.131, -0.66), (0.55, 0.131, -0.80), (1.00, 0.131, -0.84)], 0.016, sections=10))
    b.add("heat_pipes", merge(pipes), HOT)

    return b.save(slug, scale=p.get("scale"))
