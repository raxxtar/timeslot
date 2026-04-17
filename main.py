"""
main.py — Entry point for TimeSlot.

Architecture overview:
  Main thread     → tkinter event loop (hidden root window).
                    All UI operations must dispatch here via root.after().
  Scheduler thread → daemon thread that sleeps until the next event.
  Tray thread      → pystray daemon thread.
  Tooltip thread   → lightweight 5-second refresh loop (in tray.py).

The hidden root window is the parent of all Toplevel windows (popup,
dashboard). This keeps tkinter's internal reference counts correct and
prevents premature garbage collection of images/variables.
"""

import tkinter as tk
from datetime import datetime, timedelta

import config
import storage
import startup
import notifier
from scheduler import Scheduler
from popup import EntryPopup
from tray import TrayIcon
from dashboard import Dashboard


class TimeSlotApp:
    def __init__(self) -> None:
        self._cfg = config.load()

        # Hidden root window — parent of all UI
        self._root = tk.Tk()
        self._root.withdraw()
        self._root.title("TimeSlot")

        self._popup: EntryPopup | None = None

        # ── Scheduler ────────────────────────────────────────────────────
        self._scheduler = Scheduler(
            cfg=self._cfg,
            storage_module=storage,
            on_notify=self._on_notify,
            on_slot_logged=self._on_slot_logged,
        )

        # ── Dashboard ────────────────────────────────────────────────────
        self._dashboard = Dashboard(
            root=self._root,
            cfg=self._cfg,
            storage_module=storage,
            on_settings_changed=self._on_settings_changed,
        )

        # ── Tray icon ────────────────────────────────────────────────────
        self._tray = TrayIcon(
            cfg=self._cfg,
            on_open_dashboard=self._open_dashboard,
            on_pause=self._pause,
            on_resume=self._resume,
            on_settings=self._open_settings,
            on_exit=self._exit,
            get_tooltip=self._scheduler.get_countdown,
        )

        # Sync Windows startup registry entry
        startup.sync(self._cfg.get("start_on_boot", True))

    # -- Run -----------------------------------------------------------------

    def run(self) -> None:
        self._scheduler.start()
        self._tray.start()
        self._root.mainloop()

    # -- Scheduler callbacks (called from scheduler thread) ------------------

    def _on_notify(self, slot_start: datetime, slot_end: datetime) -> None:
        """Fire toast + show popup. Must marshal onto the UI thread."""
        notifier.notify(slot_start, slot_end, self._cfg)
        self._root.after(0, lambda: self._show_popup(slot_start, slot_end))

    def _on_slot_logged(self, slot_start: datetime, slot_end: datetime) -> None:
        """Called after each slot is finalised. Marshal onto the UI thread."""
        self._root.after(0, self._close_popup)
        self._root.after(0, self._dashboard.refresh)
        self._tray.set_state("active")

    # -- Popup ---------------------------------------------------------------

    def _show_popup(self, slot_start: datetime, slot_end: datetime) -> None:
        if self._popup:
            self._popup.close()
        self._popup = EntryPopup(
            root=self._root,
            cfg=self._cfg,
            slot_start=slot_start,
            slot_end=slot_end,
            on_submit=self._on_popup_submit,
            on_skip=self._on_popup_skip,
        )
        self._popup.show()

    def _close_popup(self) -> None:
        if self._popup:
            self._popup.auto_close()
            self._popup = None

    def _on_popup_submit(self, entry: str, tag: str) -> None:
        self._scheduler.submit_entry(entry, tag)

    def _on_popup_skip(self) -> None:
        """Log default immediately and signal scheduler that slot is handled."""
        s = self._scheduler
        if s.current_slot_start and s.current_slot_end:
            storage.append_slot(
                self._cfg,
                s.current_slot_start,
                s.current_slot_end,
                self._cfg.get("default_entry", "---"),
                "",
                "default",
            )
            s._submitted_event.set()

    # -- Tray callbacks ------------------------------------------------------

    def _open_dashboard(self) -> None:
        self._root.after(0, self._dashboard.show)

    def _open_settings(self) -> None:
        # Open dashboard and jump straight to Settings tab (index 2)
        self._root.after(0, self._dashboard.show)

    def _pause(self, minutes: int | None) -> None:
        until = datetime.now() + timedelta(minutes=minutes) if minutes else None
        self._scheduler.pause(until=until)
        self._tray.set_state("paused")

    def _resume(self) -> None:
        self._scheduler.resume()
        self._tray.set_state("active")

    def _exit(self) -> None:
        self._scheduler.stop()
        self._tray.stop()
        self._root.after(0, self._root.quit)

    # -- Settings change -----------------------------------------------------

    def _on_settings_changed(self, new_cfg: dict) -> None:
        self._cfg.update(new_cfg)
        config.save(new_cfg)
        startup.sync(new_cfg.get("start_on_boot", True))
        # Propagate to scheduler (it reads cfg dict by reference, so already updated)


# ---------------------------------------------------------------------------

def main() -> None:
    app = TimeSlotApp()
    app.run()


if __name__ == "__main__":
    main()
