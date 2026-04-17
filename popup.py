"""
popup.py — Minimal always-on-top entry dialog (tkinter).

Appears at the bottom-right of the screen when a slot is ending.
The user can type a description, click a quick-tag, or skip.
Auto-closes when the slot boundary passes (via auto_close()).
"""

import tkinter as tk
from datetime import datetime
from typing import Callable, List, Optional, Tuple


class EntryPopup:
    WIDTH  = 390
    HEIGHT = 210

    def __init__(
        self,
        root: tk.Tk,
        cfg: dict,
        slot_start: datetime,
        slot_end: datetime,
        on_submit: Callable[[str, str], None],
        on_skip: Callable[[], None],
    ):
        self._root       = root
        self._cfg        = cfg
        self._slot_start = slot_start
        self._slot_end   = slot_end
        self._on_submit  = on_submit
        self._on_skip    = on_skip

        self._selected_tag: str = ""
        self._win: Optional[tk.Toplevel] = None
        self._tag_btns: List[tk.Button] = []
        self._tag_defs: List[Tuple[str, str]] = []

    # -- Public API ----------------------------------------------------------

    def show(self) -> None:
        if self._win and self._win.winfo_exists():
            self._win.lift()
            return
        self._build()

    def close(self) -> None:
        if self._win and self._win.winfo_exists():
            self._win.destroy()
        self._win = None

    def auto_close(self) -> None:
        """Called at slot boundary if the popup is still open."""
        self.close()

    # -- Build ---------------------------------------------------------------

    def _build(self) -> None:
        win = tk.Toplevel(self._root)
        self._win = win
        win.title("TimeSlot")
        win.resizable(False, False)
        win.attributes("-topmost", True)
        win.configure(bg="#1e1e2e")
        win.overrideredirect(False)

        # Position: bottom-right corner
        win.update_idletasks()
        sw = win.winfo_screenwidth()
        sh = win.winfo_screenheight()
        x  = sw - self.WIDTH  - 20
        y  = sh - self.HEIGHT - 60
        win.geometry(f"{self.WIDTH}x{self.HEIGHT}+{x}+{y}")

        # ── Slot label ───────────────────────────────────────────────────
        slot_str = (
            f"{self._slot_start.strftime('%H:%M')} – "
            f"{self._slot_end.strftime('%H:%M')}"
        )
        tk.Label(
            win,
            text=f"  {slot_str}  ·  What did you work on?",
            bg="#1e1e2e", fg="#cdd6f4",
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        ).pack(fill="x", padx=10, pady=(12, 4))

        # ── Text entry ───────────────────────────────────────────────────
        self._entry_var = tk.StringVar()
        entry_widget = tk.Entry(
            win,
            textvariable=self._entry_var,
            bg="#313244", fg="#cdd6f4",
            insertbackground="#cdd6f4",
            relief="flat",
            font=("Segoe UI", 10),
            highlightthickness=1,
            highlightbackground="#45475a",
            highlightcolor="#89b4fa",
        )
        entry_widget.pack(fill="x", padx=10, pady=(0, 8))
        entry_widget.focus_set()

        def _enforce_limit(*_):
            v = self._entry_var.get()
            if len(v) > 50:
                self._entry_var.set(v[:50])

        self._entry_var.trace_add("write", _enforce_limit)

        # ── Quick-tag buttons ────────────────────────────────────────────
        self._tag_defs = [
            (t["label"], t["entry"])
            for t in self._cfg.get("quick_tags", [])
        ]
        tag_frame = tk.Frame(win, bg="#1e1e2e")
        tag_frame.pack(fill="x", padx=10, pady=(0, 10))

        self._tag_btns = []
        for label, default_entry in self._tag_defs:
            btn = tk.Button(
                tag_frame,
                text=label,
                bg="#313244", fg="#cdd6f4",
                activebackground="#89b4fa", activeforeground="#1e1e2e",
                relief="flat",
                font=("Segoe UI", 8),
                padx=7, pady=3,
                cursor="hand2",
                command=lambda l=label, e=default_entry: self._select_tag(l, e),
            )
            btn.pack(side="left", padx=(0, 5))
            self._tag_btns.append(btn)

        # ── Action buttons ───────────────────────────────────────────────
        btn_frame = tk.Frame(win, bg="#1e1e2e")
        btn_frame.pack(fill="x", padx=10, pady=(0, 10))

        tk.Button(
            btn_frame,
            text="Submit",
            bg="#89b4fa", fg="#1e1e2e",
            activebackground="#74c7ec", activeforeground="#1e1e2e",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=12, pady=4,
            cursor="hand2",
            command=self._do_submit,
        ).pack(side="right", padx=(5, 0))

        tk.Button(
            btn_frame,
            text="Skip",
            bg="#313244", fg="#a6adc8",
            activebackground="#45475a", activeforeground="#cdd6f4",
            relief="flat",
            font=("Segoe UI", 9),
            padx=12, pady=4,
            cursor="hand2",
            command=self._do_skip,
        ).pack(side="right")

        win.bind("<Return>", lambda _: self._do_submit())
        win.bind("<Escape>", lambda _: self._do_skip())
        win.protocol("WM_DELETE_WINDOW", self._do_skip)

    # -- Handlers ------------------------------------------------------------

    def _select_tag(self, label: str, default_entry: str) -> None:
        self._selected_tag = label
        self._entry_var.set(default_entry)
        for i, btn in enumerate(self._tag_btns):
            if self._tag_defs[i][0] == label:
                btn.configure(bg="#89b4fa", fg="#1e1e2e")
            else:
                btn.configure(bg="#313244", fg="#cdd6f4")

    def _do_submit(self) -> None:
        text = self._entry_var.get().strip()
        if not text:
            text = self._cfg.get("default_entry", "---")
        self._on_submit(text, self._selected_tag)
        self.close()

    def _do_skip(self) -> None:
        self._on_skip()
        self.close()
