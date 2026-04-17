"""
storage.py — All CSV read/write operations.

One CSV file per calendar month: timeslot_YYYY-MM.csv
Each row represents one time slot.

Atomic writes: new data is written to a temp file in the same directory,
then os.replace() swaps it in — so a crash never corrupts the CSV.
"""

import csv
import os
import tempfile
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Dict, List, Optional

COLUMNS = ["date", "slot_start", "slot_end", "entry", "tag", "source", "edited"]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _csv_path(cfg: dict, for_date: date) -> Path:
    directory = Path(cfg["csv_directory"])
    directory.mkdir(parents=True, exist_ok=True)
    return directory / f"timeslot_{for_date.strftime('%Y-%m')}.csv"


def _read_all(path: Path) -> List[Dict]:
    """Read every row in a monthly CSV file."""
    if not path.exists():
        return []
    with open(path, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader)


def _write_atomic(path: Path, rows: List[Dict]) -> None:
    """Write rows to a temp file, then atomically replace the target."""
    directory = path.parent
    fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def append_slot(
    cfg: dict,
    slot_start: datetime,
    slot_end: datetime,
    entry: str,
    tag: str,
    source: str,
) -> None:
    """
    Append one slot row to the monthly CSV.
    Silently skips if an entry for this slot already exists (idempotent).
    source must be one of: 'manual', 'default', 'backfill'.
    """
    path = _csv_path(cfg, slot_start.date())
    rows = _read_all(path)

    date_str  = slot_start.strftime("%Y-%m-%d")
    start_str = slot_start.strftime("%H:%M")

    # Idempotency guard
    for r in rows:
        if r.get("date") == date_str and r.get("slot_start") == start_str:
            return

    rows.append({
        "date":       date_str,
        "slot_start": start_str,
        "slot_end":   slot_end.strftime("%H:%M"),
        "entry":      entry[:50],
        "tag":        tag,
        "source":     source,
        "edited":     "FALSE",
    })
    _write_atomic(path, rows)


def read_date(cfg: dict, for_date: date) -> List[Dict]:
    """Return all rows for a given calendar date, sorted by slot_start."""
    path = _csv_path(cfg, for_date)
    date_str = for_date.strftime("%Y-%m-%d")
    rows = [r for r in _read_all(path) if r.get("date") == date_str]
    rows.sort(key=lambda r: r.get("slot_start", ""))
    return rows


def edit_slot(
    cfg: dict,
    for_date: date,
    slot_start_str: str,
    new_entry: str,
    new_tag: str,
) -> None:
    """Edit an existing slot entry in-place; sets edited=TRUE."""
    path = _csv_path(cfg, for_date)
    rows = _read_all(path)
    date_str = for_date.strftime("%Y-%m-%d")
    for row in rows:
        if row.get("date") == date_str and row.get("slot_start") == slot_start_str:
            row["entry"]  = new_entry[:50]
            row["tag"]    = new_tag
            row["edited"] = "TRUE"
            break
    _write_atomic(path, rows)


def get_last_logged_slot(cfg: dict) -> Optional[datetime]:
    """
    Return the slot_end datetime of the most recently logged slot,
    or None if no data exists yet.
    Searches backwards up to 7 days.
    """
    today = date.today()
    for days_back in range(8):
        check = today - timedelta(days=days_back)
        rows = read_date(cfg, check)
        if rows:
            last = rows[-1]
            dt_str = f"{last['date']} {last['slot_end']}"
            return datetime.strptime(dt_str, "%Y-%m-%d %H:%M")
    return None
