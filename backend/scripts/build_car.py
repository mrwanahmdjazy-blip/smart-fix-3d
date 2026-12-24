"""Sedan - detailed representative educational model (original geometry)."""
from __future__ import annotations

import math

import numpy as np
import trimesh
from shapely.geometry import Polygon, box as sbox

from model_kit import (
    Builder, CAR_PAINT, CAR_PAINTS, CHIP, COPPER, DARK_GLASS, GRAPHITE, GUNMETAL, HOT, RUBBER, SILVER, STEEL,
    WHITE_PLASTIC, _extrude, arc_pts, bezier, box, catmull, cyl, frustum, helix, loft, merge, move,
    plate_xy, plate_xz, plate_yz, rot, rrect_pts, sphere, torus, tube,
)


def trap_ring(wb, wt, yb, yt, rt, n=6):
    """Rounded trapezoid cabin section as (z, y) points."""
    rt = min(rt, max(0.004, (yt - yb) * 0.45), wt * 0.45)
    pts = [(-wb, yb)]
    for k in range(n + 1):
        a = math.pi - (math.pi / 2) * k / n
        pts.append((-wt + rt + rt * math.cos(a), yt - rt + rt * math.sin(a)))
    for k in range(1, n + 1):
        a = math.pi / 2 - (math.pi / 2) * k / n
        pts.append((wt - rt + rt * math.cos(a), yt - rt + rt * math.sin(a)))
    pts.append((wb, yb))
    return pts


