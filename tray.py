"""
tray.py — System tray icon using pystray + Pillow.

Icons are generated programmatically (no .ico files needed):
  green  → active
  grey   → paused / DND
  amber  → unlogged slot pending

The icon runs in its own background thread (run_detached).
Tooltip is updated every 5 seconds via a separate daemon thread.
"""

import threading
import time
from datetime import datetime, timedelta
from typing import Callable, Optional

import pystray
from PIL import Image, ImageDraw


# ---------------------------------------------------------------------------
# Icon generation
# ---------------------------------------------------------------------------

def _make_icon(color: str, size: int = 64) -> Image.Image:
    img  = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    pad  = size // 8
    draw.ellipse([pad, pad, size - pad, size - pad], fill=color)
    return img


_ICON_GREEN = _make_icon("#a6e3a1")
_ICON_GREY  = _make_icon("#6c7086")
_ICON_AMBER = _make_icon("#f9e2af")

_STATE_ICONS = {
    "active": _ICON_GREEN,
    "paused": _ICON_GREY,
    "amber":  _ICON_AMBER,
}

_STATE_LABELS = {
    "active": "Active",
    "paused": "Paused",
    "amber":  "Entry pending",
}


# ---------------------------------------------------------------------------
# TrayIcon
# ---------------------------------------------------------------------------

class TrayIcon:
    def __init__(
        self,
        cfg: dict,
        on_open_dashboard: Callable,
        on_pause: Callable,        # called with minutes: int | None
        on_resume: Callable,
        on_settings: Callable,
        on_exit: Callable,
        get_tooltip: Callable[[], str],
    ):
        self._cfg                = cfg
        self._on_open_dashboard  = on_open_dashboard
        self._on_pause           = on_pause
        self._on_resume          = on_resume
        self._on_settings        = on_settings
        self._on_exit            = on_exit
        self._get_tooltip        = get_tooltip

        self._state = "active"
        self._icon: Optional[pystray.Icon] = None

    # -- Public API ----------------------------------------------------------

    def start(self) -> None:
        self._icon = pystray.Icon(
            name="TimeSlot",
            icon=_ICON_GREEN,
            title="TimeSlot — Active",
            menu=self._build_menu(),
        )
        # pystray runs in its own thread
        threading.Thread(
            target=self._icon.run, daemon=True, name="TrayIcon"
        ).start()
        # Tooltip refresher
        threading.Thread(
            target=self._tooltip_loop, daemon=True, name="TrayTooltip"
        ).start()

    def stop(self) -> None:
        if self._icon:
            self._icon.stop()

    def set_state(self, state: str) -> None:
        """state: 'active' | 'paused' | 'amber'"""
        self._state = state
        if not self._icon:
            return
        self._icon.icon  = _STATE_ICONS.get(state, _ICON_GREEN)
        self._icon.title = f"TimeSlot — {_STATE_LABELS.get(state, '')}"

    # -- Menu ----------------------------------------------------------------

    def _build_menu(self) -> pystray.Menu:
        def pause_for(minutes):
            return lambda: self._on_pause(minutes)

        return pystray.Menu(
            pystray.MenuItem(
                "Open Dashboard",
                lambda icon, item: self._on_open_dashboard(),
                default=True,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "Pause",
                pystray.Menu(
                    pystray.MenuItem("30 minutes",    pause_for(30)),
                    pystray.MenuItem("1 hour",         pause_for(60)),
                    pystray.MenuItem("2 hours",        pause_for(120)),
                    pystray.MenuItem("Until I Resume", pause_for(None)),
                ),
            ),
            pystray.MenuItem(
                "Resume",
                lambda icon, item: self._on_resume(),
                visible=lambda item: self._state == "paused",
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Settings", lambda icon, item: self._on_settings()),
            pystray.MenuItem("Exit",     lambda icon, item: self._on_exit()),
        )

    # -- Tooltip loop --------------------------------------------------------

    def _tooltip_loop(self) -> None:
        while True:
            time.sleep(5)
            if not self._icon:
                continue
            try:
                tooltip = self._get_tooltip()
                if tooltip:
                    self._icon.title = f"TimeSlot — {tooltip}"
            except Exception:
                pass
