"""French-door refrigerator - detailed representative educational model."""
from __future__ import annotations

import math

from model_kit import (
    Builder, ALUMINUM, COPPER, FRIDGE_STEEL, GOLD, GUNMETAL, HOT, PCB, RUBBER, SILVER, STEEL,
    WHITE_PLASTIC, bezier, box, cyl, frustum, merge, move, plate_xy, plate_xz, plate_yz,
    ring_xy, ring_xz, rot, sphere, torus, tube,
)

BACK_Z = -0.36  # centre of the 0.72 m deep cabinet


def _fan_blades(cx, cy, cz, R, hub_r, blades, y_plane=False):
    parts = []
    length = R - hub_r - 0.012
    for k in range(blades):
        a = 2 * math.pi * k / blades
        b = box(length, 0.045, 0.012, x=hub_r + 0.004 + length / 2, y=0.0, z=0.0)
        rot(b, 0.55, [1, 0, 0])
        if y_plane:
            rot(b, a, [0, 1, 0])
        else:
            rot(b, a, [0, 0, 1])
        parts.append(move(b, cx, cy, cz))
    return parts


def _dispenser(parts, dx, dy):
    parts += [
        plate_xy(0.25, 0.35, 0.016, 0.035, x=dx, y=dy, z=0.075),
        plate_xy(0.11, 0.16, 0.014, 0.025, x=dx, y=dy - 0.06, z=0.085),
        plate_xy(0.17, 0.05, 0.012, 0.02, x=dx, y=dy + 0.135, z=0.085),
        ring_xy(0.29, 0.39, 0.012, 0.045, 0.022, x=dx, y=dy, z=0.083),
        plate_xy(0.05, 0.10, 0.010, 0.015, x=dx, y=dy + 0.05, z=0.086),
        box(0.14, 0.014, 0.014, dx, dy + 0.17, 0.083),
        box(0.10, 0.012, 0.010, dx, dy + 0.11, 0.083),
        plate_xz(0.22, 0.05, 0.010, 0.015, x=dx, y=dy - 0.17, z=0.083),
    ]


def _handle_vertical(doors, hx, hy, length, z=0.118):
    doors += [
        cyl(0.017, length, hx, hy, z, axis="y", sections=20),
        cyl(0.013, 0.05, hx, hy - length / 2 + 0.05, z - 0.024, axis="z", sections=16),
        cyl(0.013, 0.05, hx, hy + length / 2 - 0.05, z - 0.024, axis="z", sections=16),
    ]


def _handle_horizontal(doors, hx, hy, length, z=0.118):
    doors += [
        cyl(0.017, length, hx, hy, z, axis="x", sections=20),
        cyl(0.013, 0.05, hx - length / 2 + 0.05, hy, z - 0.024, axis="z", sections=16),
        cyl(0.013, 0.05, hx + length / 2 - 0.05, hy, z - 0.024, axis="z", sections=16),
    ]


