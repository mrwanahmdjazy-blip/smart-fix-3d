"""Render category preview PNGs from the generated GLB models.

A small dependency-free software rasterizer (orthographic, z-buffer, padded lighting)
uses the real GLB triangles so previews always match the shipped assets.
Run from the backend folder:  .venv/Scripts/python.exe scripts/render_previews.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model_kit import OUT  # noqa: E402
from model_profiles import MODEL_PROFILES  # noqa: E402

STYLES_JSON = Path(__file__).resolve().parents[2] / "frontend" / "src" / "viewer" / "model_styles.json"
PALETTES: dict[str, dict[str, str]] = {}
if STYLES_JSON.exists():
    PALETTES = json.loads(STYLES_JSON.read_text(encoding="utf-8"))

PREVIEW_DIR = OUT.parent / "previews"
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

FINAL = (1000, 720)
SS = 1.4
W, H = int(FINAL[0] * SS), int(FINAL[1] * SS)

# slug -> (base colour, metalness, roughness)
STYLES = {
    "frame": ("#9ba7b6", 0.92, 0.26), "chassis": ("#9ba7b6", 0.9, 0.28), "screen_lid": ("#8e9aab", 0.9, 0.28),
    "back_glass": ("#0c1d33", 0.35, 0.1), "display": ("#07192f", 0.15, 0.1), "display_panel": ("#07192f", 0.15, 0.1),
    "windows": ("#09203a", 0.4, 0.08), "battery": ("#1b2432", 0.25, 0.5), "logic_board": ("#0b3c35", 0.25, 0.48),
    "motherboard": ("#0b3040", 0.25, 0.48), "control_board": ("#0b3c35", 0.25, 0.48), "rear_camera": ("#0d1119", 0.45, 0.3),
    "front_camera": ("#0d1119", 0.45, 0.3), "charging_port": ("#b9c4d0", 0.95, 0.22), "speaker": ("#2a3545", 0.6, 0.4),
    "speakers": ("#2a3545", 0.6, 0.4), "wireless_coil": ("#d9853f", 0.9, 0.3), "keyboard": ("#111a28", 0.25, 0.55),
    "trackpad": ("#0e1d31", 0.3, 0.12), "hinge": ("#374355", 0.8, 0.35), "cpu": ("#212d3d", 0.45, 0.3),
    "gpu": ("#1d2a3c", 0.45, 0.3), "ram": ("#0d4040", 0.25, 0.45), "ssd": ("#2b3a4d", 0.65, 0.35),
    "cooling_fan": ("#3a485c", 0.75, 0.35), "fan": ("#3a485c", 0.75, 0.35), "heat_pipes": ("#d9853f", 0.88, 0.3),
    "body": ("#0d3d6b", 0.78, 0.22), "wheels": ("#14181e", 0.2, 0.88), "brake_discs": ("#bcc7d3", 0.95, 0.22),
    "engine_block": ("#3a4658", 0.8, 0.36), "radiator": ("#8795a7", 0.85, 0.3), "coolant_reservoir": ("#cfe6f6", 0.1, 0.3),
    "battery_12v": ("#1c2634", 0.35, 0.5), "alternator": ("#97a4b4", 0.9, 0.28), "transmission": ("#4a586b", 0.8, 0.35),
    "exhaust": ("#7b8797", 0.88, 0.3), "front_suspension": ("#d9853f", 0.85, 0.32), "steering_rack": ("#465468", 0.8, 0.35),
    "cabinet": ("#8b97a6", 0.86, 0.3), "doors": ("#96a2b1", 0.88, 0.28), "door_seal": ("#1c222b", 0.05, 0.85),
    "shelves": ("#d5e5f2", 0.1, 0.25), "compressor": ("#2e3a4a", 0.75, 0.4), "condenser_coils": ("#d9853f", 0.9, 0.3),
    "evaporator_coils": ("#c1ccd7", 0.92, 0.25), "defrost_heater": ("#e0763a", 0.7, 0.35),     "thermostat": ("#dbe7f1", 0.1, 0.4), "mid_frame": ("#9aa8b8", 0.92, 0.28), "interior": ("#3a4352", 0.05, 0.85),
}
DEFAULT_STYLE = ("#6e7f95", 0.65, 0.4)

EYE_BY_CATEGORY = {
    "smartphone": (0.58, 0.24, -0.78),
    "laptop": (0.58, 0.40, 0.70),
    "car": (0.80, 0.30, 0.52),
    "refrigerator": (0.52, 0.28, 0.80),
}
EYE = {
    "smartphone": (0.58, 0.24, -0.78),
    "laptop": (0.58, 0.40, 0.70),
    "car": (0.80, 0.30, 0.52),
    "refrigerator": (0.52, 0.28, 0.80),
}
SKIP_NODES = {"coolant_reservoir"}  # translucent tank rendered opaque looks like a blob; keep it visible only slightly


def hex_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32) / 255.0


def load_triangles(slug):
    scene = trimesh.load(OUT / f"{slug}.glb", force="scene")
    tris, cols, metal, rough = [], [], [], []
    for node in scene.graph.nodes_geometry:
        if node in SKIP_NODES:
            continue
        matrix, geom_name = scene.graph.get(node)
        geom = scene.geometry[geom_name]
        t = geom.triangles.copy()
        if matrix is not None:
            m = np.asarray(matrix, dtype=float)
            flat = t.reshape(-1, 3)
            flat = (flat @ m[:3, :3].T) + m[:3, 3]
            t = flat.reshape(-1, 3, 3)
        n = len(t)
        base_hex, mt, rg = STYLES.get(node, DEFAULT_STYLE)
        pal = PALETTES.get(slug, {})
        if node in pal:
            base_hex = pal[node]
        elif slug == "smartphone" and node == "frame":
            base_hex = "#9ba7b6"
        tris.append(t)
        cols.append(np.tile(hex_rgb(base_hex), (n, 1)))
        metal.append(np.full(n, mt))
        rough.append(np.full(n, rg))
    return np.vstack(tris), np.vstack(cols), np.concatenate(metal), np.concatenate(rough)


def background(w, h, glow_xy):
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    top = np.array([11, 23, 42], dtype=np.float32)
    bot = np.array([4, 8, 17], dtype=np.float32)
    img = np.broadcast_to(top * (1 - yy[..., None]) + bot * yy[..., None], (h, w, 3)).copy()
    xs = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    ys = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    # soft cyan atmosphere behind the object
    dx = (xs - 0.5) / 0.42
    dy = (ys - 0.46) / 0.40
    halo = np.exp(-(dx * dx + dy * dy) * 1.8) * 0.30
    img += halo[..., None] * np.array([20, 110, 88], dtype=np.float32)
    # stage glow under the object
    gx, gy = glow_xy
    dx = (xs - gx) / 0.30
    dy = (ys - gy) / 0.055
    stage = np.exp(-(dx * dx + dy * dy) * 1.4) * 0.35
    img += stage[..., None] * np.array([26, 150, 118], dtype=np.float32)
    return np.clip(img, 0, 255)


def render(slug):
    tris, base, metal, rough = load_triangles(slug)
    flat = tris.reshape(-1, 3)
    center = (flat.min(axis=0) + flat.max(axis=0)) / 2.0

    category = MODEL_PROFILES.get(slug, {}).get("category", "")
    eye_dir = np.array(EYE.get(slug) or EYE_BY_CATEGORY.get(category, (0.6, 0.4, 0.68)), dtype=np.float32)
    eye_dir /= np.linalg.norm(eye_dir)
    f = -eye_dir
    up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)

    rel = flat - center
    uc = rel @ r
    vc = rel @ u
    extent_u = uc.max() - uc.min()
    extent_v = vc.max() - vc.min()
    scale = min(W * 0.82 / extent_u, H * 0.80 / extent_v)
    cu, cv = (uc.max() + uc.min()) / 2.0, (vc.max() + vc.min()) / 2.0
    # per-vertex projection
    vx = (W / 2.0 + ((tris.reshape(-1, 3) - center) @ r - cu) * scale).reshape(-1, 3)
    vy = (H / 2.0 - ((tris.reshape(-1, 3) - center) @ u - cv) * scale).reshape(-1, 3)
    vz = ((tris.reshape(-1, 3) - center) @ (-f)).reshape(-1, 3)  # larger = nearer to camera

    # ground glow location
    ground = np.array([center[0], flat[:, 1].min(), center[2]], dtype=np.float32) - center
    gx = W / 2.0 + (float(ground @ r) - cu) * scale / W
    gy = H / 2.0 - (float(ground @ u) - cv) * scale / H
    img = background(W, H, (gx, gy))

    # geometry normals and lighting
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    n = np.cross(v1 - v0, v2 - v0)
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    n = n / np.maximum(ln, 1e-12)
    facing = n @ (-f)
    n = np.where(facing[:, None] < 0, -n, n)

    l1 = -f * 0.55 - r * 0.45 + u * 0.80
    l1 /= np.linalg.norm(l1)
    l2 = -f * 0.35 + r * 0.85 - u * 0.15
    l2 /= np.linalg.norm(l2)
    hv = l1 + (-f)
    hv /= np.linalg.norm(hv)

    diff = np.clip(n @ l1, 0, 1) * 0.95 + np.clip(n @ l2, 0, 1) * 0.35
    amb = 0.40
    spec = np.power(np.clip(n @ hv, 0, 1), 26.0) * (0.12 + 0.55 * metal)
    facing_v = np.clip(n @ (-f), 0, 1)
    rim = np.power(1.0 - facing_v, 2.6) * 0.38
    env = 0.55 + 0.45 * np.clip(n[:, 1] * 0.6 + n[:, 2] * 0.4 + n[:, 0] * 0.2, -1, 1)

    shade = (amb + diff * 0.80) * (0.82 + 0.18 * (1.0 - metal)) + env * 0.18 * metal
    lit = base * shade[:, None]
    lit += spec[:, None] * np.array([1.0, 0.97, 0.92], dtype=np.float32)
    lit += rim[:, None] * np.array([0.16, 0.62, 0.48], dtype=np.float32)
    colors = np.clip(lit, 0, 1) * 255.0

    zbuf = np.full((H, W), -1e9, dtype=np.float32)
    buf = img.astype(np.float32)

    x0, y0 = vx[:, 0], vy[:, 0]
    x1, y1 = vx[:, 1], vy[:, 1]
    x2, y2 = vx[:, 2], vy[:, 2]
    area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
    keep = np.abs(area) > 1e-4
    idxs = np.nonzero(keep)[0]
    for i in idxs:
        ax, ay, bx, by, cx_, cy_ = x0[i], y0[i], x1[i], y1[i], x2[i], y2[i]
        minx = max(int(min(ax, bx, cx_)), 0)
        maxx = min(int(max(ax, bx, cx_)) + 1, W - 1)
        miny = max(int(min(ay, by, cy_)), 0)
        maxy = min(int(max(ay, by, cy_)) + 1, H - 1)
        if maxx < minx or maxy < miny:
            continue
        xs = np.arange(minx, maxx + 1, dtype=np.float32) + 0.5
        ys = np.arange(miny, maxy + 1, dtype=np.float32) + 0.5
        X, Y = np.meshgrid(xs, ys)
        inv = 1.0 / area[i]
        w0 = ((bx - X) * (cy_ - Y) - (cx_ - X) * (by - Y)) * inv
        w1 = ((cx_ - X) * (ay - Y) - (ax - X) * (cy_ - Y)) * inv
        w2 = 1.0 - w0 - w1
        mask = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        if not mask.any():
            continue
        z = w0 * vz[i, 0] + w1 * vz[i, 1] + w2 * vz[i, 2]
        sub_z = zbuf[miny:maxy + 1, minx:maxx + 1]
        upd = mask & (z > sub_z)
        if not upd.any():
            continue
        sub_z[upd] = z[upd]
        buf[miny:maxy + 1, minx:maxx + 1][upd] = colors[i]

    out = Image.fromarray(np.clip(buf, 0, 255).astype(np.uint8), "RGB")
    out = out.resize(FINAL, Image.LANCZOS)
    dest = PREVIEW_DIR / f"{slug}.png"
    out.save(dest, optimize=True)
    print(f"preview {slug}: {dest.stat().st_size // 1024} KB, {len(tris)} triangles rendered")


if __name__ == "__main__":
    slugs = sys.argv[1:] or list(MODEL_PROFILES.keys())
    for s in slugs:
        render(s)
