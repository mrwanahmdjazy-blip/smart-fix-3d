"""Smartphone - detailed representative educational models (original geometry).

One builder serves every phone model. Each model profile picks its real-world design
family: rounded or squared frame, notch / punch-hole / pill cutout and camera layout
(square island, diagonal dual, vertical Samsung lenses, Pixel visor, OnePlus circle,
Redmi square module, Huawei vertical triple).
"""
from __future__ import annotations

import math

from shapely.geometry import box as sbox
import trimesh

from model_kit import (
    ALUMINUM, Builder, CHIP, COPPER, DARK_GLASS, GOLD, GRAPHITE, GUNMETAL, PCB, SCREEN, SILVER, STEEL, TITANIUM,
    box, cyl, merge, move, plate_xy, plate_yz, ring_xy, rot, rpoly, torus, _extrude,
)


def _lens(parts, lx, ly, r=0.06, z=-0.112):
    """Multi-element lens stack: outer ring, barrel, stepping glass elements."""
    parts += [
        torus(r + 0.012, 0.014, lx, ly, z, major_sections=40, minor_sections=10),
        torus(r, 0.007, lx, ly, z - 0.010, major_sections=32, minor_sections=8),
        cyl(r, 0.022, lx, ly, z + 0.001, sections=40),
        cyl(r * 0.79, 0.010, lx, ly, z - 0.010, sections=36),
        cyl(r * 0.58, 0.012, lx, ly, z - 0.013, sections=32),
        cyl(r * 0.39, 0.006, lx, ly, z - 0.019, sections=28),
        cyl(r * 0.27, 0.008, lx, ly, z - 0.022, sections=24),
        cyl(r * 0.13, 0.005, lx, ly, z - 0.026, sections=16),
    ]


def _flash(parts, fx, fy, r=0.027):
    parts += [
        torus(r, 0.006, fx, fy, -0.114, major_sections=24, minor_sections=6),
        cyl(r, 0.016, fx, fy, -0.112, sections=24),
        cyl(r * 0.55, 0.006, fx, fy, -0.122, sections=18),
    ]