def build_fridge(profile: dict | None = None, slug: str = "refrigerator"):
    p = profile or {}
    b = Builder()
    fridge_type = p.get("fridge_type", "french")
    has_dispenser = bool(p.get("dispenser", True))

    # ================= CABINET: hollow rounded shell, back panel, feet, grille ==
    divider_y = -0.17 if fridge_type == "french" else (0.232 if fridge_type == "top" else None)
    cab = [
        ring_xy(0.95, 2.0, 0.72, 0.07, 0.04, y=0.0, z=BACK_Z),
        plate_xy(0.93, 1.98, 0.03, 0.06, y=0.0, z=-0.715),
        plate_xy(0.70, 0.085, 0.03, 0.02, y=-0.955, z=0.005),          # kick plate
    ]
    if divider_y is not None:
        cab.append(plate_xz(0.86, 0.68, 0.03, 0.03, y=divider_y, z=-0.36))
    for i in range(9):
        cab.append(box(0.65, 0.012, 0.016, 0.0, -0.985 + i * 0.009, 0.017))
    for sx in (-0.40, 0.40):
        for sz in (-0.62, -0.10):
            cab.append(cyl(0.036, 0.045, sx, -1.0, sz, axis="y", sections=20))
    cab.append(box(0.62, 0.016, 0.05, 0.0, 1.0, -0.02))
    b.add("cabinet", merge(cab), FRIDGE_STEEL)

    # ================= DOORS: layout selected by the model profile ==============
    doors, seals = [], []
    if fridge_type == "french":
        doors = [
            plate_xy(0.452, 1.115, 0.062, 0.045, x=-0.232, y=0.395, z=0.036),
            plate_xy(0.452, 1.115, 0.062, 0.045, x=0.232, y=0.395, z=0.036),
            plate_xy(0.91, 0.765, 0.062, 0.045, x=0.0, y=-0.57, z=0.036),
            plate_xy(0.40, 1.06, 0.012, 0.03, x=-0.232, y=0.395, z=0.070),
            plate_xy(0.40, 1.06, 0.012, 0.03, x=0.232, y=0.395, z=0.070),
            plate_xy(0.86, 0.715, 0.012, 0.03, x=0.0, y=-0.57, z=0.070),
        ]
        _handle_vertical(doors, -0.055, 0.42, 0.64)
        _handle_vertical(doors, 0.055, 0.42, 0.64)
        _handle_horizontal(doors, 0.0, -0.25, 0.62)
        if has_dispenser:
            _dispenser(doors, 0.238, 0.52)
        for hz, hy in ((-0.47, 0.92), (-0.47, 0.40), (-0.47, -0.12), (0.47, 0.92), (0.47, 0.40), (0.47, -0.12)):
            doors.append(box(0.035, 0.10, 0.05, hz, hy, 0.012))
        for hx in (-0.055, 0.055):
            doors += [
                cyl(0.021, 0.035, hx, 0.756, 0.118, axis="y", sections=16),
                cyl(0.021, 0.035, hx, 0.084, 0.118, axis="y", sections=16),
                box(0.07, 0.16, 0.014, hx, 0.395, 0.066),
            ]
        for hx in (-0.03, 0.03):
            doors += [cyl(0.021, 0.035, hx, -0.25, 0.118, axis="x", sections=16), box(0.07, 0.55, 0.014, hx * 7.8, -0.57, 0.066)]
        doors += [
            plate_xy(0.17, 0.036, 0.008, 0.012, x=-0.232, y=0.905, z=0.081),
            box(0.08, 0.032, 0.018, 0.238, 0.728, 0.083),
            plate_xz(0.76, 0.11, 0.018, 0.02, x=0.0, y=-0.165, z=0.078),
        ]
        for hz, hy in ((-0.47, 0.935), (0.47, 0.935), (-0.47, -0.135), (0.47, -0.135)):
            doors.append(cyl(0.023, 0.07, hz, hy, 0.032, axis="y", sections=18))
        seals = [
            ring_xy(0.42, 1.085, 0.024, 0.04, 0.028, x=-0.232, y=0.395, z=0.006),
            ring_xy(0.42, 1.085, 0.024, 0.04, 0.028, x=0.232, y=0.395, z=0.006),
            ring_xy(0.875, 0.735, 0.024, 0.04, 0.028, x=0.0, y=-0.57, z=0.006),
        ]
    elif fridge_type == "side":
        doors = [
            plate_xy(0.452, 1.93, 0.062, 0.045, x=-0.232, y=0.0, z=0.036),
            plate_xy(0.452, 1.93, 0.062, 0.045, x=0.232, y=0.0, z=0.036),
            plate_xy(0.40, 1.87, 0.012, 0.03, x=-0.232, y=0.0, z=0.070),
            plate_xy(0.40, 1.87, 0.012, 0.03, x=0.232, y=0.0, z=0.070),
            plate_xy(0.17, 0.036, 0.008, 0.012, x=-0.232, y=0.905, z=0.081),
        ]
        _handle_vertical(doors, -0.060, 0.03, 0.88)
        _handle_vertical(doors, 0.060, 0.03, 0.88)
        _dispenser(doors, -0.238, 0.42)
        for hz, hy in ((-0.47, 0.90), (-0.47, 0.0), (-0.47, -0.90), (0.47, 0.90), (0.47, 0.0), (0.47, -0.90)):
            doors.append(box(0.035, 0.10, 0.05, hz, hy, 0.012))
        for hx in (-0.060, 0.060):
            doors += [
                cyl(0.021, 0.035, hx, 0.475, 0.118, axis="y", sections=16),
                cyl(0.021, 0.035, hx, -0.415, 0.118, axis="y", sections=16),
                box(0.07, 1.80, 0.014, hx, 0.03, 0.066),
            ]
        seals = [
            ring_xy(0.42, 1.90, 0.024, 0.04, 0.028, x=-0.232, y=0.0, z=0.006),
            ring_xy(0.42, 1.90, 0.024, 0.04, 0.028, x=0.232, y=0.0, z=0.006),
        ]
    elif fridge_type == "top":
        doors = [
            plate_xy(0.91, 0.70, 0.062, 0.045, x=0.0, y=0.615, z=0.036),
            plate_xy(0.91, 1.16, 0.062, 0.045, x=0.0, y=-0.38, z=0.036),
            plate_xy(0.86, 0.65, 0.012, 0.03, x=0.0, y=0.615, z=0.070),
            plate_xy(0.86, 1.11, 0.012, 0.03, x=0.0, y=-0.38, z=0.070),
            plate_xy(0.17, 0.036, 0.008, 0.012, x=-0.30, y=0.90, z=0.081),
        ]
        _handle_horizontal(doors, 0.0, 0.315, 0.62)
        _handle_horizontal(doors, 0.0, 0.152, 0.62)
        for hz, hy in ((-0.47, 0.90), (-0.47, 0.33), (0.47, 0.90), (0.47, 0.33), (-0.47, -0.14), (0.47, -0.14), (-0.47, -0.93), (0.47, -0.93)):
            doors.append(box(0.035, 0.10, 0.05, hz, hy, 0.012))
        for hx in (-0.28, 0.28):
            doors += [
                cyl(0.021, 0.035, hx, 0.315, 0.118, axis="x", sections=16),
                cyl(0.021, 0.035, hx, 0.152, 0.118, axis="x", sections=16),
            ]
        seals = [
            ring_xy(0.875, 0.665, 0.024, 0.04, 0.028, x=0.0, y=0.615, z=0.006),
            ring_xy(0.875, 1.125, 0.024, 0.04, 0.028, x=0.0, y=-0.38, z=0.006),
        ]
    else:
        raise ValueError(f"Unknown refrigerator type: {fridge_type}")
    b.add("doors", merge(doors), FRIDGE_STEEL)

    # ================= DOOR SEAL: perimeter gaskets on every door ==============
    b.add("door_seal", merge(seals), RUBBER)

    # ================= SHELVES AND DRAWERS ======================================
    sh = [
        plate_xz(0.84, 0.54, 0.014, 0.02, y=0.16, z=-0.33),
        plate_xz(0.84, 0.54, 0.014, 0.02, y=0.46, z=-0.33),
        plate_xz(0.84, 0.54, 0.014, 0.02, y=0.74, z=-0.33),
        plate_xz(0.84, 0.54, 0.014, 0.02, y=0.90, z=-0.33),
    ]
    for sx in (-0.215, 0.215):
        sh += [
            plate_xz(0.39, 0.50, 0.012, 0.02, x=sx, y=-0.148, z=-0.34),       # drawer bottom
            box(0.39, 0.19, 0.012, sx, -0.055, -0.09),                         # front
            box(0.39, 0.12, 0.012, sx, -0.09, -0.59),                          # back
            box(0.012, 0.19, 0.50, sx - 0.19, -0.055, -0.34),
            box(0.012, 0.19, 0.50, sx + 0.19, -0.055, -0.34),
            plate_xy(0.16, 0.035, 0.02, 0.015, x=sx, y=0.022, z=-0.075),       # drawer grip
        ]
    for sy in (-0.40, -0.68):
        sh += [
            plate_xz(0.78, 0.54, 0.012, 0.02, y=sy, z=-0.35),
            box(0.78, 0.20, 0.012, 0.0, sy + 0.105, -0.085),
            box(0.78, 0.16, 0.012, 0.0, sy + 0.085, -0.615),
            box(0.012, 0.20, 0.54, -0.385, sy + 0.105, -0.35),
            box(0.012, 0.20, 0.54, 0.385, sy + 0.105, -0.35),
        ]
    for sy in (0.20, 0.52, 0.80):
        sh += [box(0.84, 0.018, 0.02, 0.0, sy, -0.03), box(0.84, 0.018, 0.02, 0.0, sy, -0.62)]
    for sy in (0.16, 0.46, 0.74, 0.90):
        sh += [box(0.82, 0.030, 0.016, 0.0, sy - 0.004, -0.073), box(0.80, 0.012, 0.016, 0.0, sy + 0.006, -0.30)]
    for sx in (-0.42, 0.42):
        sh += [box(0.014, 0.012, 0.50, sx, 0.155, -0.33), box(0.014, 0.012, 0.50, sx, 0.455, -0.33), box(0.014, 0.012, 0.50, sx, 0.735, -0.33)]
    # door bins on the inner door panels and a crisper cover shelf
    for sx in (-0.232, 0.232):
        for by in (0.24, 0.52, 0.78):
            sh += [
                plate_xz(0.38, 0.11, 0.010, 0.02, x=sx, y=by, z=-0.062),
                box(0.38, 0.085, 0.010, sx, by + 0.045, -0.114),
                box(0.010, 0.085, 0.11, sx - 0.185, by + 0.045, -0.062),
                box(0.010, 0.085, 0.11, sx + 0.185, by + 0.045, -0.062),
            ]
    sh += [plate_xz(0.78, 0.11, 0.010, 0.02, x=0.0, y=-0.58, z=-0.062), box(0.78, 0.08, 0.010, 0.0, -0.535, -0.114),
           plate_xz(0.86, 0.56, 0.012, 0.02, x=0.0, y=0.075, z=-0.34)]
    b.add("shelves", merge(sh), WHITE_PLASTIC)

    # ================= COMPRESSOR: dome, feet, terminal box, pipes ==============
    comp = [
        cyl(0.145, 0.28, -0.14, -0.80, -0.40, axis="y", sections=36),
        sphere(0.145, -0.14, -0.66, -0.40, subdiv=3, scale=(1.0, 0.55, 1.0)),
        cyl(0.155, 0.03, -0.14, -0.94, -0.40, axis="y", sections=32),
        box(0.10, 0.08, 0.07, -0.25, -0.80, -0.28),               # terminal box
        box(0.05, 0.04, 0.15, -0.30, -0.93, -0.36),
        box(0.05, 0.04, 0.15, 0.02, -0.93, -0.36),
        tube(bezier((-0.05, -0.68, -0.40), (0.12, -0.60, -0.44), (0.20, -0.72, -0.62), steps=16), 0.017, sections=10),
        tube(bezier((0.0, -0.74, -0.44), (0.22, -0.78, -0.52), (0.36, -0.86, -0.68), steps=16), 0.014, sections=10),
        cyl(0.06, 0.20, 0.20, -0.86, -0.42, axis="x", sections=24),   # accumulator
        sphere(0.06, 0.30, -0.86, -0.42, subdiv=2),
        torus(0.06, 0.010, 0.11, -0.86, -0.42, axis="x", major_sections=20, minor_sections=6),
        box(0.12, 0.014, 0.09, -0.25, -0.756, -0.28),
        cyl(0.017, 0.020, -0.29, -0.836, -0.245, axis="z", sections=10),
        cyl(0.017, 0.020, -0.21, -0.836, -0.245, axis="z", sections=10),
    ]
    for k in range(1, 8):
        comp.append(cyl(0.162, 0.008, -0.14, -0.90 + k * 0.024, -0.40, axis="y", sections=36))
    comp += [
        plate_xz(0.15, 0.09, 0.006, 0.012, x=-0.14, y=-0.74, z=-0.395),
        tube([(-0.14, -0.66, -0.40), (-0.14, -0.55, -0.40), (-0.14, -0.50, -0.46)], 0.018, sections=10),
    ]
    for k in range(3):
        a = 2 * math.pi * k / 3
        comp.append(tube([(-0.14 + 0.12 * math.cos(a), -0.955, -0.40 + 0.12 * math.sin(a)),
                          (-0.14 + 0.12 * math.cos(a), -0.90, -0.40 + 0.12 * math.sin(a))], 0.008, sections=6))
    for sx in (-0.30, 0.02):
        for sz in (-0.52, -0.28):
            comp.append(cyl(0.024, 0.03, sx, -0.942, sz, axis="y", sections=6))
    b.add("compressor", merge(comp), GUNMETAL)

    # ================= CONDENSER COILS (back): serpentine tube and wire fins =====
    pts = []
    x_left, x_right = -0.40, 0.40
    runs = 11
    for i in range(runs):
        x = x_left if i % 2 == 0 else x_right
        y_top, y_bot = 0.72, -0.86
        if i == 0:
            pts += [[x, -0.95, -0.755], [x, y_bot, -0.755], [x, y_top, -0.755]]
        else:
            y_prev = y_top if i % 2 == 1 else y_bot
            pts += [[x, y_prev, -0.755]]
            y_next = y_top if i % 2 == 1 else y_bot
            pts += [[x, y_next, -0.755]]
    cond = [tube(pts, 0.012, sections=8)]
    for i in range(28):
        cond.append(box(0.84, 0.009, 0.032, 0.0, -0.84 + i * 0.058, -0.757))
    cond += [
        tube(bezier((-0.40, -0.86, -0.755), (-0.42, -0.93, -0.66), (-0.22, -0.90, -0.52), steps=12), 0.012, sections=8),
        tube(bezier((0.40, 0.72, -0.755), (0.44, 0.80, -0.72), (0.42, 0.84, -0.58), steps=12), 0.012, sections=8),
        box(0.03, 1.56, 0.016, -0.426, -0.07, -0.744),
        box(0.03, 1.56, 0.016, 0.426, -0.07, -0.744),
        box(0.86, 0.025, 0.016, 0.0, 0.70, -0.744),
        box(0.86, 0.025, 0.016, 0.0, -0.84, -0.744),
        cyl(0.022, 0.04, 0.44, 0.62, -0.72, axis="x", sections=14),
        cyl(0.018, 0.04, -0.44, -0.78, -0.72, axis="x", sections=14),
    ]
    b.add("condenser_coils", merge(cond), COPPER)

    # ================= EVAPORATOR COILS (inside back wall) ======================
    ev_pts = []
    ev_runs = 6
    for i in range(ev_runs):
        x = -0.32 if i % 2 == 0 else 0.32
        if i == 0:
            ev_pts += [[x, 0.10, -0.655], [x, 0.68, -0.655]]
        else:
            y_prev = 0.68 if i % 2 == 1 else 0.10
            y_next = 0.10 if i % 2 == 1 else 0.68
            ev_pts += [[x, y_prev, -0.655], [x, y_next, -0.655]]
    ev = [tube(ev_pts, 0.011, sections=8)]
    for i in range(22):
        ev.append(box(0.68, 0.009, 0.026, 0.0, 0.11 + i * 0.027, -0.657))
    ev += [box(0.025, 0.60, 0.045, -0.345, 0.39, -0.655), box(0.025, 0.60, 0.045, 0.345, 0.39, -0.655),
           box(0.66, 0.020, 0.045, 0.0, 0.69, -0.655), box(0.66, 0.020, 0.045, 0.0, 0.09, -0.655)]
    ev += [
        tube(bezier((0.32, 0.10, -0.655), (0.38, 0.04, -0.60), (0.34, -0.06, -0.42), steps=12), 0.012, sections=8),
        tube(bezier((-0.32, 0.68, -0.655), (-0.38, 0.76, -0.58), (-0.36, 0.82, -0.44), steps=12), 0.012, sections=8),
    ]
    b.add("evaporator_coils", merge(ev), ALUMINUM)

    # ================= EVAPORATOR FAN ===========================================
    fan = [
        torus(0.105, 0.02, 0.0, 0.83, -0.58, major_sections=40, minor_sections=8),
        cyl(0.036, 0.09, 0.0, 0.83, -0.61, axis="z", sections=24),
        cyl(0.032, 0.07, 0.0, 0.83, -0.60, axis="z", sections=20),
        box(0.04, 0.16, 0.03, -0.0, 0.83, -0.655),
    ]
    fan += _fan_blades(0.0, 0.83, -0.585, 0.10, 0.032, 9)
    fan += [
        box(0.30, 0.016, 0.045, 0.0, 0.945, -0.59),
        box(0.016, 0.20, 0.045, -0.14, 0.85, -0.59),
        box(0.016, 0.20, 0.045, 0.14, 0.85, -0.59),
        cyl(0.012, 0.018, -0.13, 0.935, -0.57, axis="z", sections=10),
        cyl(0.012, 0.018, 0.13, 0.935, -0.57, axis="z", sections=10),
    ]
    b.add("fan", merge(fan), GUNMETAL)

    # ================= CONTROL BOARD (upper back, external) =====================
    cb = [plate_xy(0.30, 0.15, 0.02, 0.02, x=0.0, y=0.84, z=-0.745)]
    cb += [
        box(0.07, 0.07, 0.02, -0.07, 0.855, -0.727),
        box(0.045, 0.05, 0.03, 0.04, 0.86, -0.722),
        box(0.045, 0.05, 0.03, 0.10, 0.86, -0.722),
        box(0.045, 0.05, 0.03, -0.02, 0.815, -0.722),
        cyl(0.016, 0.045, 0.075, 0.815, -0.723, axis="z", sections=16),
        cyl(0.016, 0.045, 0.115, 0.815, -0.723, axis="z", sections=16),
        box(0.05, 0.13, 0.035, 0.0, 0.84, -0.722),
    ]
    for i in range(4):
        cb.append(box(0.028, 0.03, 0.03, -0.11 + i * 0.035, 0.79, -0.725))
    cb += [
        plate_xy(0.085, 0.055, 0.012, 0.01, x=0.085, y=0.90, z=-0.722),
        box(0.012, 0.07, 0.014, -0.125, 0.90, -0.722),
        box(0.012, 0.07, 0.014, -0.10, 0.90, -0.722),
        box(0.012, 0.07, 0.014, -0.075, 0.90, -0.722),
        box(0.10, 0.035, 0.025, 0.0, 0.765, -0.722),
    ]
    for cx in (-0.14, 0.14):
        for cy in (0.775, 0.905):
            cb.append(cyl(0.011, 0.012, cx, cy, -0.73, axis="z", sections=8))
    b.add("control_board", merge(cb), PCB)

    # ================= DEFROST HEATER: U-shaped glass tube and clips ============
    heater = [
        tube([(-0.30, 0.065, -0.60), (-0.30, 0.065, -0.60)], 0.014, sections=10),
        tube([(-0.30, 0.065, -0.58), (0.26, 0.065, -0.58), (0.30, 0.065, -0.60), (0.26, 0.065, -0.62), (-0.26, 0.065, -0.62), (-0.30, 0.065, -0.60), (-0.30, 0.065, -0.58)], 0.014, sections=10),
        box(0.05, 0.03, 0.10, -0.16, 0.075, -0.60),
        box(0.05, 0.03, 0.10, 0.16, 0.075, -0.60),
        cyl(0.014, 0.08, 0.30, 0.065, -0.60, axis="y", sections=16),
        cyl(0.014, 0.08, -0.30, 0.065, -0.60, axis="y", sections=16),
        box(0.022, 0.035, 0.07, -0.16, 0.075, -0.60),
        box(0.022, 0.035, 0.07, 0.16, 0.075, -0.60),
        torus(0.017, 0.006, -0.20, 0.065, -0.58, axis="x", major_sections=14, minor_sections=6),
        torus(0.017, 0.006, 0.20, 0.065, -0.58, axis="x", major_sections=14, minor_sections=6),
    ]
    b.add("defrost_heater", merge(heater), HOT)

    # ================= THERMOSTAT: sensor capsule, capillary tube, dial =========
    b.add("thermostat", merge([
        cyl(0.026, 0.075, 0.34, 0.10, -0.59, axis="y", sections=24),
        sphere(0.026, 0.34, 0.062, -0.59, subdiv=2),
        tube(bezier((0.34, 0.13, -0.60), (0.44, 0.50, -0.66), (0.22, 0.86, -0.72), steps=24), 0.007, sections=8),
        plate_xy(0.11, 0.11, 0.035, 0.03, x=0.40, y=0.80, z=-0.70),
        cyl(0.045, 0.05, 0.40, 0.80, -0.675, axis="z", sections=28),
        box(0.016, 0.05, 0.02, 0.40, 0.82, -0.645),
        ring_xy(0.135, 0.135, 0.014, 0.035, 0.018, x=0.40, y=0.80, z=-0.682),
        torus(0.022, 0.006, 0.34, 0.125, -0.59, axis="y", major_sections=18, minor_sections=6),
    ] + [move(rot(box(0.008, 0.02, 0.008, 0.0, 0.056, 0.0), 2 * math.pi * k / 8, [0, 0, 1]), 0.40, 0.80, -0.646) for k in range(8)]), WHITE_PLASTIC)

    return b.save(slug, scale=p.get("scale"))
