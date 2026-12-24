"""Shared geometry toolkit for the SMART FIX 3D procedural educational models.

Coordinates: X right, Y up, Z toward the viewer (front). Dimensions are in metres.
Every component is one merged mesh per named node so the viewer can inspect it.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np
import trimesh
from shapely.geometry import Polygon, box as sbox
from trimesh.transformations import rotation_matrix

OUT = Path(__file__).resolve().parent.parent / "static" / "models"
OUT.mkdir(parents=True, exist_ok=True)

MATS: dict[str, trimesh.visual.material.PBRMaterial] = {}


def mat(name, rgba, metallic=0.0, roughness=0.5, emissive=None, alpha=1.0):
    if name not in MATS:
        em = emissive if emissive is not None else [0.0, 0.0, 0.0]
        MATS[name] = trimesh.visual.material.PBRMaterial(
            name=name,
            baseColorFactor=[rgba[0], rgba[1], rgba[2], alpha],
            metallicFactor=float(metallic),
            roughnessFactor=float(roughness),
            emissiveFactor=[em[0], em[1], em[2]],
            alphaMode="BLEND" if alpha < 1.0 else "OPAQUE",
            doubleSided=False,
        )
    return MATS[name]


# ---------------------------------------------------------------- transforms
def move(mesh, x=0.0, y=0.0, z=0.0):
    mesh.apply_translation([x, y, z])
    return mesh


def rot(mesh, angle, axis):
    mesh.apply_transform(rotation_matrix(angle, axis))
    return mesh


def merge(parts):
    parts = [p for p in parts if p is not None and len(p.faces)]
    if len(parts) == 1:
        return parts[0]
    return trimesh.util.concatenate(parts)


# ---------------------------------------------------------------- primitives
def box(w, h, d, x=0.0, y=0.0, z=0.0):
    return move(trimesh.creation.box(extents=[w, h, d]), x, y, z)


def cyl(r, h, x=0.0, y=0.0, z=0.0, axis="z", sections=32):
    mesh = trimesh.creation.cylinder(radius=r, height=h, sections=sections)
    if axis == "x":
        rot(mesh, math.pi / 2, [0, 1, 0])
    elif axis == "y":
        rot(mesh, math.pi / 2, [1, 0, 0])
    return move(mesh, x, y, z)


def cone(r1, r2, h, x=0.0, y=0.0, z=0.0, axis="z", sections=32):
    mesh = trimesh.creation.cone(radius=r2, height=h, sections=sections)
    # trimesh cone: base radius at z=0..? build frustum manually if radii differ
    if abs(r1 - r2) > 1e-6:
        mesh = frustum(r1, r2, h, sections=sections)
    if axis == "x":
        rot(mesh, math.pi / 2, [0, 1, 0])
    elif axis == "y":
        rot(mesh, math.pi / 2, [1, 0, 0])
    return move(mesh, x, y, z)


def frustum(r1, r2, h, sections=32):
    """Frustum along Z centred at origin (r1 at -h/2, r2 at +h/2)."""
    ang = np.linspace(0, 2 * math.pi, sections, endpoint=False)
    ring1 = np.stack([r1 * np.cos(ang), r1 * np.sin(ang), np.full(sections, -h / 2)], axis=1)
    ring2 = np.stack([r2 * np.cos(ang), r2 * np.sin(ang), np.full(sections, h / 2)], axis=1)
    verts = np.vstack([ring1, ring2, [[0, 0, -h / 2]], [[0, 0, h / 2]]])
    faces = []
    c1, c2 = 2 * sections, 2 * sections + 1
    for j in range(sections):
        k = (j + 1) % sections
        faces += [[j, k, sections + j], [k, sections + k, sections + j], [c1, k, j], [c2, sections + j, sections + k]]
    m = trimesh.Trimesh(vertices=verts, faces=np.array(faces), process=True)
    trimesh.repair.fix_normals(m)
    return m


def sphere(r, x=0.0, y=0.0, z=0.0, subdiv=3, scale=(1.0, 1.0, 1.0)):
    mesh = trimesh.creation.icosphere(subdivisions=subdiv, radius=r)
    if scale != (1.0, 1.0, 1.0):
        mesh.apply_scale(list(scale))
    return move(mesh, x, y, z)


def torus(R, r, x=0.0, y=0.0, z=0.0, axis="z", major_sections=40, minor_sections=12):
    mesh = trimesh.creation.torus(major_radius=R, minor_radius=r, major_segments=major_sections, minor_segments=minor_sections)
    if axis == "x":
        rot(mesh, math.pi / 2, [0, 1, 0])
    elif axis == "y":
        rot(mesh, math.pi / 2, [1, 0, 0])
    return move(mesh, x, y, z)


# ---------------------------------------------------------------- rounded plates
def rrect_pts(w, h, r, cx=0.0, cy=0.0, n=6):
    """CCW rounded rectangle outline with a fixed point count 4*(n+1)."""
    r = min(r, w / 2 - 1e-4, h / 2 - 1e-4)
    pts = []
    corners = [
        (cx + w / 2 - r, cy - h / 2 + r, -math.pi / 2, 0.0),
        (cx + w / 2 - r, cy + h / 2 - r, 0.0, math.pi / 2),
        (cx - w / 2 + r, cy + h / 2 - r, math.pi / 2, math.pi),
        (cx - w / 2 + r, cy - h / 2 + r, math.pi, 3 * math.pi / 2),
    ]
    for ccx, ccy, a0, a1 in corners:
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            pts.append((ccx + r * math.cos(a), ccy + r * math.sin(a)))
    return pts


def rpoly(w, h, r, cx=0.0, cy=0.0, res=5):
    """Rounded rectangle with EXACT outer size w x h (shrink then round)."""
    r = max(0.0005, min(r, w / 2 - 0.0002, h / 2 - 0.0002))
    return sbox(cx - w / 2 + r, cy - h / 2 + r, cx + w / 2 - r, cy + h / 2 - r).buffer(r, resolution=res)


def _extrude(poly, t):
    m = trimesh.creation.extrude_polygon(poly, height=t)
    m.apply_translation([0, 0, -t / 2])
    return m


def plate_xy(w, h, t, r, x=0.0, y=0.0, z=0.0):
    """Rounded plate in the XY plane, thickness t along Z."""
    return move(_extrude(rpoly(w, h, r), t), x, y, z)


def plate_xz(w, d, t, r, x=0.0, y=0.0, z=0.0):
    """Horizontal rounded plate: w along X, d along Z, thickness t along Y."""
    return move(rot(_extrude(rpoly(w, d, r), t), math.pi / 2, [1, 0, 0]), x, y, z)


def plate_yz(d, h, t, r, x=0.0, y=0.0, z=0.0):
    """Side rounded plate: d along Z, h along Y, thickness t along X."""
    return move(rot(_extrude(rpoly(d, h, r), t), math.pi / 2, [0, 1, 0]), x, y, z)


def ring_xy(w, h, t, r, wall, x=0.0, y=0.0, z=0.0, res=4):
    outer = rpoly(w, h, r, res=res)
    inner = rpoly(w - 2 * wall, h - 2 * wall, max(0.004, r - wall), res=res)
    return move(_extrude(outer.difference(inner), t), x, y, z)


def ring_xz(w, d, t, r, wall, x=0.0, y=0.0, z=0.0, res=4):
    m = ring_xy(w, d, t, r, wall, 0, 0, 0, res=res)
    return move(rot(m, math.pi / 2, [1, 0, 0]), x, y, z)


def ring_yz(d, h, t, r, wall, x=0.0, y=0.0, z=0.0, res=4):
    m = ring_xy(d, h, t, r, wall, 0, 0, 0, res=res)
    return move(rot(m, math.pi / 2, [0, 1, 0]), x, y, z)


# ---------------------------------------------------------------- sweeps
def tube(points, radius, sections=10):
    """Round tube along a 3D polyline, with end caps."""
    pts = [np.asarray(p, dtype=float) for p in points]
    kept = [pts[0]]
    for p in pts[1:]:
        if np.linalg.norm(p - kept[-1]) > 1e-6:
            kept.append(p)
    pts = np.array(kept)
    n = len(pts)
    if n < 2:
        return sphere(radius, *pts[0], subdiv=1)
    tang = np.zeros_like(pts)
    for i in range(n):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        tang[i] = t / (np.linalg.norm(t) + 1e-12)
    ref = np.array([0.0, 0.0, 1.0])
    if abs(float(np.dot(ref, tang[0]))) > 0.9:
        ref = np.array([0.0, 1.0, 0.0])
    nrm = ref - tang[0] * np.dot(ref, tang[0])
    nrm /= np.linalg.norm(nrm)
    ang = np.linspace(0, 2 * math.pi, sections, endpoint=False)
    cos_a, sin_a = np.cos(ang)[:, None], np.sin(ang)[:, None]
    rings = []
    for i in range(n):
        t = tang[i]
        nrm = nrm - t * np.dot(nrm, t)
        ln = np.linalg.norm(nrm)
        if ln < 1e-6:
            ref = np.array([0.0, 0.0, 1.0]) if abs(t[2]) < 0.9 else np.array([0.0, 1.0, 0.0])
            nrm = ref - t * np.dot(ref, t)
            ln = np.linalg.norm(nrm)
        nrm = nrm / ln
        binrm = np.cross(t, nrm)
        rings.append(pts[i] + radius * (cos_a * nrm + sin_a * binrm))
    verts = np.vstack(rings + [pts[0][None, :], pts[-1][None, :]])
    c0, c1 = n * sections, n * sections + 1
    faces = []
    for i in range(n - 1):
        for j in range(sections):
            k = (j + 1) % sections
            a, b = i * sections + j, i * sections + k
            c, d = (i + 1) * sections + j, (i + 1) * sections + k
            faces += [[a, c, b], [b, c, d]]
    base = (n - 1) * sections
    for j in range(sections):
        k = (j + 1) % sections
        faces += [[c0, j, k], [c1, base + k, base + j]]
    m = trimesh.Trimesh(vertices=verts, faces=np.array(faces), process=True)
    trimesh.repair.fix_normals(m)
    return m


def helix(cx, cz, y0, y1, R, turns, steps=120):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        a = 2 * math.pi * turns * t
        pts.append([cx + R * math.cos(a), y0 + (y1 - y0) * t, cz + R * math.sin(a)])
    return pts


def bezier(p0, p1, p2, steps=14):
    p0, p1, p2 = (np.asarray(p, float) for p in (p0, p1, p2))
    return [tuple((1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2) for t in np.linspace(0, 1, steps + 1)]


def arc_pts(cx, cy, cz, r, a0, a1, steps=24, plane="xy"):
    out = []
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        if plane == "xy":
            out.append([cx + r * math.cos(a), cy + r * math.sin(a), cz])
        elif plane == "xz":
            out.append([cx + r * math.cos(a), cy, cz + r * math.sin(a)])
        else:
            out.append([cx, cy + r * math.cos(a), cz + r * math.sin(a)])
    return out


# ---------------------------------------------------------------- lofts
def loft(rings):
    """Closed smooth loft through a list of equal-length rings (lists of 3D points)."""
    rings = [np.asarray(r, dtype=float) for r in rings]
    m_count, n = len(rings), len(rings[0])
    verts = np.vstack(rings)
    faces = []
    for i in range(m_count - 1):
        for j in range(n):
            k = (j + 1) % n
            a, b = i * n + j, i * n + k
            c, d = (i + 1) * n + j, (i + 1) * n + k
            faces += [[a, b, c], [b, d, c]]
    c0 = len(verts)
    verts = np.vstack([verts, rings[0].mean(axis=0)[None, :]])
    c1 = len(verts)
    verts = np.vstack([verts, rings[-1].mean(axis=0)[None, :]])
    base = (m_count - 1) * n
    for j in range(n):
        k = (j + 1) % n
        faces += [[c0, k, j], [c1, base + j, base + k]]
    m = trimesh.Trimesh(vertices=verts, faces=np.array(faces), process=True)
    trimesh.repair.fix_normals(m)
    return m


def catmull(vals, per=6):
    vals = np.asarray(vals, dtype=float)
    n = len(vals)
    out = []
    for i in range(n - 1):
        p0, p1 = vals[max(0, i - 1)], vals[i]
        p2, p3 = vals[i + 1], vals[min(n - 1, i + 2)]
        for k in range(per):
            t = k / per
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(vals[-1])
    return np.array(out)


# ---------------------------------------------------------------- materials
TITANIUM = mat("titanium", [0.42, 0.45, 0.49], 0.9, 0.28)
DARK_GLASS = mat("dark_glass", [0.025, 0.04, 0.07], 0.25, 0.12)
SCREEN = mat("screen", [0.015, 0.055, 0.11], 0.1, 0.08, [0.01, 0.05, 0.1])
PCB = mat("pcb", [0.035, 0.11, 0.085], 0.2, 0.55)
GRAPHITE = mat("graphite", [0.07, 0.085, 0.11], 0.25, 0.5)
COPPER = mat("copper", [0.72, 0.36, 0.16], 0.9, 0.3)
GUNMETAL = mat("gunmetal", [0.16, 0.19, 0.23], 0.8, 0.35)
SILVER = mat("silver", [0.68, 0.71, 0.75], 0.92, 0.25)
RUBBER = mat("rubber", [0.025, 0.028, 0.033], 0.0, 0.92)
CAR_PAINT = mat("car_paint", [0.045, 0.18, 0.36], 0.72, 0.24)
CAR_PAINTS = {
    "blue": CAR_PAINT,
    "silver": mat("car_silver", [0.62, 0.65, 0.69], 0.82, 0.24),
    "red": mat("car_red", [0.55, 0.07, 0.08], 0.72, 0.24),
    "white": mat("car_white", [0.82, 0.84, 0.86], 0.45, 0.26),
    "orange": mat("car_orange", [0.72, 0.38, 0.08], 0.72, 0.24),
    "grey": mat("car_grey", [0.32, 0.35, 0.39], 0.78, 0.26),
    "navy": mat("car_navy", [0.06, 0.13, 0.25], 0.78, 0.24),
    "darkred": mat("car_darkred", [0.38, 0.06, 0.07], 0.72, 0.26),
    "graphite": mat("car_graphite", [0.2, 0.24, 0.29], 0.8, 0.26),
}
STEEL = mat("steel", [0.55, 0.59, 0.64], 0.95, 0.2)
FRIDGE_STEEL = mat("fridge_steel", [0.5, 0.54, 0.59], 0.86, 0.3)
CHIP = mat("chip", [0.035, 0.04, 0.045], 0.35, 0.35)
WHITE_PLASTIC = mat("white_plastic", [0.82, 0.85, 0.88], 0.05, 0.42)
HOT = mat("hot_copper", [0.66, 0.3, 0.12], 0.85, 0.35)
GOLD = mat("gold", [0.78, 0.6, 0.25], 0.95, 0.25)
ALUMINUM = mat("aluminum", [0.72, 0.76, 0.8], 0.92, 0.28)


# ---------------------------------------------------------------- builder
class Builder:
    def __init__(self):
        self.scene = trimesh.Scene()
        self.components: list[str] = []

    def add(self, name, mesh, material):
        if not isinstance(mesh, trimesh.Trimesh):
            mesh = merge(mesh)
        mesh.visual = trimesh.visual.TextureVisuals(material=material)
        self.scene.add_geometry(mesh, node_name=name, geom_name=name)
        self.components.append(name)

    def save(self, slug, scale=None):
        path = OUT / f"{slug}.glb"
        if scale is not None:
            sx, sy, sz = scale
            for geo in self.scene.geometry.values():
                geo.apply_scale([sx, sy, sz])
        # Write area-weighted vertex normals into the GLB for correct lighting in every viewer.
        for geo in self.scene.geometry.values():
            tri = geo.triangles
            fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            vn = np.zeros((len(geo.vertices), 3))
            np.add.at(vn, geo.faces.reshape(-1), np.repeat(fn, 3, axis=0))
            vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
            geo.vertex_normals = vn
        self.scene.export(path, include_normals=True)
        raw = path.read_bytes()
        bounds = self.scene.bounds
        meta = {
            "slug": slug, "file": f"{slug}.glb", "nodes": self.components,
            "polygons": int(sum(len(g.faces) for g in self.scene.geometry.values())),
            "vertices": int(sum(len(g.vertices) for g in self.scene.geometry.values())),
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "bounds": {"min": [round(float(v), 3) for v in bounds[0]], "max": [round(float(v), 3) for v in bounds[1]]},
        }
        print(f"{slug}: {meta['polygons']} triangles, {len(raw) // 1024} KB, nodes={len(self.components)}")
        return meta