def _rear_camera(p):
    camera = p.get("camera", "triple_island")
    lens = float(p.get("lens", 1.0))
    cam = []
    if camera == "triple_island":
        cam += [plate_xy(0.45, 0.46, 0.03, 0.11, x=-0.21, y=0.72, z=-0.094),
                ring_xy(0.47, 0.48, 0.012, 0.115, 0.022, x=-0.21, y=0.72, z=-0.108)]
        for lx, ly in ((-0.32, 0.84), (-0.10, 0.84), (-0.21, 0.65)):
            _lens(cam, lx, ly, r=0.062 * lens)
        _flash(cam, -0.355, 0.555)
        cam += [cyl(0.022, 0.014, -0.065, 0.555, -0.112, sections=24),
                cyl(0.010, 0.014, -0.23, 0.53, -0.112, sections=16),
                box(0.05, 0.018, 0.016, -0.21, 0.50, -0.106)]
    elif camera == "diag_dual":
        cam += [plate_xy(0.42, 0.42, 0.03, 0.10, x=-0.21, y=0.72, z=-0.094),
                ring_xy(0.44, 0.44, 0.012, 0.105, 0.022, x=-0.21, y=0.72, z=-0.108)]
        _lens(cam, -0.32, 0.82, r=0.07 * lens)
        _lens(cam, -0.10, 0.62, r=0.07 * lens)
        _flash(cam, -0.10, 0.84, 0.028)
        cam += [cyl(0.011, 0.014, -0.33, 0.60, -0.112, sections=16),
                box(0.05, 0.018, 0.016, -0.21, 0.49, -0.106)]
    elif camera == "vert_dual_pill":
        cam += [plate_xy(0.23, 0.44, 0.03, 0.10, x=-0.30, y=0.74, z=-0.094),
                ring_xy(0.25, 0.46, 0.012, 0.105, 0.022, x=-0.30, y=0.74, z=-0.108)]
        _lens(cam, -0.30, 0.85, r=0.068 * lens)
        _lens(cam, -0.30, 0.63, r=0.068 * lens)
        _flash(cam, -0.08, 0.82, 0.028)
        cam += [cyl(0.011, 0.014, -0.08, 0.68, -0.112, sections=16),
                box(0.05, 0.018, 0.016, -0.30, 0.49, -0.106)]
    elif camera in ("samsung_vert", "samsung_island"):
        if camera == "samsung_island":
            cam += [plate_xy(0.24, 0.54, 0.028, 0.085, x=-0.30, y=0.75, z=-0.096),
                    ring_xy(0.26, 0.56, 0.010, 0.09, 0.02, x=-0.30, y=0.75, z=-0.108)]
        else:
            cam += [plate_xy(0.20, 0.52, 0.028, 0.085, x=-0.30, y=0.75, z=-0.096),
                    ring_xy(0.22, 0.54, 0.010, 0.09, 0.02, x=-0.30, y=0.75, z=-0.108)]
        for ly in (0.90, 0.75, 0.60):
            _lens(cam, -0.30, ly, r=0.052 * lens)
        _flash(cam, -0.12, 0.89, 0.023)
        cam += [cyl(0.010, 0.014, -0.12, 0.64, -0.112, sections=16)]
    elif camera == "visor":
        cam += [plate_xy(0.92, 0.21, 0.026, 0.055, x=0.0, y=0.76, z=-0.095),
                ring_xy(0.93, 0.22, 0.010, 0.06, 0.02, x=0.0, y=0.76, z=-0.106)]
        lens_xs = p.get("lens_xs", (-0.24, -0.04))
        for lx in lens_xs:
            _lens(cam, lx, 0.76, r=0.062 * lens)
        _flash(cam, 0.30, 0.76, 0.03)
        cam += [cyl(0.010, 0.014, 0.36, 0.76, -0.112, sections=16)]
    elif camera == "circle":
        cam += [cyl(0.20, 0.03, -0.14, 0.72, -0.104, sections=48),
                torus(0.20, 0.012, -0.14, 0.72, -0.116, major_sections=48, minor_sections=10),
                cyl(0.155, 0.016, -0.14, 0.72, -0.116, sections=40)]
        _lens(cam, -0.14, 0.80, r=0.058 * lens, z=-0.122)
        _lens(cam, -0.225, 0.67, r=0.05 * lens, z=-0.122)
        _lens(cam, -0.055, 0.67, r=0.05 * lens, z=-0.122)
        _flash(cam, -0.14, 0.585, 0.022)
    elif camera == "square_quad":
        cam += [plate_xy(0.40, 0.42, 0.028, 0.085, x=-0.27, y=0.74, z=-0.095),
                ring_xy(0.42, 0.44, 0.010, 0.09, 0.02, x=-0.27, y=0.74, z=-0.106)]
        _lens(cam, -0.35, 0.83, r=0.05 * lens)
        _lens(cam, -0.19, 0.83, r=0.05 * lens)
        _lens(cam, -0.35, 0.66, r=0.05 * lens)
        _flash(cam, -0.19, 0.66, 0.026)
    elif camera == "vert_triple":
        cam += [plate_xy(0.18, 0.46, 0.028, 0.085, x=-0.32, y=0.76, z=-0.095),
                ring_xy(0.20, 0.48, 0.010, 0.09, 0.02, x=-0.32, y=0.76, z=-0.106)]
        for ly in (0.89, 0.76, 0.63):
            _lens(cam, -0.32, ly, r=0.048 * lens)
        _flash(cam, -0.13, 0.87, 0.022)
        cam += [box(0.07, 0.07, 0.02, -0.13, 0.68, -0.106)]
    else:
        raise ValueError(f"Unknown camera style: {camera}")
    return merge(cam)


