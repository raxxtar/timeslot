"""
dashboard.py — Main dashboard window (tkinter).

Three tabs:
  Log      — scrollable table of slots for a selected date; inline editing.
  Summary  — tag breakdown bar chart + accountability score.
  Settings — editable config fields.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, timedelta
from calendar import monthrange
from typing import Callable, Dict, List, Optional


# Catppuccin Mocha palette
BG       = "#1e1e2e"
BG2      = "#181825"
SURFACE  = "#313244"
OVERLAY  = "#45475a"
TEXT     = "#cdd6f4"
SUBTEXT  = "#a6adc8"
MUTED    = "#6c7086"
BLUE     = "#89b4fa"
LAVENDER = "#cba6f7"
GREEN    = "#a6e3a1"
YELLOW   = "#f9e2af"
PEACH    = "#fab387"
TEAL     = "#89dceb"
RED      = "#f38ba8"

BAR_COLORS = [BLUE, LAVENDER, GREEN, YELLOW, PEACH, TEAL, RED,
              "#eba0ac", "#94e2d5", "#f5c2e7"]

SOURCE_COLORS = {
    "manual":   TEXT,
    "default":  SUBTEXT,
    "backfill": MUTED,
}


class Dashboard:
    def __init__(
        self,
        root: tk.Tk,
        cfg: dict,
        storage_module,
        on_settings_changed: Callable[[dict], None],
    ):
        self._root               = root
        self._cfg                = cfg
        self._storage            = storage_module
        self._on_settings_changed = on_settings_changed

        self._win: Optional[tk.Toplevel] = None
        self._selected_date = date.today()
        self._summary_range_var: Optional[tk.StringVar] = None
        self._tree: Optional[ttk.Treeview] = None
        self._date_var: Optional[tk.StringVar] = None
        self._summary_canvas: Optional[tk.Canvas] = None

    # -- Public API ----------------------------------------------------------

    def show(self) -> None:
        if self._win and self._win.winfo_exists():
            self._win.lift()
            return
        self._build()

    def refresh(self) -> None:
        """Refresh log view if the dashboard is open (called after a new slot)."""
        if self._win and self._win.winfo_exists():
            if self._selected_date == date.today() and self._tree:
                self._refresh_log()

    # -- Window --------------------------------------------------------------

    def _build(self) -> None:
        win = tk.Toplevel(self._root)
        self._win = win
        win.title("TimeSlot")
        win.geometry("780x540")
        win.configure(bg=BG)
        win.resizable(True, True)

        # Style
        style = ttk.Style(win)
        style.theme_use("clam")
        style.configure("TNotebook",      background=BG,      borderwidth=0)
        style.configure("TNotebook.Tab",  background=SURFACE, foreground=TEXT,
                         padding=[14, 6], font=("Segoe UI", 9))
        style.map("TNotebook.Tab",
                  background=[("selected", BLUE)],
                  foreground=[("selected", BG)])
        style.configure("Dark.Treeview",
                         background=BG2, foreground=TEXT,
                         fieldbackground=BG2, rowheight=26,
                         font=("Segoe UI", 9), borderwidth=0)
        style.configure("Dark.Treeview.Heading",
                         background=SURFACE, foreground=TEXT,
                         font=("Segoe UI", 9, "bold"), relief="flat")
        style.map("Dark.Treeview",
                  background=[("selected", BLUE)],
                  foreground=[("selected", BG)])
        style.configure("TScrollbar", background=SURFACE,
                         troughcolor=BG2, borderwidth=0, arrowcolor=SUBTEXT)

        notebook = ttk.Notebook(win)
        notebook.pack(fill="both", expand=True, padx=10, pady=10)

        log_tab      = tk.Frame(notebook, bg=BG)
        summary_tab  = tk.Frame(notebook, bg=BG)
        settings_tab = tk.Frame(notebook, bg=BG)

        notebook.add(log_tab,      text="  Log  ")
        notebook.add(summary_tab,  text="  Summary  ")
        notebook.add(settings_tab, text="  Settings  ")

        self._build_log(log_tab)
        self._build_summary(summary_tab)
        self._build_settings(settings_tab)

    # ── Log tab ─────────────────────────────────────────────────────────────

    def _build_log(self, parent: tk.Frame) -> None:
        # Date navigation bar
        nav = tk.Frame(parent, bg=BG)
        nav.pack(fill="x", padx=10, pady=(10, 4))

        self._date_var = tk.StringVar(value=self._selected_date.strftime("%Y-%m-%d"))

        def go_prev():
            self._selected_date -= timedelta(days=1)
            self._date_var.set(self._selected_date.strftime("%Y-%m-%d"))
            self._refresh_log()

        def go_next():
            if self._selected_date < date.today():
                self._selected_date += timedelta(days=1)
                self._date_var.set(self._selected_date.strftime("%Y-%m-%d"))
                self._refresh_log()

        def go_today():
            self._selected_date = date.today()
            self._date_var.set(self._selected_date.strftime("%Y-%m-%d"))
            self._refresh_log()

        btn_style = dict(bg=SURFACE, fg=TEXT, relief="flat",
                         font=("Segoe UI", 10), cursor="hand2",
                         activebackground=OVERLAY, activeforeground=TEXT)

        tk.Button(nav, text="◀", **btn_style, command=go_prev).pack(side="left", padx=(0, 4))
        tk.Label(nav, textvariable=self._date_var, bg=BG, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(side="left")
        tk.Button(nav, text="▶", **btn_style, command=go_next).pack(side="left", padx=(4, 0))
        tk.Button(nav, text="Today", bg=SURFACE, fg=SUBTEXT, relief="flat",
                  font=("Segoe UI", 8), cursor="hand2",
                  activebackground=OVERLAY, activeforeground=TEXT,
                  command=go_today).pack(side="left", padx=(10, 0))

        # Treeview
        cols = ("Time", "Entry", "Tag", "Source")
        frame = tk.Frame(parent, bg=BG)
        frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        vsb = ttk.Scrollbar(frame, orient="vertical", style="TScrollbar")
        self._tree = ttk.Treeview(
            frame, columns=cols, show="headings",
            yscrollcommand=vsb.set, style="Dark.Treeview",
        )
        vsb.configure(command=self._tree.yview)

        self._tree.column("Time",   width=115, anchor="center", stretch=False)
        self._tree.column("Entry",  width=340)
        self._tree.column("Tag",    width=120, stretch=False)
        self._tree.column("Source", width=90,  anchor="center", stretch=False)

        for col in cols:
            self._tree.heading(col, text=col)

        self._tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self._tree.tag_configure("manual",   foreground=TEXT)
        self._tree.tag_configure("default",  foreground=SUBTEXT)
        self._tree.tag_configure("backfill", foreground=MUTED)

        self._tree.bind("<Double-1>", self._on_double_click)
        self._refresh_log()

    def _refresh_log(self) -> None:
        if not self._tree:
            return
        self._tree.delete(*self._tree.get_children())
        rows = self._storage.read_date(self._cfg, self._selected_date)
        for row in rows:
            time_str = f"{row['slot_start']} – {row['slot_end']}"
            entry    = row["entry"] + (" ✎" if row["edited"] == "TRUE" else "")
            tag      = row["tag"]
            source   = row["source"]
            self._tree.insert("", "end", values=(time_str, entry, tag, source),
                              tags=(source,))

    def _on_double_click(self, event) -> None:
        item = self._tree.selection()
        if not item:
            return
        values = self._tree.item(item[0], "values")
        if not values:
            return
        slot_start_str = values[0].split("–")[0].strip()
        current_entry  = values[1].replace(" ✎", "")
        current_tag    = values[2]
        self._show_edit_dialog(slot_start_str, current_entry, current_tag)

    def _show_edit_dialog(
        self, slot_start_str: str, current_entry: str, current_tag: str
    ) -> None:
        dlg = tk.Toplevel(self._win)
        dlg.title("Edit Entry")
        dlg.geometry("380x190")
        dlg.configure(bg=BG)
        dlg.attributes("-topmost", True)
        dlg.resizable(False, False)

        tk.Label(dlg, text=f"Editing  {slot_start_str}", bg=BG, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(pady=(14, 4), padx=14, anchor="w")

        entry_var = tk.StringVar(value=current_entry)
        tk.Entry(
            dlg, textvariable=entry_var,
            bg=SURFACE, fg=TEXT, insertbackground=TEXT,
            relief="flat", font=("Segoe UI", 10),
            highlightthickness=1, highlightbackground=OVERLAY,
            highlightcolor=BLUE,
        ).pack(fill="x", padx=14, pady=(0, 8))

        tk.Label(dlg, text="Tag:", bg=BG, fg=SUBTEXT,
                 font=("Segoe UI", 9)).pack(anchor="w", padx=14)

        tag_var = tk.StringVar(value=current_tag)
        tk.Entry(
            dlg, textvariable=tag_var,
            bg=SURFACE, fg=TEXT, insertbackground=TEXT,
            relief="flat", font=("Segoe UI", 10),
            highlightthickness=1, highlightbackground=OVERLAY,
            highlightcolor=BLUE,
        ).pack(fill="x", padx=14, pady=(0, 14))

        def save():
            self._storage.edit_slot(
                self._cfg, self._selected_date,
                slot_start_str,
                entry_var.get().strip(),
                tag_var.get().strip(),
            )
            self._refresh_log()
            dlg.destroy()

        tk.Button(
            dlg, text="Save", bg=BLUE, fg=BG,
            relief="flat", font=("Segoe UI", 9, "bold"),
            padx=14, pady=4, cursor="hand2",
            command=save,
        ).pack(side="right", padx=14, pady=4)

        dlg.bind("<Return>", lambda _: save())

    # ── Summary tab ─────────────────────────────────────────────────────────

    def _build_summary(self, parent: tk.Frame) -> None:
        nav = tk.Frame(parent, bg=BG)
        nav.pack(fill="x", padx=10, pady=(10, 4))

        self._summary_range_var = tk.StringVar(value="Today")
        for label in ("Today", "This Week", "This Month"):
            tk.Radiobutton(
                nav, text=label,
                variable=self._summary_range_var, value=label,
                bg=BG, fg=TEXT, selectcolor=SURFACE,
                activebackground=BG, activeforeground=TEXT,
                font=("Segoe UI", 9),
                command=self._refresh_summary,
            ).pack(side="left", padx=(0, 14))

        self._summary_canvas = tk.Canvas(parent, bg=BG2, highlightthickness=0)
        self._summary_canvas.pack(fill="both", expand=True, padx=10, pady=(4, 10))
        self._refresh_summary()

    def _refresh_summary(self) -> None:
        c = self._summary_canvas
        if not c:
            return
        c.delete("all")

        today    = date.today()
        range_v  = self._summary_range_var.get() if self._summary_range_var else "Today"
        duration = self._cfg.get("slot_duration", 15)

        if range_v == "Today":
            dates = [today]
        elif range_v == "This Week":
            start = today - timedelta(days=today.weekday())
            dates = [start + timedelta(days=i)
                     for i in range(7) if start + timedelta(days=i) <= today]
        else:
            days_in_month = monthrange(today.year, today.month)[1]
            dates = [today.replace(day=d)
                     for d in range(1, days_in_month + 1)
                     if today.replace(day=d) <= today]

        all_rows: List[Dict] = []
        for d in dates:
            all_rows.extend(self._storage.read_date(self._cfg, d))

        total = len(all_rows)
        if total == 0:
            c.create_text(20, 20, text="No data for this period.",
                          fill=MUTED, font=("Segoe UI", 10), anchor="nw")
            return

        # Compute tag counts and manual rate
        tag_counts: Dict[str, int] = {}
        manual_count = 0
        for row in all_rows:
            tag = row["tag"] if row["tag"] else "Untagged"
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
            if row["source"] == "manual":
                manual_count += 1

        score = round(100 * manual_count / total)
        score_color = GREEN if score >= 60 else RED

        # ── Accountability score ──────────────────────────────────────────
        c.create_text(16, 16, anchor="nw",
                      text=f"Accountability Score:  {score}%",
                      fill=score_color, font=("Segoe UI", 12, "bold"))
        c.create_text(16, 42, anchor="nw",
                      text=(f"Total: {total} slots  ·  "
                            f"Manual: {manual_count}  ·  "
                            f"Total time: {total * duration} min"),
                      fill=SUBTEXT, font=("Segoe UI", 9))

        # ── Bar chart ─────────────────────────────────────────────────────
        chart_x   = 20
        chart_y   = 72
        bar_h     = 24
        gap       = 7
        label_w   = 140
        max_bar_w = 340
        max_count = max(tag_counts.values())

        for i, (tag, count) in enumerate(
            sorted(tag_counts.items(), key=lambda kv: -kv[1])
        ):
            y       = chart_y + i * (bar_h + gap)
            bar_w   = max(4, int(max_bar_w * count / max_count))
            color   = BAR_COLORS[i % len(BAR_COLORS)]

            # Tag label (right-aligned)
            c.create_text(chart_x + label_w - 4, y + bar_h // 2,
                          text=tag, fill=TEXT,
                          font=("Segoe UI", 9), anchor="e")
            # Bar
            c.create_rectangle(
                chart_x + label_w, y,
                chart_x + label_w + bar_w, y + bar_h,
                fill=color, outline="",
            )
            # Count label
            c.create_text(
                chart_x + label_w + bar_w + 6, y + bar_h // 2,
                text=f"{count} slot{'s' if count != 1 else ''}  ({count * duration} min)",
                fill=SUBTEXT, font=("Segoe UI", 8), anchor="w",
            )

    # ── Settings tab ────────────────────────────────────────────────────────

    def _build_settings(self, parent: tk.Frame) -> None:
        frame = tk.Frame(parent, bg=BG)
        frame.pack(fill="both", expand=True, padx=20, pady=14)

        lbl_kw  = dict(bg=BG, fg=SUBTEXT, font=("Segoe UI", 9), anchor="w")
        ent_kw  = dict(bg=SURFACE, fg=TEXT, insertbackground=TEXT,
                       relief="flat", font=("Segoe UI", 9),
                       highlightthickness=1, highlightbackground=OVERLAY,
                       highlightcolor=BLUE)

        fields: Dict[str, tk.Variable] = {}

        def add_row(row_i: int, label: str, key: str, options=None):
            tk.Label(frame, text=label, **lbl_kw).grid(
                row=row_i, column=0, sticky="w", pady=5)
            if options:
                var = tk.StringVar(value=str(self._cfg.get(key, "")))
                cb  = ttk.Combobox(frame, textvariable=var,
                                   values=options, state="readonly",
                                   width=22, font=("Segoe UI", 9))
                cb.grid(row=row_i, column=1, sticky="w", padx=(14, 0), pady=5)
            else:
                var = tk.StringVar(value=str(self._cfg.get(key) or ""))
                tk.Entry(frame, textvariable=var, width=28, **ent_kw).grid(
                    row=row_i, column=1, sticky="w", padx=(14, 0), pady=5)
            fields[key] = var

        add_row(0, "Slot Duration (min)",          "slot_duration",
                ["10", "15", "20", "30", "60"])
        add_row(1, "Notification Lead Time (min)",  "notification_lead_time",
                ["1", "2", "3", "5"])
        add_row(2, "Default Entry Text",            "default_entry")
        add_row(3, "Active Hours Start (HH:MM)",    "active_hours_start")
        add_row(4, "Active Hours End   (HH:MM)",    "active_hours_end")
        add_row(5, "CSV Directory",                 "csv_directory")

        # Start on boot checkbox
        boot_var = tk.BooleanVar(value=bool(self._cfg.get("start_on_boot", True)))
        tk.Label(frame, text="Start on Boot", **lbl_kw).grid(
            row=6, column=0, sticky="w", pady=5)
        tk.Checkbutton(
            frame, variable=boot_var,
            bg=BG, activebackground=BG,
            selectcolor=SURFACE,
        ).grid(row=6, column=1, sticky="w", padx=(14, 0))

        def save():
            new_cfg = self._cfg.copy()
            for key, var in fields.items():
                raw = var.get().strip()
                if key in ("slot_duration", "notification_lead_time"):
                    try:
                        new_cfg[key] = int(raw)
                    except ValueError:
                        pass
                else:
                    new_cfg[key] = raw if raw else None
            new_cfg["start_on_boot"] = boot_var.get()
            self._cfg.update(new_cfg)
            self._on_settings_changed(new_cfg)
            messagebox.showinfo("Settings", "Settings saved.", parent=self._win)

        tk.Button(
            frame, text="Save Settings",
            bg=BLUE, fg=BG,
            activebackground=TEAL, activeforeground=BG,
            relief="flat", font=("Segoe UI", 9, "bold"),
            padx=14, pady=5, cursor="hand2",
            command=save,
        ).grid(row=7, column=0, columnspan=2, sticky="w", pady=(18, 0))
