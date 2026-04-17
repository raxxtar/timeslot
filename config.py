"""
config.py — Load and save user settings from/to config.json.
All settings live in ~/TimeSlot/data/config.json alongside the CSV data.
"""

import json
from pathlib import Path

DATA_DIR = Path.home() / "TimeSlot" / "data"
CONFIG_PATH = DATA_DIR / "config.json"

DEFAULTS: dict = {
    "slot_duration": 15,
    "notification_lead_time": 3,
    "default_entry": "---",
    "quick_tags": [
        {"label": "Deep Work", "entry": "Deep work"},
        {"label": "Meeting",   "entry": "In a meeting"},
        {"label": "Break",     "entry": "On a break"},
        {"label": "Admin",     "entry": "Admin tasks"},
        {"label": "Learning",  "entry": "Learning"},
    ],
    "active_hours_start": None,
    "active_hours_end": None,
    "start_on_boot": True,
    "csv_directory": str(Path.home() / "TimeSlot" / "data"),
    "notification_sound": True,
}


def load() -> dict:
    """Return config dict, merged with defaults for any missing keys."""
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            saved = json.load(f)
        cfg = DEFAULTS.copy()
        cfg.update(saved)
        return cfg
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    save(DEFAULTS)
    return DEFAULTS.copy()


def save(cfg: dict) -> None:
    """Persist config dict to disk."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
