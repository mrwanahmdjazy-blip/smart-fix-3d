"""Per-model design profiles for the SMART FIX 3D catalog.

Each supported device model gets its own GLB asset, its own preview render and its own
palette. The profiles are representative educational designs (not manufacturer CAD):
they follow the real visual family of each model (camera layout, cutouts, door layout,
body style and colour) so models in the same category do not look identical.
"""
from __future__ import annotations


def _palette(**colors):
    return {k.replace("_", "_"): v for k, v in colors.items() if v}


MODEL_PROFILES: dict[str, dict] = {
    # ------------------------------------------------------------------ smartphones
    "apple-iphone-13": {
        "category": "smartphone",
        "params": {"camera": "diag_dual", "cutout": "notch", "corner": 0.13, "scale": (1.0, 1.0, 1.0)},
        "palette": _palette(frame="#97a3b3", back_glass="#2a3f5a", display="#0d3a6b", rear_camera="#1b2430", front_camera="#141b24"),
    },
    "apple-iphone-14": {
        "category": "smartphone",
        "params": {"camera": "diag_dual", "cutout": "notch", "corner": 0.13, "scale": (1.0, 1.01, 1.0), "lens": 1.12},
        "palette": _palette(frame="#c3ccd5", back_glass="#3f5f96", display="#0c3f7a", rear_camera="#1c2733", front_camera="#141b24"),
    },
    "apple-iphone-15": {
        "category": "smartphone",
        "params": {"camera": "diag_dual", "cutout": "island", "corner": 0.125, "scale": (1.0, 1.01, 0.97)},
        "palette": _palette(frame="#e2c9c6", back_glass="#e6b8bf", display="#123c72", rear_camera="#26303d", front_camera="#1b232c"),
    },
    "apple-iphone-15-pro": {
        "category": "smartphone",
        "params": {"camera": "triple_island", "cutout": "island", "corner": 0.125, "scale": (1.0, 1.01, 1.0)},
        "palette": _palette(frame="#b5b1a8", back_glass="#4a4e55", display="#0e3a75", rear_camera="#1d242d", front_camera="#141b24"),
    },
    "apple-iphone-16": {
        "category": "smartphone",
        "params": {"camera": "vert_dual_pill", "cutout": "island", "corner": 0.125, "scale": (1.0, 1.02, 0.98)},
        "palette": _palette(frame="#9fc9c2", back_glass="#3d8f88", display="#123e70", rear_camera="#222d38", front_camera="#18212a"),
    },
    "samsung-galaxy-s21-5g": {
        "category": "smartphone",
        "params": {"camera": "samsung_vert", "cutout": "punch_center", "corner": 0.115, "scale": (1.0, 1.02, 0.96)},
        "palette": _palette(frame="#8d87a3", back_glass="#6f6885", display="#0a2f5c", rear_camera="#1d222b", front_camera="#141920"),
    },
    "samsung-galaxy-s23-5g": {
        "category": "smartphone",
        "params": {"camera": "samsung_vert", "cutout": "punch_center", "corner": 0.095, "scale": (0.98, 1.0, 0.96)},
        "palette": _palette(frame="#454b54", back_glass="#343940", display="#0a2a50", rear_camera="#15191f", front_camera="#10141a"),
    },
    "samsung-galaxy-s24-5g": {
        "category": "smartphone",
        "params": {"camera": "samsung_vert", "cutout": "punch_center", "corner": 0.065, "scale": (0.98, 1.0, 0.95)},
        "palette": _palette(frame="#b9bdc4", back_glass="#8f949c", display="#0c305e", rear_camera="#20262e", front_camera="#151a21"),
    },
    "samsung-galaxy-a54-5g": {
        "category": "smartphone",
        "params": {"camera": "samsung_island", "cutout": "punch_center", "corner": 0.11, "scale": (1.0, 1.05, 0.98)},
        "palette": _palette(frame="#a894c2", back_glass="#8b76ab", display="#0a2f5c", rear_camera="#221f2e", front_camera="#161420"),
    },
    "google-pixel-6": {
        "category": "smartphone",
        "params": {"camera": "visor", "cutout": "punch_center", "corner": 0.12, "scale": (1.0, 1.04, 0.99), "lens_xs": (-0.25, -0.06)},
        "palette": _palette(frame="#7c9a93", back_glass="#5d8f86", display="#0b3260", rear_camera="#232a2e", front_camera="#151b1d"),
    },
    "google-pixel-7": {
        "category": "smartphone",
        "params": {"camera": "visor", "cutout": "punch_center", "corner": 0.115, "scale": (1.0, 1.01, 0.99), "lens_xs": (-0.21, 0.0)},
        "palette": _palette(frame="#c7c9cc", back_glass="#dfe1e3", display="#0b3366", rear_camera="#3a4048", front_camera="#161b20"),
    },
    "google-pixel-8": {
        "category": "smartphone",
        "params": {"camera": "visor", "cutout": "punch_center", "corner": 0.105, "scale": (0.98, 0.99, 0.98), "lens_xs": (-0.16, 0.09)},
        "palette": _palette(frame="#c9a79f", back_glass="#d9b3aa", display="#0b3366", rear_camera="#3a4048", front_camera="#161b20"),
    },
    "xiaomi-redmi-note-13": {
        "category": "smartphone",
        "params": {"camera": "square_quad", "cutout": "punch_center", "corner": 0.10, "scale": (1.02, 1.07, 0.97)},
        "palette": _palette(frame="#464c56", back_glass="#30353d", display="#0a2f60", rear_camera="#15181d", front_camera="#101318"),
    },
    "oneplus-11-5g": {
        "category": "smartphone",
        "params": {"camera": "circle", "cutout": "punch_left", "corner": 0.105, "scale": (1.01, 1.05, 0.98)},
        "palette": _palette(frame="#4b5159", back_glass="#373c43", display="#0b3260", rear_camera="#161a1f", front_camera="#101418"),
    },
    "huawei-p30": {
        "category": "smartphone",
        "params": {"camera": "vert_triple", "cutout": "teardrop", "corner": 0.115, "scale": (0.99, 1.03, 0.95)},
        "palette": _palette(frame="#b7cbd8", back_glass="#a9c7da", display="#0b3366", rear_camera="#202830", front_camera="#141a20"),
    },

    # ------------------------------------------------------------------ laptops
    "dell-xps-13-9310": {
        "category": "laptop",
        "params": {"bezel": 0.05, "trackpad": (1.04, 0.58), "scale": (0.96, 0.95, 0.92)},
        "palette": _palette(chassis="#b9bec5", screen_lid="#b9bec5", display_panel="#0c355f", keyboard="#1c2027", trackpad="#26303d", speakers="#3a4350", hinge="#4b5563"),
    },
    "lenovo-thinkpad-t14-gen-2": {
        "category": "laptop",
        "params": {"bezel": 0.075, "trackpoint": True, "buttons": True, "scale": (0.97, 0.95, 0.99)},
        "palette": _palette(chassis="#1c1e22", screen_lid="#1c1e22", display_panel="#0b2b4d", keyboard="#101216", trackpad="#1d222b", speakers="#2a303a", hinge="#2e333b"),
    },
    "hp-elitebook-840-g8": {
        "category": "laptop",
        "params": {"bezel": 0.06, "scale": (0.97, 0.95, 0.95)},
        "palette": _palette(chassis="#aeb4bc", screen_lid="#aeb4bc", display_panel="#0c355f", keyboard="#1c2027", trackpad="#28323f", speakers="#3a4350", hinge="#4b5563"),
    },
    "apple-macbook-air-m2": {
        "category": "laptop",
        "params": {"bezel": 0.05, "notch": True, "trackpad": (1.26, 0.68), "scale": (0.93, 0.93, 0.86)},
        "palette": _palette(chassis="#c8c6bf", screen_lid="#c8c6bf", display_panel="#0d3a6b", keyboard="#15171b", trackpad="#252a33", speakers="#3f454f", hinge="#8f918c"),
    },
    "apple-macbook-pro-14-m3": {
        "category": "laptop",
        "params": {"bezel": 0.045, "notch": True, "trackpad": (1.28, 0.70), "scale": (0.99, 0.97, 1.0)},
        "palette": _palette(chassis="#2d3036", screen_lid="#2d3036", display_panel="#0e3a70", keyboard="#0f1114", trackpad="#1d222a", speakers="#343a44", hinge="#1b1e22"),
    },
    "dell-xps-15-9520": {
        "category": "laptop",
        "params": {"bezel": 0.05, "trackpad": (1.24, 0.66), "scale": (1.10, 1.06, 1.08)},
        "palette": _palette(chassis="#b4b9c0", screen_lid="#b4b9c0", display_panel="#0c355f", keyboard="#1b1f26", trackpad="#26303d", speakers="#3a4350", hinge="#4b5563"),
    },
    "lenovo-ideapad-5-15": {
        "category": "laptop",
        "params": {"bezel": 0.09, "scale": (1.08, 1.04, 1.06)},
        "palette": _palette(chassis="#8f969e", screen_lid="#8f969e", display_panel="#0c355f", keyboard="#20242b", trackpad="#2c3745", speakers="#3f4854", hinge="#4b5563"),
    },
    "hp-pavilion-15": {
        "category": "laptop",
        "params": {"bezel": 0.085, "scale": (1.08, 1.05, 1.07)},
        "palette": _palette(chassis="#b6bcc5", screen_lid="#b6bcc5", display_panel="#0c355f", keyboard="#232830", trackpad="#2c3745", speakers="#3f4854", hinge="#77808c"),
    },
    "asus-vivobook-15": {
        "category": "laptop",
        "params": {"bezel": 0.085, "scale": (1.08, 1.04, 1.06)},
        "palette": _palette(chassis="#6f7a8a", screen_lid="#6f7a8a", display_panel="#0c355f", keyboard="#1c2027", trackpad="#283544", speakers="#343e4b", hinge="#4b5563"),
    },
    "acer-aspire-5": {
        "category": "laptop",
        "params": {"bezel": 0.09, "scale": (1.09, 1.05, 1.07)},
        "palette": _palette(chassis="#4a4f57", screen_lid="#4a4f57", display_panel="#0c355f", keyboard="#1a1d22", trackpad="#262f3b", speakers="#333b46", hinge="#3a4049"),
    },
    "microsoft-surface-laptop-5": {
        "category": "laptop",
        "params": {"bezel": 0.05, "trackpad": (1.14, 0.62), "scale": (1.0, 1.08, 0.98)},
        "palette": _palette(chassis="#c0c3c8", screen_lid="#c0c3c8", display_panel="#0d355f", keyboard="#2b3038", trackpad="#34404f", speakers="#444c58", hinge="#8a8f96"),
    },

    # ------------------------------------------------------------------ cars
    "toyota-corolla-2018-2021": {
        "category": "car",
        "params": {"paint_mat": "silver", "scale": (1.0, 1.0, 1.0)},
        "palette": _palette(body="#b9bec4", windows="#16395a", wheels="#2b3139", interior="#2c3037"),
    },
    "honda-civic-2019-2021": {
        "category": "car",
        "params": {"paint_mat": "red", "scale": (1.0, 0.97, 1.0)},
        "palette": _palette(body="#b3282d", windows="#16395a", wheels="#2b3139", interior="#2a2d33"),
    },
    "hyundai-elantra-2021-2023": {
        "category": "car",
        "params": {"paint_mat": "blue", "scale": (1.01, 0.98, 1.0)},
        "palette": _palette(body="#2b5d9e", windows="#16395a", wheels="#2b3139", interior="#22262c"),
    },
    "toyota-camry-2018-2024": {
        "category": "car",
        "params": {"paint_mat": "white", "scale": (1.05, 1.02, 1.03)},
        "palette": _palette(body="#dfe3e6", windows="#16395a", wheels="#2b3139", interior="#2a2e35"),
    },
    "toyota-yaris-2020-2023": {
        "category": "car",
        "params": {"paint_mat": "orange", "scale": (0.88, 1.0, 0.95)},
        "palette": _palette(body="#d98a2b", windows="#16395a", wheels="#2b3139", interior="#24272c"),
    },
    "honda-accord-2018-2022": {
        "category": "car",
        "params": {"paint_mat": "grey", "scale": (1.06, 1.0, 1.04)},
        "palette": _palette(body="#707983", windows="#16395a", wheels="#2b3139", interior="#22262c"),
    },
    "nissan-altima-2019-2023": {
        "category": "car",
        "params": {"paint_mat": "navy", "scale": (1.05, 1.01, 1.03)},
        "palette": _palette(body="#2a5f9c", windows="#16395a", wheels="#2b3139", interior="#24282e"),
    },
    "kia-cerato-2019-2023": {
        "category": "car",
        "params": {"paint_mat": "darkred", "scale": (0.98, 1.0, 0.99)},
        "palette": _palette(body="#a5343a", windows="#16395a", wheels="#2b3139", interior="#2a2c31"),
    },
    "hyundai-sonata-2020-2023": {
        "category": "car",
        "params": {"paint_mat": "graphite", "scale": (1.06, 0.97, 1.04)},
        "palette": _palette(body="#6a7684", windows="#16395a", wheels="#2b3139", interior="#262a31"),
    },

    # ------------------------------------------------------------------ refrigerators
    "samsung-rf28r7201sr": {
        "category": "refrigerator",
        "params": {"fridge_type": "french", "dispenser": True, "scale": (1.0, 1.0, 1.0)},
        "palette": _palette(cabinet="#aab2ba", doors="#b6bec6", shelves="#e3edf5", door_seal="#252b33", compressor="#414f63"),
    },
    "samsung-rf23m8070sr": {
        "category": "refrigerator",
        "params": {"fridge_type": "french", "dispenser": True, "scale": (0.94, 0.93, 0.98)},
        "palette": _palette(cabinet="#a1aab3", doors="#adb6bf", shelves="#e3edf5", door_seal="#252b33", compressor="#414f63"),
    },
    "lg-lrfxs2503s": {
        "category": "refrigerator",
        "params": {"fridge_type": "french", "dispenser": True, "scale": (0.95, 0.96, 1.04)},
        "palette": _palette(cabinet="#98a1aa", doors="#a5aeb8", shelves="#e3edf5", door_seal="#252b33", compressor="#414f63"),
    },
    "bosch-b36cd50sns": {
        "category": "refrigerator",
        "params": {"fridge_type": "french", "dispenser": True, "scale": (1.0, 1.02, 1.03)},
        "palette": _palette(cabinet="#33373c", doors="#3d4147", shelves="#dde6ee", door_seal="#191c20", compressor="#2f3a47", thermostat="#c8d2dc"),
    },
    "whirlpool-wrs325sdhz": {
        "category": "refrigerator",
        "params": {"fridge_type": "side", "scale": (1.06, 1.0, 1.05)},
        "palette": _palette(cabinet="#dde1e4", doors="#e7eaed", shelves="#eef3f8", door_seal="#2a3038", compressor="#4a586b", thermostat="#f2f5f8"),
    },
    "lg-lrfws2906s": {
        "category": "refrigerator",
        "params": {"fridge_type": "side", "scale": (1.07, 1.0, 1.06)},
        "palette": _palette(cabinet="#a3abb4", doors="#b0b8c1", shelves="#eef3f8", door_seal="#252b33", compressor="#414f63"),
    },
    "haier-hrf-521y": {
        "category": "refrigerator",
        "params": {"fridge_type": "side", "scale": (1.05, 1.02, 1.04)},
        "palette": _palette(cabinet="#4a4f56", doors="#585e66", shelves="#e3edf5", door_seal="#1c2025", compressor="#39434f", thermostat="#d7e0e8"),
    },
    "frigidaire-ffht1425vv": {
        "category": "refrigerator",
        "params": {"fridge_type": "top", "scale": (0.94, 0.90, 0.96)},
        "palette": _palette(cabinet="#dfe3e6", doors="#eaeef0", shelves="#f0f4f8", door_seal="#2a3038", compressor="#4a586b", thermostat="#f2f5f8"),
    },
    "whirlpool-wrf535swhz": {
        "category": "refrigerator",
        "params": {"fridge_type": "french", "dispenser": True, "scale": (1.0, 0.99, 1.02)},
        "palette": _palette(cabinet="#e2e5e7", doors="#edeff1", shelves="#f2f6f9", door_seal="#2a3038", compressor="#4a586b", thermostat="#f2f5f8"),
    },
}


CATEGORY_FILES = {
    "smartphone": "smartphone",
    "laptop": "laptop",
    "car": "car",
    "refrigerator": "refrigerator",
}
