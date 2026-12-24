"""Generate SMART FIX 3D original educational GLB models.

Every supported catalog model gets its own GLB asset and palette, built from its design
profile in model_profiles.py. These are original, representative educational assets
(not manufacturer CAD). Every component is a named mesh so the viewer can inspect,
isolate and highlight it.

Run from the backend folder:  .venv/Scripts/python.exe scripts/generate_models.py
Then render preview images with:  .venv/Scripts/python.exe scripts/render_previews.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_car import build_car  # noqa: E402
from build_fridge import build_fridge  # noqa: E402
from build_laptop import build_laptop  # noqa: E402
from build_phone import build_phone  # noqa: E402
from model_kit import OUT  # noqa: E402
from model_profiles import MODEL_PROFILES  # noqa: E402

BUILDERS = {
    "smartphone": build_phone,
    "laptop": build_laptop,
    "car": build_car,
    "refrigerator": build_fridge,
}

STYLES_JSON = Path(__file__).resolve().parents[2] / "frontend" / "src" / "viewer" / "model_styles.json"


def main(only: list[str] | None = None):
    manifest = []
    styles: dict[str, dict[str, str]] = {}
    for slug, profile in MODEL_PROFILES.items():
        styles[slug] = profile.get("palette", {})
        if only and slug not in only:
            continue
        builder = BUILDERS[profile["category"]]
        meta = builder(profile.get("params", {}), slug)
        manifest.append(meta)
    if only:
        # Keep the existing manifest entries for models that were not rebuilt.
        manifest_path = OUT.parent / "asset_manifest.json"
        if manifest_path.exists():
            current = {m["slug"]: m for m in json.loads(manifest_path.read_text(encoding="utf-8"))}
            for m in manifest:
                current[m["slug"]] = m
            manifest = [current[s] for s in MODEL_PROFILES if s in current]
    path = OUT.parent / "asset_manifest.json"
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    total = sum(m["polygons"] for m in manifest)
    print(f"Asset manifest written: {len(manifest)} models, {total} triangles total.")
    STYLES_JSON.parent.mkdir(parents=True, exist_ok=True)
    STYLES_JSON.write_text(json.dumps(styles, indent=2), encoding="utf-8")
    print(f"Model palettes written: {STYLES_JSON}")


if __name__ == "__main__":
    main(sys.argv[1:] or None)
