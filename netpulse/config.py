"""Configuration persistence and modern minimalist themes for NetPulse."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

APP_NAME = "NetPulse"
APP_VERSION = "1.1.0"

CONFIG_DIR = Path.home() / ".netpulse"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_CONFIG: dict[str, Any] = {
    "mode": "card",           # "card" | "pill" | "vertical"
    "theme": "midnight",      # "midnight" | "emerald" | "ocean" | "arctic"
    "unit": "bytes_auto",     # "bytes_auto" | "bits_auto" | "MBps" | "Mbps"
    "opacity": 0.96,
    "always_on_top": True,
    "refresh_ms": 1000,
    "interface": "ALL",
    "show_ping": True,
    "show_graph": True,
    "x": None,
    "y": None,
}

THEMES: dict[str, dict[str, str]] = {
    "midnight": {
        "label": "Obsidian Dark",
        "bg": "#0A0A0C",
        "surface": "#141418",
        "surface_hover": "#22222A",
        "border": "#23232B",
        "text": "#FFFFFF",
        "muted": "#7C7C8A",
        "down": "#00E5FF",
        "down_dim": "#07343D",
        "up": "#FF4D8D",
        "up_dim": "#3B1022",
        "good": "#22C55E",
        "warn": "#F59E0B",
        "bad": "#EF4444",
        "accent": "#FFFFFF",
        "grid": "#1B1B22",
    },
    "emerald": {
        "label": "Emerald Dark",
        "bg": "#080F0C",
        "surface": "#101D18",
        "surface_hover": "#1A2E26",
        "border": "#1C3128",
        "text": "#F8FAFC",
        "muted": "#789689",
        "down": "#10B981",
        "down_dim": "#0B2E22",
        "up": "#F59E0B",
        "up_dim": "#3A2807",
        "good": "#22C55E",
        "warn": "#F59E0B",
        "bad": "#EF4444",
        "accent": "#10B981",
        "grid": "#14241E",
    },
    "ocean": {
        "label": "Slate Blue",
        "bg": "#08111F",
        "surface": "#101E33",
        "surface_hover": "#192D4B",
        "border": "#1E3250",
        "text": "#F8FAFC",
        "muted": "#7A8CA8",
        "down": "#38BDF8",
        "down_dim": "#0C2D42",
        "up": "#FB7185",
        "up_dim": "#3D1823",
        "good": "#34D399",
        "warn": "#FBBF24",
        "bad": "#F87171",
        "accent": "#38BDF8",
        "grid": "#13243C",
    },
    "arctic": {
        "label": "Pure Light",
        "bg": "#FFFFFF",
        "surface": "#F4F4F6",
        "surface_hover": "#E8E8ED",
        "border": "#E2E2E8",
        "text": "#09090B",
        "muted": "#71717A",
        "down": "#2563EB",
        "down_dim": "#DBEAFE",
        "up": "#E11D48",
        "up_dim": "#FFE4E6",
        "good": "#16A34A",
        "warn": "#D97706",
        "bad": "#DC2626",
        "accent": "#09090B",
        "grid": "#ECECF0",
    },
}


def load_config() -> dict[str, Any]:
    """Load saved settings merged with defaults."""
    cfg = DEFAULT_CONFIG.copy()
    try:
        if CONFIG_FILE.exists():
            raw = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for key in DEFAULT_CONFIG:
                    if key in raw:
                        cfg[key] = raw[key]
    except (OSError, json.JSONDecodeError):
        pass

    if cfg["theme"] not in THEMES:
        cfg["theme"] = DEFAULT_CONFIG["theme"]
    if cfg["mode"] not in ("card", "pill", "vertical"):
        cfg["mode"] = DEFAULT_CONFIG["mode"]
    try:
        cfg["opacity"] = max(0.45, min(1.0, float(cfg["opacity"])))
    except (TypeError, ValueError):
        cfg["opacity"] = DEFAULT_CONFIG["opacity"]
    try:
        cfg["refresh_ms"] = max(500, min(5000, int(cfg["refresh_ms"])))
    except (TypeError, ValueError):
        cfg["refresh_ms"] = DEFAULT_CONFIG["refresh_ms"]
    return cfg


def save_config(cfg: dict[str, Any]) -> None:
    """Persist settings safely to disk."""
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        tmp = CONFIG_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        tmp.replace(CONFIG_FILE)
    except OSError:
        pass