def _front_camera(p):
    cutout = p.get("cutout", "notch")
    cam_x, cam_y = 0.0, 0.86
    fc = []
    if cutout == "notch":
        cam_y = 0.885
        fc += [plate_xy(0.27, 0.078, 0.010, 0.038, 0.0, cam_y, 0.087),
               box(0.16, 0.014, 0.006, 0.0, 0.948, 0.089),
               plate_xy(0.06, 0.06, 0.008, 0.03, x=0.30, y=0.865, z=0.087)]
    elif cutout == "island":
        cam_y = 0.88
        fc += [plate_xy(0.25, 0.072, 0.010, 0.036, 0.0, cam_y, 0.087)]
    elif cutout == "punch_center":
        cam_y = 0.86
    elif cutout == "punch_left":
        cam_x = -0.30
        cam_y = 0.86
    elif cutout == "teardrop":
        cam_y = 0.885
        fc += [plate_xy(0.15, 0.055, 0.010, 0.027, 0.0, cam_y, 0.087)]
    else:
        raise ValueError(f"Unknown cutout style: {cutout}")
    fc += [
        torus(0.037, 0.010, cam_x, cam_y, 0.089, major_sections=32, minor_sections=8),
        cyl(0.030, 0.012, cam_x, cam_y, 0.089, sections=32),
        cyl(0.014, 0.008, cam_x, cam_y, 0.095, sections=20),
    ]
    return merge(fc)


