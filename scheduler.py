"""
scheduler.py — Wall-clock-aligned slot timer and backfill engine.

Architecture:
  - A single background daemon thread sleeps until the next event
    (notification time or slot boundary) using threading.Event.wait(),
    so there is zero CPU polling.
  - The scheduler calls back into the app via on_notify / on_slot_logged
    (both called from the scheduler thread — callers must dispatch to the
    UI thread themselves via root.after()).
  - submit_entry() is called from the UI thread when the user submits a
    log entry; it sets an event that the scheduler thread checks at slot end.
"""

import threading
import time
from datetime import datetime, timedelta
from typing import Callable, Optional


# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------

def get_slot_boundaries(now: datetime, duration_minutes: int):
    """Return (slot_start, slot_end) for the slot that contains `now`."""
    total_minutes = now.hour * 60 + now.minute
    slot_start_min = (total_minutes // duration_minutes) * duration_minutes
    slot_start = now.replace(
        hour=slot_start_min // 60,
        minute=slot_start_min % 60,
        second=0,
        microsecond=0,
    )
    slot_end = slot_start + timedelta(minutes=duration_minutes)
    return slot_start, slot_end


# ---------------------------------------------------------------------------
# Scheduler
# ---------------------------------------------------------------------------

class Scheduler:
    def __init__(
        self,
        cfg: dict,
        storage_module,
        on_notify: Callable[[datetime, datetime], None],
        on_slot_logged: Callable[[datetime, datetime], None],
    ):
        self._cfg = cfg
        self._storage = storage_module
        self._on_notify = on_notify
        self._on_slot_logged = on_slot_logged

        self._stop_event      = threading.Event()
        self._submitted_event = threading.Event()
        self._pause_lock      = threading.Lock()
        self._paused_until: Optional[datetime] = None

        self._thread: Optional[threading.Thread] = None

        # Exposed to the rest of the app for tooltip / popup ownership
        self.current_slot_start: Optional[datetime] = None
        self.current_slot_end:   Optional[datetime] = None

    # -- Public API ----------------------------------------------------------

    def start(self) -> None:
        self._backfill_missed()
        self._thread = threading.Thread(
            target=self._run, daemon=True, name="TimeslotScheduler"
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()

    def pause(self, until: Optional[datetime] = None) -> None:
        """Pause notifications until `until` (or indefinitely if None)."""
        with self._pause_lock:
            self._paused_until = until if until is not None else datetime.max

    def resume(self) -> None:
        with self._pause_lock:
            self._paused_until = None

    def is_paused(self) -> bool:
        with self._pause_lock:
            if self._paused_until is None:
                return False
            if datetime.now() >= self._paused_until:
                self._paused_until = None
                return False
            return True

    def submit_entry(self, entry: str, tag: str) -> None:
        """Called from the UI thread when the user submits a log entry."""
        if self.current_slot_start and self.current_slot_end:
            self._storage.append_slot(
                self._cfg,
                self.current_slot_start,
                self.current_slot_end,
                entry, tag, "manual",
            )
            self._submitted_event.set()

    def get_countdown(self) -> str:
        """Return a human-readable string for the tray tooltip."""
        if not self.current_slot_end:
            return "Starting…"
        now = datetime.now()
        lead = self._cfg.get("notification_lead_time", 3)
        notify_at = self.current_slot_end - timedelta(minutes=lead)
        target    = notify_at if now < notify_at else self.current_slot_end
        label     = "notify in" if now < notify_at else "slot ends in"
        secs      = max(0, int((target - now).total_seconds()))
        m, s      = divmod(secs, 60)
        slot_str  = self.current_slot_start.strftime("%H:%M") if self.current_slot_start else ""
        return f"{slot_str}  {label} {m}m {s:02d}s"

    # -- Internal ------------------------------------------------------------

    def _wait_until(self, target: datetime) -> bool:
        """
        Sleep in small increments until `target`.
        Returns True if a stop was requested, False otherwise.
        Uses 1-second chunks so the thread stays responsive to stop().
        """
        while True:
            remaining = (target - datetime.now()).total_seconds()
            if remaining <= 0:
                return False
            if self._stop_event.wait(min(remaining, 1.0)):
                return True

    def _is_within_active_hours(self, now: datetime) -> bool:
        start_str = self._cfg.get("active_hours_start")
        end_str   = self._cfg.get("active_hours_end")
        if not start_str or not end_str:
            return True
        sh, sm = map(int, start_str.split(":"))
        eh, em = map(int, end_str.split(":"))
        now_min   = now.hour * 60 + now.minute
        start_min = sh * 60 + sm
        end_min   = eh * 60 + em
        return start_min <= now_min < end_min

    def _backfill_missed(self) -> None:
        """Write backfill rows for any slots missed since last logged slot."""
        last = self._storage.get_last_logged_slot(self._cfg)
        if last is None:
            return
        now      = datetime.now()
        duration = self._cfg.get("slot_duration", 15)
        cursor   = last
        while True:
            slot_start = cursor
            slot_end   = cursor + timedelta(minutes=duration)
            if slot_end > now:
                break
            self._storage.append_slot(
                self._cfg, slot_start, slot_end,
                self._cfg.get("default_entry", "---"), "", "backfill",
            )
            cursor = slot_end

    def _run(self) -> None:
        while not self._stop_event.is_set():
            now      = datetime.now()
            duration = self._cfg.get("slot_duration", 15)
            lead     = self._cfg.get("notification_lead_time", 3)

            slot_start, slot_end = get_slot_boundaries(now, duration)
            self.current_slot_start = slot_start
            self.current_slot_end   = slot_end

            notify_at = slot_end - timedelta(minutes=lead)

            # ── Wait until notification time ──────────────────────────────
            if datetime.now() < notify_at:
                if self._wait_until(notify_at):
                    break

            # ── Fire notification (if active and not paused) ──────────────
            should_notify = (
                not self.is_paused()
                and self._is_within_active_hours(datetime.now())
            )
            if should_notify:
                self._submitted_event.clear()
                self._on_notify(slot_start, slot_end)

            # ── Wait until slot boundary ──────────────────────────────────
            if self._wait_until(slot_end):
                break

            # ── Finalise slot ─────────────────────────────────────────────
            if not self._submitted_event.is_set():
                self._storage.append_slot(
                    self._cfg, slot_start, slot_end,
                    self._cfg.get("default_entry", "---"), "", "default",
                )

            self._on_slot_logged(slot_start, slot_end)

            # Small buffer so we don't re-enter the same slot boundary
            time.sleep(0.5)