def build_car(profile: dict | None = None, slug: str = "car"):
    p = profile or {}
    b = Builder()
    paint = CAR_PAINTS.get(p.get("paint_mat", "blue"), CAR_PAINT)

    # ================= BODY: two smooth lofts (lower shell + greenhouse) ========
    xs = [-2.20, -2.14, -2.0, -1.75, -1.4, -0.9, -0.3, 0.3, 0.75, 1.0, 1.35, 1.7, 1.98, 2.12, 2.20]
    ws = [0.70, 0.80, 0.86, 0.89, 0.905, 0.91, 0.91, 0.91, 0.91, 0.90, 0.895, 0.88, 0.85, 0.79, 0.68]
    ybs = [0.46, 0.36, 0.30, 0.27, 0.255, 0.25, 0.25, 0.25, 0.255, 0.26, 0.27, 0.285, 0.31, 0.37, 0.45]
    yts = [0.86, 0.93, 0.955, 0.965, 0.96, 0.95, 0.945, 0.94, 0.935, 0.925, 0.885, 0.83, 0.785, 0.725, 0.67]
    rs = [0.16, 0.14, 0.12, 0.11, 0.11, 0.11, 0.11, 0.11, 0.11, 0.11, 0.115, 0.125, 0.13, 0.14, 0.12]
    xd, wd, ybd, ytd, rd = (catmull(v, per=5) for v in (xs, ws, ybs, yts, rs))
    lower_rings = []
    for x, w, yb, yt, r in zip(xd, wd, ybd, ytd, rd):
        zy = rrect_pts(2 * w, max(0.05, yt - yb), r, cy=(yb + yt) / 2, n=7)
        lower_rings.append([[x, y, z] for z, y in zy])

    cxs = [-1.44, -1.30, -1.05, -0.65, -0.15, 0.22, 0.48, 0.62, 0.72]
    cwb = [0.80, 0.84, 0.84, 0.84, 0.84, 0.84, 0.83, 0.76, 0.70]
    cwt = [0.74, 0.66, 0.62, 0.61, 0.61, 0.62, 0.66, 0.70, 0.66]
    cyb = [0.93, 0.92, 0.92, 0.925, 0.93, 0.925, 0.92, 0.92, 0.93]
    cyt = [0.965, 1.28, 1.44, 1.47, 1.46, 1.42, 1.24, 1.02, 0.95]
    crt = [0.02, 0.10, 0.14, 0.15, 0.15, 0.14, 0.10, 0.03, 0.02]
    cxd, cwbd, cwtd, cybd, cytd, crtd = (catmull(v, per=5) for v in (cxs, cwb, cwt, cyb, cyt, crt))
    cabin_rings = []
    for x, wb, wt, yb, yt, rt in zip(cxd, cwbd, cwtd, cybd, cytd, crtd):
        cabin_rings.append([[x, y, z] for z, y in trap_ring(wb, wt, yb, yt, rt)])

    body_extras = [
        plate_yz(0.56, 0.11, 0.035, 0.045, x=2.195, y=0.585),      # grille surround
        plate_yz(0.82, 0.075, 0.035, 0.03, x=2.17, y=0.475),       # lower intake
        plate_yz(0.92, 0.07, 0.035, 0.03, x=-2.17, y=0.51),        # rear diffuser
        plate_xz(0.36, 1.5, 0.03, 0.09, x=2.0, y=0.40),            # front splitter
        box(2.3, 0.05, 0.035, 0, 0.275, 0.90),                      # side skirts
        box(2.3, 0.05, 0.035, 0, 0.275, -0.90),
        sphere(0.075, 0.48, 1.035, 0.955, scale=(1.5, 0.75, 0.8)),  # mirrors
        sphere(0.075, 0.48, 1.035, -0.955, scale=(1.5, 0.75, 0.8)),
        box(0.05, 0.03, 0.13, 0.49, 0.995, 0.875),
        box(0.05, 0.03, 0.13, 0.49, 0.995, -0.875),
        box(0.15, 0.028, 0.026, 0.12, 0.86, 0.905),                 # door handles
        box(0.15, 0.028, 0.026, -0.76, 0.86, 0.905),
        box(0.15, 0.028, 0.026, 0.12, 0.86, -0.905),
        box(0.15, 0.028, 0.026, -0.76, 0.86, -0.905),
        sphere(0.05, -0.78, 1.49, 0.0, scale=(1.9, 1.0, 0.5)),      # antenna fin
        box(0.12, 0.022, 1.26, -1.40, 1.0, 0.0),                    # trunk lip
        box(0.62, 0.16, 0.16, 1.32, 0.30, 0.0),                     # underbody frame rails
        box(0.62, 0.16, 0.16, -1.32, 0.30, 0.0),
        # grille slats, plate recess, spoiler lip and bumper details
        box(0.022, 0.018, 0.50, 2.224, 0.615, 0.0),
        box(0.022, 0.018, 0.50, 2.224, 0.565, 0.0),
        box(0.022, 0.018, 0.50, 2.224, 0.515, 0.0),
        box(0.026, 0.10, 0.34, 2.232, 0.435, 0.0),
        box(0.026, 0.11, 0.38, -2.232, 0.565, 0.0),
        box(0.06, 0.022, 1.06, -2.16, 0.845, 0.0),
        box(0.08, 0.016, 0.30, -2.19, 0.69, 0.0),
        # hood creases and fender vents
        tube([(0.78, 0.925, 0.31), (1.30, 0.885, 0.29), (1.92, 0.765, 0.25)], 0.011, sections=8),
        tube([(0.78, 0.925, -0.31), (1.30, 0.885, -0.29), (1.92, 0.765, -0.25)], 0.011, sections=8),
        box(0.13, 0.014, 0.02, 0.92, 0.56, 0.906),
        box(0.13, 0.014, 0.02, 0.92, 0.60, 0.906),
        box(0.13, 0.014, 0.02, 0.92, 0.56, -0.906),
        box(0.13, 0.014, 0.02, 0.92, 0.60, -0.906),
        # fuel filler cap and wipers
        torus(0.075, 0.012, -1.24, 0.77, 0.904, major_sections=28, minor_sections=8),
        plate_yz(0.10, 0.10, 0.010, 0.03, x=-1.24, y=0.77, z=0.903),
        tube([(0.19, 1.025, 0.04), (0.22, 1.075, 0.30), (0.20, 1.02, 0.57)], 0.010, sections=8),
        tube([(0.19, 1.025, -0.04), (0.22, 1.075, -0.30), (0.20, 1.02, -0.57)], 0.010, sections=8),
        box(0.05, 0.03, 0.12, 0.48, 1.0, 0.855),
        box(0.05, 0.03, 0.12, 0.48, 1.0, -0.855),
    ]
    for wx in (-1.38, 1.38):
        for wz in (-0.905, 0.905):
            body_extras.append(tube(arc_pts(wx, 0.345, wz, 0.395, 0.28, math.pi - 0.28, steps=18), 0.027, sections=10))
    b.add("body", merge([loft(lower_rings), loft(cabin_rings), *body_extras]), paint)

    # ================= GLAZING ==================================================
    def _trap_plate(x_bot, x_top, y_bot, y_top, w_bot, w_top, thick=0.016):
        """Trapezoid glass plate that follows the cabin slope between base and roof."""
        length = math.hypot(x_top - x_bot, y_top - y_bot)
        phi = math.atan2(x_bot - x_top, y_top - y_bot)
        poly = Polygon([(-w_bot, -length / 2), (w_bot, -length / 2), (w_top, length / 2), (-w_top, length / 2)])
        m = _extrude(poly, thick)
        rot(m, math.pi / 2, [0, 1, 0])
        rot(m, phi, [0, 0, 1])
        move(m, (x_bot + x_top) / 2, (y_bot + y_top) / 2, 0)
        return m

    ws = _trap_plate(0.70, 0.25, 0.985, 1.405, 0.735, 0.585)
    move(ws, 0.030, 0.014, 0.0)
    rw = _trap_plate(-1.39, -0.90, 0.99, 1.405, 0.70, 0.57)
    move(rw, -0.030, 0.014, 0.0)

    def _side_glass(side):
        y0, y1 = 0.972, 1.368
        wb_, wt_, yb_, yt_ = 0.84, 0.62, 0.925, 1.46
        z0 = wb_ + (wt_ - wb_) * (y0 - yb_) / (yt_ - yb_)
        theta = math.atan2(wb_ - wt_, yt_ - yb_)
        ltop = (y1 - y0) / math.cos(theta)
        out = []
        for poly in (
            Polygon([(0.52, 0.0), (0.10, ltop), (-0.06, ltop), (-0.06, 0.0)]),      # front door glass
            Polygon([(-0.17, 0.0), (-0.17, ltop), (-0.56, ltop), (-0.97, 0.0)]),    # rear door glass
        ):
            poly = poly.buffer(-0.012, resolution=2)
            m = _extrude(poly, 0.014)
            rot(m, -theta * side, [1, 0, 0])
            move(m, 0.0, y0, side * (z0 + 0.014))
            out.append(m)
        # beltline weather strip below the side glass
        out.append(box(1.52, 0.018, 0.018, -0.22, y0 - 0.022, side * (z0 + 0.010)))
        return out

    glass_parts = [ws, rw, *_side_glass(1), *_side_glass(-1)]

    # headlights: swept lens, projector cells and daytime running strip
    for hz in (-0.53, 0.53):
        glass_parts += [
            plate_yz(0.36, 0.105, 0.03, 0.045, x=2.205, y=0.615, z=hz),
            cyl(0.034, 0.02, 2.225, 0.615, hz - 0.085, axis="x", sections=22),
            cyl(0.028, 0.02, 2.225, 0.615, hz, axis="x", sections=22),
            cyl(0.024, 0.02, 2.225, 0.615, hz + 0.08, axis="x", sections=22),
            torus(0.036, 0.008, 2.232, 0.615, hz - 0.085, axis="x", major_sections=24, minor_sections=6),
            torus(0.030, 0.007, 2.232, 0.615, hz, axis="x", major_sections=24, minor_sections=6),
            box(0.012, 0.016, 0.30, 2.226, 0.568, hz),
            cyl(0.036, 0.022, 1.995, 0.40, hz * 1.14, axis="x", sections=20),  # fog lamp
        ]
    # tail lights with wrap-around side and a connecting light bar
    for tz in (-0.52, 0.52):
        glass_parts += [
            plate_yz(0.40, 0.085, 0.028, 0.04, x=-2.208, y=0.79, z=tz),
            plate_yz(0.10, 0.075, 0.022, 0.03, x=-2.12, y=0.79, z=tz * 1.49),
            box(0.012, 0.04, 0.20, -2.228, 0.79, tz),
        ]
    glass_parts += [box(0.014, 0.024, 0.64, -2.222, 0.79, 0.0)]
    b.add("windows", merge(glass_parts), DARK_GLASS)

    # ================= WHEELS AND BRAKES ========================================
    wheel_parts, brake_parts = [], []
    for wx in (-1.38, 1.38):
        for wz in (-0.82, 0.82):
            s = 1 if wz > 0 else -1
            outer = wz + s * 0.112
            wheel_parts += [
                cyl(0.345, 0.17, wx, 0.345, wz, sections=40),
                cyl(0.325, 0.23, wx, 0.345, wz, sections=40),
                torus(0.228, 0.024, wx, 0.345, outer, major_sections=40, minor_sections=10),
                torus(0.205, 0.013, wx, 0.345, outer - s * 0.03, axis="z", major_sections=36, minor_sections=8),
                cyl(0.064, 0.06, wx, 0.345, outer - s * 0.015, sections=28),
            ]
            for k in range(5):
                a = 2 * math.pi * k / 5 + 0.3
                sp = box(0.045, 0.19, 0.038, 0.0, 0.118, 0.0)
                rot(sp, a, [0, 0, 1])
                move(sp, wx, 0.345, outer - s * 0.018)
                wheel_parts.append(sp)
            for k in range(18):
                a = 2 * math.pi * k / 18
                tread = box(0.05, 0.02, 0.13, 0.34, 0.0, 0.0)
                rot(tread, a, [0, 0, 1])
                move(tread, wx, 0.345, wz)
                wheel_parts.append(tread)
            for k in range(5):
                a = 2 * math.pi * k / 5
                wheel_parts.append(cyl(0.014, 0.018, wx + 0.072 * math.cos(a), 0.345 + 0.072 * math.sin(a), outer + s * 0.014, sections=10))
            cal = box(0.115, 0.06, 0.075, 0.0, 0.155, 0.0)
            rot(cal, 0.7, [0, 0, 1])
            move(cal, wx, 0.345, wz + s * 0.012)
            brake_parts += [
                cyl(0.195, 0.03, wx, 0.345, wz - s * 0.004, sections=36),
                torus(0.14, 0.009, wx, 0.345, wz - s * 0.022, major_sections=36, minor_sections=6),
                torus(0.07, 0.010, wx, 0.345, wz - s * 0.024, major_sections=28, minor_sections=6),
                cyl(0.065, 0.05, wx, 0.345, wz + s * 0.02, sections=24),
                cal,
            ]
            for k in range(5):
                a = 2 * math.pi * k / 5
                brake_parts.append(cyl(0.015, 0.016, wx + 0.062 * math.cos(a), 0.345 + 0.062 * math.sin(a), wz - s * 0.03, sections=10))
    b.add("wheels", merge(wheel_parts), RUBBER)
    b.add("brake_discs", merge(brake_parts), STEEL)

    # ================= ENGINE ===================================================
    eng = [
        plate_xz(0.56, 0.40, 0.32, 0.05, x=1.30, y=0.47, z=0.0),       # block
        plate_xz(0.46, 0.30, 0.11, 0.05, x=1.28, y=0.27, z=0.0),       # oil pan
        plate_xz(0.50, 0.30, 0.085, 0.05, x=1.30, y=0.665, z=0.0),     # valve cover
        plate_yz(0.30, 0.32, 0.065, 0.05, x=1.60, y=0.47, z=0.0),      # timing cover
        cyl(0.035, 0.03, 1.46, 0.72, 0.075, axis="y", sections=20),    # oil cap
        cyl(0.085, 0.04, 1.655, 0.44, 0.0, axis="x", sections=28),     # crank pulley
        cyl(0.058, 0.04, 1.655, 0.565, 0.10, axis="x", sections=24),
        cyl(0.052, 0.04, 1.655, 0.36, 0.10, axis="x", sections=24),
        tube([(1.50, 0.68, 0.12), (1.53, 0.76, 0.14), (1.48, 0.80, 0.16)], 0.009, sections=8),
    ]
    for x in (1.16, 1.30, 1.44):
        eng.append(box(0.035, 0.02, 0.25, x, 0.717, 0.0))
    for x in (1.09, 1.23, 1.37, 1.51):
        eng.append(box(0.055, 0.04, 0.055, x, 0.727, 0.06))
    for x in (1.10, 1.23, 1.36, 1.49):
        eng.append(tube([(x, 0.64, -0.16), (x, 0.60, -0.27), (x, 0.50, -0.31)], 0.03, sections=10))
    eng += [
        cyl(0.055, 0.50, 1.30, 0.57, -0.34, axis="x", sections=24),   # intake plenum
        box(0.08, 0.07, 0.10, 1.06, 0.33, 0.14),
        box(0.08, 0.07, 0.10, 1.54, 0.33, -0.14),
        cyl(0.062, 0.22, 1.28, 0.34, -0.25, axis="x", sections=24),   # starter motor
        cyl(0.055, 0.10, 1.62, 0.42, 0.20, axis="x", sections=24),    # oil filter
        torus(0.088, 0.008, 1.679, 0.44, 0.0, axis="x", major_sections=28, minor_sections=6),
        torus(0.088, 0.008, 1.662, 0.44, 0.0, axis="x", major_sections=28, minor_sections=6),
        tube([(1.56, 0.68, 0.15), (1.61, 0.58, 0.21), (1.58, 0.42, 0.21)], 0.008, sections=8),
        torus(0.018, 0.006, 1.56, 0.685, 0.15, major_sections=16, minor_sections=6),
    ]
    for z_side in (-0.206, 0.206):
        for k in range(4):
            eng.append(box(0.42, 0.032, 0.018, 1.30, 0.375 + k * 0.065, z_side))
    for cx in (1.09, 1.23, 1.37, 1.51):
        eng.append(box(0.075, 0.07, 0.06, cx, 0.742, -0.06))
        eng.append(box(0.028, 0.03, 0.045, cx, 0.745, -0.105))
    for cx in (1.06, 1.54):
        for cz in (-0.16, 0.16):
            eng.append(cyl(0.020, 0.022, cx, 0.708, cz, axis="y", sections=6))
    b.add("engine_block", merge(eng), GUNMETAL)

    # ================= RADIATOR =================================================
    rad = [plate_yz(0.72, 0.40, 0.05, 0.02, x=1.985, y=0.48, z=0.0)]
    for i in range(20):
        rad.append(box(0.06, 0.010, 0.70, 1.985, 0.30 + i * 0.019, 0.0))
    for z in (-0.30, -0.18, -0.06, 0.06, 0.18, 0.30):
        rad.append(box(0.065, 0.38, 0.018, 1.985, 0.48, z))
    for z in (-0.385, 0.385):
        rad.append(plate_yz(0.07, 0.42, 0.07, 0.03, x=1.985, y=0.48, z=z))
    rad += [
        cyl(0.032, 0.03, 1.985, 0.705, 0.30, axis="y", sections=24),
        tube(bezier((1.95, 0.62, 0.18), (1.76, 0.70, 0.15), (1.60, 0.62, 0.10), steps=16), 0.028, sections=12),
        tube(bezier((1.95, 0.35, 0.22), (1.80, 0.30, 0.20), (1.62, 0.36, 0.16), steps=16), 0.028, sections=12),
        torus(0.032, 0.008, 1.93, 0.635, 0.18, major_sections=20, minor_sections=6),
        torus(0.032, 0.008, 1.90, 0.335, 0.22, major_sections=20, minor_sections=6),
        box(0.05, 0.05, 0.05, 1.985, 0.275, -0.20),
        box(0.03, 0.34, 0.05, 1.985, 0.48, -0.345),
        box(0.03, 0.34, 0.05, 1.985, 0.48, 0.345),
    ]
    b.add("radiator", merge(rad), SILVER)

    # ================= COOLANT RESERVOIR ========================================
    b.add("coolant_reservoir", merge([
        sphere(0.14, 1.62, 0.66, 0.40, scale=(1.1, 0.85, 1.0)),
        cyl(0.045, 0.05, 1.62, 0.78, 0.40, axis="y", sections=24),
        cyl(0.052, 0.025, 1.62, 0.815, 0.40, axis="y", sections=24),
        tube(bezier((1.55, 0.73, 0.36), (1.80, 0.71, 0.34), (1.93, 0.65, 0.30), steps=14), 0.014, sections=8),
    ]), WHITE_PLASTIC)

    # ================= 12 V BATTERY =============================================
    bat = [
        plate_xz(0.30, 0.24, 0.18, 0.03, x=1.36, y=0.72, z=-0.42),
        box(0.34, 0.018, 0.045, 1.36, 0.82, -0.33),
        box(0.34, 0.018, 0.045, 1.36, 0.82, -0.51),
        cyl(0.03, 0.04, 1.25, 0.84, -0.51, axis="y", sections=20),
        cyl(0.03, 0.04, 1.47, 0.84, -0.51, axis="y", sections=20),
    ]
    for i in range(6):
        bat.append(cyl(0.027, 0.02, 1.245 + i * 0.046, 0.817, -0.42, axis="y", sections=18))
    bat += [
        box(0.05, 0.05, 0.10, 1.47, 0.848, -0.51),
        box(0.05, 0.05, 0.10, 1.25, 0.848, -0.51),
        plate_xz(0.24, 0.055, 0.04, 0.018, x=1.36, y=0.835, z=-0.42),
        box(0.38, 0.02, 0.035, 1.36, 0.80, -0.548),
        plate_xz(0.19, 0.13, 0.005, 0.01, x=1.36, y=0.814, z=-0.42),
        box(0.03, 0.03, 0.03, 1.36, 0.865, -0.51),
    ]
    b.add("battery_12v", merge(bat), CHIP)

    # ================= ALTERNATOR ===============================================
    b.add("alternator", merge([
        cyl(0.105, 0.24, 1.20, 0.52, -0.38, axis="x", sections=32),
        torus(0.108, 0.012, 1.13, 0.52, -0.38, axis="x", major_sections=32, minor_sections=6),
        torus(0.108, 0.012, 1.27, 0.52, -0.38, axis="x", major_sections=32, minor_sections=6),
        cyl(0.055, 0.04, 1.34, 0.52, -0.38, axis="x", sections=24),
        box(0.05, 0.10, 0.06, 1.08, 0.56, -0.38),
        box(0.05, 0.10, 0.06, 1.08, 0.44, -0.38),
        box(0.10, 0.05, 0.06, 1.20, 0.64, -0.38),
        torus(0.045, 0.008, 1.365, 0.52, -0.38, axis="x", major_sections=20, minor_sections=6),
        torus(0.045, 0.008, 1.35, 0.52, -0.38, axis="x", major_sections=20, minor_sections=6),
    ] + [move(rot(box(0.15, 0.014, 0.022, 0.0, 0.0, 0.106), 2 * math.pi * k / 9, [1, 0, 0]), 1.20, 0.52, -0.38) for k in range(9)]), SILVER)

    # ================= TRANSMISSION AND DRIVELINE ===============================
    bell = frustum(0.25, 0.18, 0.28, sections=28)
    rot(bell, math.pi / 2, [0, 1, 0])
    move(bell, 0.92, 0.48, 0.0)
    tail = frustum(0.14, 0.09, 0.30, sections=24)
    rot(tail, math.pi / 2, [0, 1, 0])
    move(tail, 0.02, 0.44, 0.0)
    b.add("transmission", merge([
        bell,
        plate_xz(0.62, 0.30, 0.28, 0.08, x=0.42, y=0.46, z=0.0),
        tail,
        cyl(0.04, 1.05, -0.52, 0.40, 0.0, axis="x", sections=20),
        sphere(0.13, -1.25, 0.38, 0.0, subdiv=2),
        cyl(0.035, 1.35, -1.30, 0.36, 0.0, axis="z", sections=18),
        box(0.10, 0.07, 0.92, 0.20, 0.31, 0.0),
        torus(0.16, 0.012, 0.55, 0.46, 0.0, axis="x", major_sections=28, minor_sections=6),
        torus(0.16, 0.012, 0.45, 0.46, 0.0, axis="x", major_sections=28, minor_sections=6),
        torus(0.15, 0.012, 0.35, 0.46, 0.0, axis="x", major_sections=28, minor_sections=6),
        plate_xz(0.30, 0.14, 0.016, 0.02, x=0.42, y=0.605, z=0.0),
    ] + [cyl(0.016, 0.03, 0.79, 0.48 + 0.21 * math.sin(2 * math.pi * k / 8), 0.21 * math.cos(2 * math.pi * k / 8), axis="x", sections=10) for k in range(8)]), GUNMETAL)

    # ================= EXHAUST ==================================================
    ex = []
    for x in (1.12, 1.26, 1.40, 1.54):
        ex.append(tube([(x, 0.50, -0.19), (x, 0.42, -0.27), (x - 0.06, 0.32, -0.335), (1.10, 0.25, -0.34)], 0.025, sections=10))
    ex += [
        cyl(0.092, 0.42, 0.74, 0.25, -0.34, axis="x", sections=28),   # catalytic converter
        tube([(0.53, 0.25, -0.34), (0.1, 0.245, -0.34), (-0.42, 0.24, -0.34)], 0.036, sections=12),
        cyl(0.075, 0.42, -0.68, 0.25, -0.34, axis="x", sections=24),  # resonator
        tube([(-0.89, 0.25, -0.34), (-1.10, 0.27, -0.34)], 0.036, sections=10),
        plate_xz(0.62, 0.34, 0.22, 0.10, x=-1.42, y=0.27, z=-0.34),   # muffler
        tube([(-1.73, 0.27, -0.34), (-1.95, 0.28, -0.37), (-2.12, 0.31, -0.39), (-2.23, 0.33, -0.39)], 0.045, sections=14),
        cyl(0.053, 0.10, -2.22, 0.33, -0.39, axis="x", sections=24),
        tube([(-1.55, 0.38, -0.30), (-1.55, 0.42, -0.22), (-1.55, 0.44, -0.12)], 0.012, sections=8),
        tube([(-0.35, 0.28, -0.34), (-0.35, 0.36, -0.26)], 0.012, sections=8),
        torus(0.036, 0.012, 0.53, 0.25, -0.34, axis="x", major_sections=20, minor_sections=6),
        torus(0.036, 0.012, -0.89, 0.25, -0.34, axis="x", major_sections=20, minor_sections=6),
        torus(0.053, 0.010, -2.17, 0.33, -0.39, axis="x", major_sections=20, minor_sections=6),
        plate_xz(0.44, 0.26, 0.014, 0.05, x=-1.42, y=0.40, z=-0.34),
        box(0.028, 0.06, 0.05, -1.60, 0.37, -0.34),
        box(0.028, 0.06, 0.05, -1.24, 0.34, -0.34),
        cyl(0.03, 0.03, 1.56, 0.53, -0.34, axis="x", sections=14),
    ]
    b.add("exhaust", merge(ex), STEEL)

    # ================= FRONT SUSPENSION =========================================
    susp = []
    for sz in (-0.62, 0.62):
        susp += [
            tube([(1.38, 0.34, sz), (1.38, 0.80, sz)], 0.035, sections=12),
            cyl(0.05, 0.18, 1.38, 0.62, sz, axis="y", sections=20),
            cyl(0.088, 0.04, 1.38, 0.81, sz, axis="y", sections=24),
            tube(helix(1.38, sz, 0.43, 0.74, 0.088, 6.2, steps=130), 0.016, sections=8),
            box(0.06, 0.04, 0.34, 1.30, 0.30, sz * 0.82),
            box(0.30, 0.035, 0.06, 1.32, 0.30, sz * 0.86),
            cyl(0.05, 0.07, 1.38, 0.36, sz, axis="z", sections=20),
        ]
    susp += [
        tube([(1.18, 0.29, -0.72), (1.18, 0.29, -0.55), (1.16, 0.28, 0.0), (1.18, 0.29, 0.55), (1.18, 0.29, 0.72)], 0.022, sections=10),
        tube([(1.18, 0.29, 0.68), (1.30, 0.34, 0.62), (1.36, 0.42, 0.62)], 0.014, sections=8),
        tube([(1.18, 0.29, -0.68), (1.30, 0.34, -0.62), (1.36, 0.42, -0.62)], 0.014, sections=8),
        cyl(0.018, 0.22, 1.18, 0.29, 0.40, axis="z", sections=12),
        cyl(0.018, 0.22, 1.18, 0.29, -0.40, axis="z", sections=12),
    ]
    for sz in (-0.62, 0.62):
        boot = frustum(0.062, 0.042, 0.18, sections=20)
        rot(boot, math.pi / 2, [1, 0, 0])
        move(boot, 1.38, 0.50, sz)
        susp += [
            boot,
            cyl(0.108, 0.016, 1.38, 0.425, sz, axis="y", sections=24),
            cyl(0.108, 0.016, 1.38, 0.745, sz, axis="y", sections=24),
            tube([(1.20, 0.28, sz * 0.80), (1.36, 0.26, sz * 0.94), (1.38, 0.31, sz)], 0.022, sections=10),
        ]
        for k in range(3):
            a = 2 * math.pi * k / 3
            susp.append(cyl(0.014, 0.024, 1.38 + 0.062 * math.cos(a), 0.822, sz + 0.062 * math.sin(a), axis="y", sections=10))
    b.add("front_suspension", merge(susp), HOT)

    # ================= STEERING RACK ============================================
    boot = frustum(0.06, 0.032, 0.16, sections=20)
    rot(boot, math.pi / 2, [0, 1, 0])
    move(boot, 1.22, 0.33, 0.50)
    boot2 = frustum(0.06, 0.032, 0.16, sections=20)
    rot(boot2, math.pi / 2, [0, 1, 0])
    move(boot2, 1.22, 0.33, -0.50)
    b.add("steering_rack", merge([
        cyl(0.044, 0.98, 1.22, 0.33, 0.0, axis="z", sections=24),
        cyl(0.022, 0.30, 1.22, 0.33, 0.64, axis="z", sections=16),
        cyl(0.022, 0.30, 1.22, 0.33, -0.64, axis="z", sections=16),
        boot, boot2,
        cyl(0.042, 0.16, 1.22, 0.40, 0.16, axis="y", sections=20),
        tube([(1.22, 0.44, 0.16), (1.0, 0.62, 0.18), (0.70, 0.82, 0.22)], 0.03, sections=12),
        box(0.10, 0.05, 0.08, 1.22, 0.32, 0.62),
        box(0.10, 0.05, 0.08, 1.22, 0.32, -0.62),
        sphere(0.045, 1.22, 0.33, 0.785, subdiv=2),
        sphere(0.045, 1.22, 0.33, -0.785, subdiv=2),
        torus(0.036, 0.010, 1.22, 0.33, 0.44, axis="z", major_sections=20, minor_sections=6),
        torus(0.036, 0.010, 1.22, 0.33, -0.44, axis="z", major_sections=20, minor_sections=6),
        sphere(0.05, 0.97, 0.65, 0.18, subdiv=2),
        box(0.08, 0.036, 0.08, 1.22, 0.36, 0.30),
        box(0.08, 0.036, 0.08, 1.22, 0.36, -0.30),
    ]), GUNMETAL)

    # ================= CABIN INTERIOR ============================================
    interior = []
    for sz in (-0.34, 0.34):
        cushion = plate_xz(0.50, 0.46, 0.13, 0.07, x=-0.10, y=0.96, z=sz)
        back = plate_yz(0.46, 0.48, 0.12, 0.07, 0.0, 0.0, 0.0)
        rot(back, 0.20, [0, 0, 1])
        move(back, -0.35, 1.125, sz)
        head = plate_yz(0.24, 0.15, 0.10, 0.05, x=-0.44, y=1.33, z=sz)
        interior += [cushion, back, head]
        for rz in (-0.16, 0.16):
            interior.append(box(0.42, 0.03, 0.05, -0.10, 0.885, sz + rz))
    bench = plate_xz(0.50, 1.30, 0.13, 0.07, x=-0.98, y=0.96, z=0.0)
    bench_back = plate_yz(1.30, 0.44, 0.12, 0.07, 0.0, 0.0, 0.0)
    rot(bench_back, 0.22, [0, 0, 1])
    move(bench_back, -1.14, 1.075, 0.0)
    interior += [bench, bench_back]
    for hz in (-0.40, 0.40):
        interior.append(plate_yz(0.24, 0.14, 0.10, 0.05, x=-1.22, y=1.27, z=hz))
    # dashboard, instrument binnacle, centre stack and console
    interior += [
        plate_xz(0.34, 1.38, 0.16, 0.09, x=0.47, y=1.01, z=0.0),
        box(0.16, 0.08, 0.34, 0.38, 1.085, 0.34),
        box(0.03, 0.14, 0.30, 0.305, 1.06, 0.0),
        plate_yz(0.34, 0.30, 0.05, 0.04, x=0.32, y=0.92, z=0.0),
        box(0.86, 0.18, 0.20, -0.02, 0.94, 0.0),
        box(0.34, 0.06, 0.20, -0.32, 1.045, 0.0),
        box(0.22, 0.025, 1.20, -1.30, 1.035, 0.0),
        box(0.04, 0.07, 0.24, 0.24, 1.31, 0.0),
        tube([(0.24, 1.345, 0.0), (0.27, 1.37, 0.0)], 0.012, sections=8),
    ]
    # steering wheel, hub, spokes and column on the driver side
    interior += [
        torus(0.155, 0.022, 0.275, 1.06, 0.34, axis="x", major_sections=40, minor_sections=10),
        cyl(0.058, 0.055, 0.275, 1.06, 0.34, axis="x", sections=24),
        tube([(0.36, 1.02, 0.34), (0.275, 1.06, 0.34)], 0.028, sections=12),
    ]
    for ang in (0.0, 2.094, 4.189):
        spoke = box(0.03, 0.14, 0.032, 0.0, 0.09, 0.0)
        rot(spoke, ang, [1, 0, 0])
        move(spoke, 0.285, 1.06, 0.34)
        interior.append(spoke)
    # inner door cards with armrests
    for side in (-1, 1):
        interior += [
            box(1.30, 0.22, 0.04, -0.30, 1.00, side * 0.785),
            box(0.72, 0.045, 0.06, -0.28, 0.955, side * 0.740),
            box(0.30, 0.035, 0.02, -0.34, 1.085, side * 0.790),
        ]
    b.add("interior", merge(interior), GRAPHITE)

    return b.save(slug, scale=p.get("scale"))
