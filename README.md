# TimeSlot

A lightweight, fully local Windows desktop app that helps you build self-accountability by prompting micro-reflections at fixed time intervals throughout the day.

---

## What it does

TimeSlot runs silently in your system tray and nudges you every 15 minutes (configurable) with a small popup asking *"What did you work on?"*. You type a quick note, pick a tag, and move on. Every slot gets logged to a local CSV file — giving you an honest, timestamped record of your day without any manual effort.

No cloud. No accounts. No data leaves your machine.

---

## Features

- **Wall-clock-aligned slots** — intervals always start at `:00`, `:15`, `:30`, `:45`, consistent across days
- **Toast notification + popup** — fires N minutes before each slot ends; auto-logs a default if you don't respond
- **Quick tags** — one-click buttons (Deep Work, Meeting, Break, Admin, Learning) that fill in your entry instantly
- **Backfill on wake** — missed slots while your laptop was asleep are automatically filled with a default value
- **Dashboard** — view your full log for any day, edit past entries inline, and see a summary breakdown by tag
- **Accountability score** — shows what % of slots you logged manually vs. defaulted
- **Pause / DND mode** — snooze notifications for 30 min, 1 hr, 2 hr, or indefinitely
- **Fully configurable** — slot duration, lead time, default text, quick tags, active hours, and more
- **Starts on boot** — registers itself in the Windows startup registry (can be disabled in settings)

---

## Screenshots

| System Tray | Entry Popup | Dashboard — Log | Dashboard — Summary |
|---|---|---|---|
| Green dot = active | Bottom-right corner | Full day log with inline edit | Tag breakdown + accountability score |

---

## Getting Started

### Option A — Run the executable (no Python needed)

1. Download `TimeSlot.exe` from [Releases](../../releases)
2. Double-click to run — it will appear in your system tray
3. Right-click the tray icon to open the dashboard or adjust settings

### Option B — Run from source

**Requirements:** Python 3.11+

```bash
git clone https://github.com/raxxtar/timeslot.git
cd timeslot
pip install -r requirements.txt
python main.py
```

---

## Building the executable yourself

```bash
pip install pyinstaller
python -m PyInstaller timeslot.spec --noconfirm
# Output: dist/TimeSlot.exe
```

---

## Project Structure

```
timeslot/
├── main.py          # Entry point — wires all modules together
├── config.py        # Load/save config.json
├── storage.py       # CSV read/write (atomic writes, monthly files)
├── scheduler.py     # Wall-clock slot timer + backfill engine
├── notifier.py      # Windows toast notification + system beep
├── popup.py         # Always-on-top entry dialog (tkinter)
├── tray.py          # System tray icon + context menu (pystray)
├── dashboard.py     # Log view, summary chart, settings panel
├── startup.py       # Windows registry auto-start management
├── assets/
│   └── icon.ico     # App icon
├── requirements.txt
└── timeslot.spec    # PyInstaller build spec
```

---

## Configuration

All settings are stored in `~/TimeSlot/data/config.json` and editable from the dashboard.

| Setting | Default | Description |
|---|---|---|
| Slot Duration | 15 min | Length of each time slot (10/15/20/30/60) |
| Notification Lead Time | 3 min | How early the notification fires before slot end |
| Default Entry Text | `---` | Text logged when you don't respond |
| Quick Tags | Deep Work, Meeting, Break, Admin, Learning | One-click tag buttons in the popup |
| Active Hours | Always | Optionally limit tracking to working hours only |
| Start on Boot | Enabled | Auto-launch on Windows startup |
| CSV Directory | `~/TimeSlot/data/` | Where your log files are stored |

---

## Data

Logs are saved as monthly CSV files at `~/TimeSlot/data/timeslot_YYYY-MM.csv`.

```
date,slot_start,slot_end,entry,tag,source,edited
2026-04-17,09:00,09:15,Email triage,,manual,FALSE
2026-04-17,09:15,09:30,---,,default,FALSE
2026-04-17,09:30,09:45,Reviewed PRD,Deep Work,manual,FALSE
```

You can open these in Excel, query them with any tool, or back them up freely — they're plain text.

---

## Tech Stack

| Layer | Library |
|---|---|
| Language | Python 3.11+ |
| System Tray | pystray |
| Notifications | plyer + winsound |
| UI | tkinter (stdlib) |
| Icons | Pillow |
| Data | CSV (stdlib) |
| Packaging | PyInstaller |

---

## Roadmap (v2.0+)

- [ ] Weekly self-report summary
- [ ] Heatmap visualization
- [ ] Calendar integration for auto-tagging
- [ ] Cross-platform support (Electron / Tauri)
- [ ] Optional encrypted cloud backup

---

## License

MIT