def build_phone(profile: dict | None = None, slug: str = "smartphone"):
    p = profile or {}
    b = Builder()
    corner = float(p.get("corner", 0.124))
    edge = max(0.035, corner * 0.8)

    # ---- frame: chamfered metal band, antenna breaks and side buttons
    band = merge([
        plate_xy(1.0, 2.02, 0.112, corner, z=0.0),
        plate_xy(0.986, 2.006, 0.146, corner * 0.94, z=0.0),
    ])
    buttons = merge([
        plate_yz(0.03, 0.24, 0.022, 0.014, x=0.503, y=0.36),       # power key
        plate_yz(0.03, 0.13, 0.022, 0.014, x=-0.503, y=0.68),      # volume up
        plate_yz(0.03, 0.13, 0.022, 0.014, x=-0.503, y=0.52),      # volume down
        plate_yz(0.03, 0.09, 0.022, 0.014, x=-0.503, y=0.81),      # action key
    ])
    antenna = merge([
        box(1.004, 0.012, 0.06, 0, 0.38, 0), box(1.004, 0.012, 0.06, 0, -0.5, 0),
    ])
    b.add("frame", merge([band, buttons, antenna]), TITANIUM)

    # ---- mid-frame: aluminium chassis rails, cross member and screw bosses
    outer = rpoly(0.95, 1.97, edge)
    bays = sbox(-0.425, -0.925, 0.425, 0.215).union(sbox(-0.425, 0.285, 0.425, 0.925))
    mid = move(_extrude(outer.difference(bays), 0.028), z=-0.048)
    mid_parts = [
        mid,
        box(0.86, 0.05, 0.026, 0.0, 0.25, -0.048),
        box(0.86, 0.026, 0.026, 0.0, 0.94, -0.048),
    ]
    for cx_, cy_ in ((-0.405, 0.945), (0.405, 0.945), (-0.405, 0.25), (0.405, 0.25), (-0.405, -0.935), (0.405, -0.935)):
        mid_parts.append(cyl(0.022, 0.032, cx_, cy_, -0.048, sections=14))
    mid_parts += [
        plate_xy(0.10, 0.035, 0.012, 0.012, -0.30, 0.965, -0.048),
        plate_xy(0.10, 0.035, 0.012, 0.012, 0.30, 0.965, -0.048),
        plate_xy(0.09, 0.03, 0.012, 0.010, -0.415, 0.60, -0.048),
        plate_xy(0.09, 0.03, 0.012, 0.010, 0.415, 0.78, -0.048),
        plate_xy(0.60, 0.03, 0.012, 0.012, 0.0, -0.955, -0.048),
    ]
    b.add("mid_frame", merge(mid_parts), ALUMINUM)

    # ---- back glass: beveled rear panel
    b.add("back_glass", merge([
        plate_xy(0.962, 1.982, 0.016, corner * 0.8, z=-0.076),
        plate_xy(0.90, 1.92, 0.007, corner * 0.7, z=-0.087),
    ]), DARK_GLASS)

    # ---- display: cover glass, active panel and bottom flex tail
    display = merge([
        plate_xy(0.972, 1.992, 0.012, corner * 0.9, z=0.074),
        plate_xy(0.90, 1.90, 0.006, corner * 0.7, z=0.083),
        box(0.08, 0.24, 0.006, 0.0, -1.02, 0.068),            # display flex tail
        plate_xy(0.06, 0.035, 0.008, 0.008, x=-0.35, y=-0.82, z=0.087),  # under-display sensor
    ])
    b.add("display", display, SCREEN)

    # ---- battery: stepped lithium pack with management board and flex tails
    pack_poly = sbox(-0.42, -0.93, 0.42, -0.20).union(sbox(-0.42, -0.20, 0.12, 0.20))
    pack_poly = pack_poly.buffer(0.03, resolution=4).buffer(-0.012, resolution=4)
    pack = move(_extrude(pack_poly, 0.052), z=-0.02)
    bms = plate_xy(0.165, 0.36, 0.03, 0.02, x=0.265, y=0.0, z=-0.02)
    chip = plate_xy(0.07, 0.07, 0.012, 0.012, x=0.265, y=0.06, z=0.005)
    tab = plate_xy(0.13, 0.07, 0.016, 0.02, x=-0.12, y=-0.955, z=-0.02)
    flex = merge([
        box(0.075, 0.21, 0.008, -0.20, 0.275, -0.02),
        box(0.055, 0.17, 0.008, 0.06, 0.265, -0.02),
    ])
    b.add("battery", merge([
        pack, bms, chip, tab, flex,
        box(0.014, 0.66, 0.008, -0.14, -0.57, 0.010),
        box(0.014, 0.66, 0.008, 0.08, -0.57, 0.010),
        plate_xy(0.46, 0.26, 0.007, 0.03, x=-0.15, y=-0.76, z=0.012),
        box(0.07, 0.032, 0.014, 0.20, 0.11, 0.010),
        box(0.032, 0.13, 0.014, 0.315, -0.12, 0.010),
        box(0.09, 0.04, 0.016, 0.20, -0.14, 0.010),
        box(0.05, 0.03, 0.012, 0.24, 0.045, 0.012),
        box(0.04, 0.05, 0.010, -0.03, 0.33, 0.0),
        box(0.05, 0.05, 0.008, -0.29, 0.30, 0.0),
        cyl(0.018, 0.014, 0.13, -0.86, 0.008, sections=12),
        cyl(0.018, 0.014, -0.33, -0.36, 0.008, sections=12),
        cyl(0.018, 0.014, 0.34, -0.30, 0.008, sections=12),
    ]), GRAPHITE)

    # ---- logic board: PCB with SoC, shields, connectors, passives and SIM tray
    parts = [plate_xy(0.86, 0.63, 0.024, 0.05, y=0.60, z=-0.022)]
    parts += [
        plate_xy(0.23, 0.23, 0.016, 0.022, x=0.03, y=0.63, z=-0.002),   # SoC package
        plate_xy(0.175, 0.175, 0.010, 0.016, x=0.03, y=0.63, z=0.010),  # stacked memory
        plate_xy(0.12, 0.12, 0.014, 0.018, x=-0.26, y=0.75, z=0.0),     # power management
        plate_xy(0.24, 0.19, 0.016, 0.022, x=-0.28, y=0.53, z=0.0),     # RF shield
        plate_xy(0.19, 0.17, 0.016, 0.022, x=0.28, y=0.72, z=0.0),      # Wi-Fi shield
        plate_xy(0.15, 0.20, 0.022, 0.016, x=0.335, y=0.50, z=-0.004),  # SIM reader
        box(0.18, 0.045, 0.026, 0.02, 0.325, 0.0),                      # battery connector
        box(0.24, 0.04, 0.028, 0.06, 0.885, 0.0),                       # display connector
        box(0.12, 0.04, 0.03, -0.32, 0.86, 0.0),                        # camera connector
        box(0.10, 0.04, 0.03, 0.30, 0.40, 0.0),                         # coil connector
        plate_xy(0.08, 0.06, 0.012, 0.012, x=-0.05, y=0.84, z=0.0),
        plate_xy(0.07, 0.05, 0.012, 0.012, x=-0.14, y=0.40, z=0.0),
    ]
    for cx, cy in [(-0.37, 0.36), (-0.31, 0.36), (0.385, 0.60), (0.385, 0.54), (-0.11, 0.88), (0.17, 0.50)]:
        parts.append(cyl(0.017, 0.026, cx, cy, 0.0))
    smd_specs = [
        (-0.33, 0.62, 0.06, 0.035, 0.010), (-0.24, 0.64, 0.035, 0.06, 0.010),
        (-0.15, 0.66, 0.05, 0.05, 0.010), (-0.07, 0.72, 0.07, 0.03, 0.010),
        (0.16, 0.76, 0.055, 0.04, 0.010), (0.23, 0.62, 0.04, 0.06, 0.010),
        (0.14, 0.56, 0.05, 0.05, 0.012), (0.21, 0.50, 0.03, 0.03, 0.010),
        (-0.34, 0.44, 0.05, 0.04, 0.010), (-0.25, 0.42, 0.035, 0.035, 0.010),
        (-0.16, 0.36, 0.06, 0.03, 0.010), (-0.06, 0.40, 0.04, 0.04, 0.010),
        (0.06, 0.42, 0.05, 0.03, 0.010), (0.15, 0.36, 0.03, 0.05, 0.010),
        (0.25, 0.40, 0.05, 0.04, 0.010), (0.33, 0.42, 0.03, 0.03, 0.010),
        (-0.38, 0.78, 0.04, 0.05, 0.010), (-0.18, 0.56, 0.05, 0.05, 0.008),
        (0.11, 0.48, 0.07, 0.04, 0.010), (-0.02, 0.50, 0.03, 0.03, 0.010),
        (0.17, 0.68, 0.04, 0.04, 0.010), (-0.20, 0.80, 0.035, 0.03, 0.010),
        (0.04, 0.80, 0.03, 0.035, 0.010), (-0.10, 0.48, 0.035, 0.025, 0.008),
    ]
    for sx_, sy_, sw_, sd_, sh_ in smd_specs:
        parts.append(box(sw_, sd_, sh_, sx_, sy_, -0.010 + sh_ / 2))
    parts += [
        ring_xy(0.245, 0.195, 0.014, 0.024, 0.012, x=-0.28, y=0.53, z=0.007),
        ring_xy(0.195, 0.175, 0.014, 0.024, 0.012, x=0.28, y=0.72, z=0.007),
        plate_xy(0.10, 0.03, 0.006, 0.01, x=-0.28, y=0.53, z=0.013),
        plate_xy(0.08, 0.025, 0.006, 0.01, x=0.28, y=0.72, z=0.013),
    ]
    for px_ in (0.20, 0.215, 0.23, 0.245, 0.26, 0.275):
        parts.append(box(0.008, 0.03, 0.008, px_, 0.885, 0.016))
    for px_ in (-0.015, 0.0, 0.015, 0.03, 0.045, 0.06):
        parts.append(box(0.008, 0.03, 0.008, px_, 0.325, 0.016))
    for gx_ in (-0.40, -0.37, -0.34, 0.39, 0.36):
        parts.append(box(0.016, 0.016, 0.006, gx_, 0.42, 0.016))
    for cx_, cy_ in ((-0.40, 0.31), (0.40, 0.31), (-0.40, 0.88), (0.40, 0.88)):
        parts.append(cyl(0.018, 0.014, cx_, cy_, 0.006, sections=6))
    b.add("logic_board", merge(parts), PCB)

    # ---- rear camera module (layout selected by the model profile)
    b.add("rear_camera", _rear_camera(p), CHIP)

    # ---- front camera with the display cutout for this model
    b.add("front_camera", _front_camera(p), CHIP)

    # ---- charging port: USB-C mouth, tongue, screws and board connector
    port = [
        ring_xy(0.25, 0.076, 0.058, 0.036, 0.023, y=-0.994, z=0.0),
        ring_xy(0.29, 0.108, 0.012, 0.052, 0.042, y=-0.994, z=0.022),
        box(0.155, 0.022, 0.022, 0.0, -0.994, 0.0),
        box(0.06, 0.05, 0.04, 0.0, -0.975, -0.03),
        cyl(0.014, 0.012, 0.158, -0.994, 0.0, sections=18),
        cyl(0.014, 0.012, -0.158, -0.994, 0.0, sections=18),
        box(0.15, 0.038, 0.008, 0.0, -0.994, 0.024),
    ]
    for i_ in range(10):
        port.append(box(0.011, 0.011, 0.006, -0.068 + i_ * 0.015, -0.994, 0.030))
    b.add("charging_port", merge(port), STEEL)

    # ---- speaker: bottom grille dots, internal speaker box and top earpiece
    grille = [cyl(0.013, 0.03, 0.22 + i * 0.038, -1.004, 0.0, axis="y", sections=16) for i in range(6)]
    grille += [
        box(0.22, 0.15, 0.05, 0.29, -0.80, -0.02),
        torus(0.088, 0.012, 0.29, -0.80, 0.012, major_sections=32, minor_sections=8),
        cyl(0.078, 0.012, 0.29, -0.80, 0.018, sections=28),
        cyl(0.032, 0.022, 0.29, -0.80, 0.032, sections=20),
        box(0.20, 0.055, 0.04, 0.0, 0.955, -0.03),
        plate_xy(0.16, 0.014, 0.016, 0.006, y=-0.997, z=0.04),
    ]
    grille += [box(0.022, 0.012, 0.006, -0.08 + i * 0.026, 0.956, -0.008) for i in range(7)]
    b.add("speaker", merge(grille), GUNMETAL)

    # ---- wireless charging coil: flat spiral, ferrite ring and alignment magnets
    coil = []
    coil.append(plate_xy(0.56, 0.56, 0.010, 0.07, x=0.0, y=-0.36, z=-0.071))
    for rr in (0.235, 0.205, 0.175, 0.145, 0.115, 0.085, 0.07, 0.055):
        t = torus(rr, 0.0095 if rr > 0.08 else 0.007, major_sections=44, minor_sections=8)
        t.apply_scale([1.0, 1.0, 0.34])
        coil.append(move(t, 0.0, -0.36, -0.058))
    coil.append(torus(0.262, 0.010, 0.0, -0.36, -0.060, major_sections=48, minor_sections=8))
    mag = torus(0.045, 0.022, 0.0, -0.36, -0.058, major_sections=28, minor_sections=8)
    mag.apply_scale([1.0, 1.0, 0.3])
    coil.append(mag)
    coil += [plate_xy(0.10, 0.035, 0.014, 0.012, 0.0, -0.06, -0.058), plate_xy(0.10, 0.035, 0.014, 0.012, 0.0, -0.66, -0.058),
             box(0.09, 0.03, 0.012, 0.14, -0.06, -0.058), box(0.06, 0.04, 0.012, 0.30, -0.36, -0.058)]
    b.add("wireless_coil", merge(coil), COPPER)

    return b.save(slug, scale=p.get("scale"))


if __name__ == "__main__":
    build_phone()
