# Changelog

All notable changes to TimeSlot will be documented here.
Format based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

---

## [1.0.0] — 2026-04-17

### Added
- Wall-clock-aligned slot timer (10/15/20/30/60 min intervals)
- Windows toast notification with system beep N minutes before slot end
- Always-on-top entry popup with 50-character text input
- One-click quick-tag buttons (Deep Work, Meeting, Break, Admin, Learning)
- Auto-log default entry if user does not respond before slot boundary
- Backfill engine — missed slots on wake from sleep filled automatically
- System tray icon with three states: green (active), grey (paused), amber (pending)
- Tray tooltip showing current slot and countdown to next notification
- Right-click tray menu: Dashboard, Pause, Resume, Settings, Exit
- Pause / DND mode with durations: 30 min, 1 hr, 2 hr, or indefinitely
- Dashboard — Log tab with scrollable day view and inline slot editing
- Dashboard — Summary tab with tag breakdown bar chart and accountability score
- Dashboard — Settings tab for all user-configurable options
- Weekly and monthly roll-up views in Summary tab
- Date navigation (previous/next day) in Log tab
- Active hours setting to restrict tracking to working hours only
- Start-on-boot via Windows registry HKCU Run key
- Fully local data storage — monthly CSV files at `~/TimeSlot/data/`
- Atomic CSV writes (write-to-temp + os.replace) to prevent data corruption
- Single-file executable via PyInstaller (`dist/TimeSlot.exe`)
- Custom clock-face app icon (multi-resolution .ico)
- All settings persisted in `~/TimeSlot/data/config.json`
