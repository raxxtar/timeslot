"""
startup.py — Windows registry auto-start management.

Adds or removes a Run key under HKCU so TimeSlot launches on Windows login.
Uses the current executable path (works for both .py dev runs and
the final PyInstaller .exe).
"""

import sys
import winreg

_RUN_KEY  = r"Software\Microsoft\Windows\CurrentVersion\Run"
_APP_NAME = "TimeSlot"


def _exe_path() -> str:
    # When packaged with PyInstaller, sys.executable is the .exe itself.
    # In dev mode it is the Python interpreter — pass the script path too.
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    script = sys.argv[0]
    return f'"{sys.executable}" "{script}"'


def enable() -> None:
    """Register TimeSlot to launch on Windows startup."""
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            winreg.SetValueEx(key, _APP_NAME, 0, winreg.REG_SZ, _exe_path())
    except OSError:
        pass


def disable() -> None:
    """Remove the Windows startup entry for TimeSlot."""
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            winreg.DeleteValue(key, _APP_NAME)
    except (OSError, FileNotFoundError):
        pass


def sync(start_on_boot: bool) -> None:
    """Enable or disable startup entry based on config value."""
    if start_on_boot:
        enable()
    else:
        disable()
