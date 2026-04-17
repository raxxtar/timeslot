"""
notifier.py — Windows toast notification.

Uses plyer for the visual toast. Plays a system beep via winsound
as a lightweight audio alert. Both are fire-and-forget; the interactive
part of the notification is the popup.py dialog.
"""

import threading
from datetime import datetime


def _beep() -> None:
    try:
        import winsound
        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
    except Exception:
        pass


def notify(slot_start: datetime, slot_end: datetime, cfg: dict) -> None:
    """Fire a Windows toast for the given slot. Non-blocking."""
    start_str = slot_start.strftime("%H:%M")
    end_str   = slot_end.strftime("%H:%M")
    lead      = cfg.get("notification_lead_time", 3)
    message   = (
        f"Slot {start_str}–{end_str} ending in {lead} min.\n"
        "What did you work on?"
    )

    if cfg.get("notification_sound", True):
        threading.Thread(target=_beep, daemon=True).start()

    def _toast() -> None:
        try:
            from plyer import notification
            notification.notify(
                title="TimeSlot",
                message=message,
                app_name="TimeSlot",
                timeout=10,
            )
        except Exception:
            pass  # Popup will still appear regardless

    threading.Thread(target=_toast, daemon=True).start()
