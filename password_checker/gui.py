"""
gui.py
======
Tkinter user interface for the Password Strength Checker.

The GUI is deliberately "dumb": it owns no scoring logic, it only
   1. watches the entry box for changes (real-time feedback),
   2. calls ``PasswordAnalyzer.analyse``,
   3. renders the returned :class:`~password_checker.strength.PasswordReport`.

This separation (view vs. model) is what makes the analyzer unit-testable
without a display, and it is the main OOP/architecture point to discuss in
the project report.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from .strength import MIN_LENGTH, PasswordAnalyzer, PasswordReport, StrengthLevel

# ---------------------------------------------------------------------------
# Visual constants - change these to re-theme the whole application.
# ---------------------------------------------------------------------------
COLOUR_BG = "#f4f6f8"        # window background
COLOUR_CARD = "#ffffff"      # panel background
COLOUR_TEXT = "#1f2933"      # primary text
COLOUR_MUTED = "#66727d"     # secondary text
COLOUR_BORDER = "#d8dee4"    # subtle borders
COLOUR_GOOD = "#1e8449"      # passed criterion / green
COLOUR_BAD = "#c0392b"       # failed criterion / red
COLOUR_TRACK = "#e6ebef"     # unfilled part of the meter

FONT_FAMILY = "Segoe UI"
FONT_TITLE = (FONT_FAMILY, 18, "bold")
FONT_SUBTITLE = (FONT_FAMILY, 9)
FONT_BODY = (FONT_FAMILY, 9)
FONT_BOLD = (FONT_FAMILY, 9, "bold")
FONT_MONO = ("Consolas", 9)

# Debounce delay in milliseconds. Analysing on every single keystroke is cheap
# for our model, but 120 ms keeps the UI perfectly smooth while typing fast.
DEBOUNCE_MS = 120


class StrengthMeter(ttk.Frame):
    """A coloured progress bar plus the numeric score and level label.

    Implemented as its own widget class so it can be reused (e.g. in a web
    wrapper or a second window) without duplicating Tkinter plumbing.
    """

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, style="Card.TFrame")

        # One progress-bar style per level, because ttk styles are static.
        self._style = ttk.Style(self)
        for level in StrengthLevel:
            self._style.configure(
                f"{level.name}.Horizontal.TProgressbar",
                troughcolor=COLOUR_TRACK,
                background=level.colour,
                thickness=14,
                borderwidth=0,
            )

        top = ttk.Frame(self, style="Card.TFrame")
        top.pack(fill="x")

        self.level_label = ttk.Label(
            top, text="Waiting for input...", style="Muted.TLabel",
            font=(FONT_FAMILY, 11, "bold"),
        )
        self.level_label.pack(side="left")

        self.score_label = ttk.Label(
            top, text="0 / 100", style="Muted.TLabel", font=FONT_BOLD
        )
        self.score_label.pack(side="right")

        self.bar = ttk.Progressbar(
            self,
            orient="horizontal",
            mode="determinate",
            maximum=100,
            style="Weak.Horizontal.TProgressbar",
        )
        self.bar.pack(fill="x", pady=(6, 0))

    def update_display(self, score: int, level: StrengthLevel, empty: bool) -> None:
        """Move the bar and recolour it for *level*."""
        # ttk.Progressbar crashes with a TclError on non-integer values.
        self.bar.configure(style=f"{level.name}.Horizontal.TProgressbar")
        self.bar["value"] = int(score)
        self.score_label.configure(text=f"{int(score)} / 100")

        if empty:
            self.level_label.configure(text="Waiting for input...", foreground=COLOUR_MUTED)
        else:
            self.level_label.configure(text=f"{level.value}", foreground=level.colour)


class PasswordStrengthApp(tk.Tk):
    """Main application window."""

    def __init__(self) -> None:
        super().__init__()

        # --- window setup -------------------------------------------------
        self.title("Password Strength Checker")
        self.minsize(700, 640)
        self.configure(bg=COLOUR_BG)
        self._centre_window(800, 780)

        # Model: one analyser instance shared by all callbacks.
        self.analyzer = PasswordAnalyzer()
        self._debounce_job: str | None = None   # id of a pending after() job
        self._show_password = tk.BooleanVar(value=False)

        self._configure_styles()
        self._build_ui()

        # Real-time analysis: every change in the entry triggers a callback.
        self.password_var.trace_add("write", self._on_password_changed)

        # Run once so the initial state is rendered correctly.
        self._refresh(initial=True)

        # Graceful shutdown: cancel a pending job so Tk does not complain.
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------
    # Styling
    # ------------------------------------------------------------------
    def _configure_styles(self) -> None:
        """Centralise ttk styling so widgets stay declarative."""
        style = ttk.Style(self)
        # 'clam' keeps custom colours on Windows (the native theme ignores them).
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass  # fall back to whatever theme is available

        style.configure(".", background=COLOUR_BG, foreground=COLOUR_TEXT, font=FONT_BODY)
        style.configure("Card.TFrame", background=COLOUR_CARD)
        style.configure("TFrame", background=COLOUR_BG)
        style.configure("TLabel", background=COLOUR_CARD, foreground=COLOUR_TEXT)
        style.configure("Muted.TLabel", background=COLOUR_CARD, foreground=COLOUR_MUTED)
        style.configure("Header.TLabel", background=COLOUR_BG, foreground=COLOUR_TEXT)
        style.configure(
            "TButton",
            font=FONT_BOLD,
            padding=(12, 6),
            background="#e6ebef",
            borderwidth=0,
            focuscolor=COLOUR_BG,
        )
        style.map("TButton", background=[("active", "#d5dde4")])
        style.configure("TEntry", padding=6, fieldbackground="#ffffff")
        style.configure("TCheckbutton", background=COLOUR_CARD, foreground=COLOUR_MUTED)

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        """Construct every widget in the window exactly once."""
        root = ttk.Frame(self, padding=18)
        root.pack(fill="both", expand=True)

        # ---- Header ----
        ttk.Label(root, text="Password Strength Checker", style="Header.TLabel",
                  font=FONT_TITLE).pack(anchor="w")
        ttk.Label(
            root,
            text="Cybersecurity mini project  |  type a password to get live, explained feedback",
            style="Header.TLabel", font=FONT_SUBTITLE, foreground=COLOUR_MUTED,
        ).pack(anchor="w", pady=(2, 14))

        # ---- Password input card ----
        input_card = self._card(root, pady=(0, 8))
        ttk.Label(input_card, text="Enter password", font=FONT_BOLD).pack(anchor="w")

        entry_row = ttk.Frame(input_card, style="Card.TFrame")
        entry_row.pack(fill="x", pady=(6, 0))

        self.password_var = tk.StringVar()
        self.entry = ttk.Entry(entry_row, textvariable=self.password_var,
                               show="\u2022", font=(FONT_MONO[0], 12))
        self.entry.pack(side="left", fill="x", expand=True, ipady=2)

        # Eye toggle - "secure input" keeps the password masked by default.
        self.toggle_button = ttk.Button(entry_row, text="Show", width=7,
                                        command=self._flip_visibility)
        self.toggle_button.pack(side="right", padx=(8, 0))

        # ---- Strength meter (same card as the input, to save vertical space) ----
        ttk.Separator(input_card, orient="horizontal").pack(fill="x", pady=(12, 10))
        self.meter = StrengthMeter(input_card)
        self.meter.pack(fill="x")

        self.entropy_label = ttk.Label(input_card, text="", style="Muted.TLabel")
        self.entropy_label.pack(anchor="w", pady=(6, 0))

        # ---- Criteria checklist + suggestions (side by side) ----
        columns = ttk.Frame(root)
        columns.pack(fill="both", expand=False, pady=(0, 8))
        columns.columnconfigure(0, weight=1, uniform="col")
        columns.columnconfigure(1, weight=1, uniform="col")

        checklist_card = self._card(columns, grid=True, row=0, column=0,
                                    sticky="nsew", padx=(0, 6))
        ttk.Label(checklist_card, text="Requirements", font=FONT_BOLD).pack(anchor="w")

        self.criteria_rows: dict[str, ttk.Label] = {}
        for key, text in (
            ("length", f"At least {MIN_LENGTH} characters"),
            ("uppercase", "Uppercase letter (A-Z)"),
            ("lowercase", "Lowercase letter (a-z)"),
            ("digit", "Number (0-9)"),
            ("special", "Special character (!@#$...)"),
        ):
            row = ttk.Label(checklist_card, text=f"\u2717  {text}", font=FONT_BODY)
            row.pack(anchor="w", pady=2)
            self.criteria_rows[key] = row

        suggestion_card = self._card(columns, grid=True, row=0, column=1,
                                     sticky="nsew", padx=(6, 0))
        ttk.Label(suggestion_card, text="Suggestions", font=FONT_BOLD).pack(anchor="w")
        self.suggestion_label = ttk.Label(
            suggestion_card, text="", justify="left", wraplength=300, font=FONT_BODY
        )
        self.suggestion_label.pack(anchor="w", fill="x", pady=(4, 0))

        # ---- Detailed explanation panel (takes the remaining height) ----
        detail_card = self._card(root, expand=True)
        ttk.Label(detail_card, text="Why? (detailed analysis)", font=FONT_BOLD).pack(anchor="w")

        text_wrap = ttk.Frame(detail_card, style="Card.TFrame")
        text_wrap.pack(fill="both", expand=True, pady=(6, 0))

        self.detail_text = tk.Text(
            text_wrap, height=9, wrap="word", font=FONT_BODY,
            background="#fbfcfd", foreground=COLOUR_TEXT,
            relief="flat", highlightthickness=1,
            highlightbackground=COLOUR_BORDER, highlightcolor=COLOUR_BORDER,
            padx=10, pady=8, spacing1=1, spacing3=3,
        )
        # Tag used to colour the verdict line red/amber/green/teal.
        for level in StrengthLevel:
            self.detail_text.tag_configure(level.name, foreground=level.colour,
                                           font=(FONT_FAMILY, 9, "bold"))
        self.detail_text.tag_configure("pass", foreground=COLOUR_GOOD)
        self.detail_text.tag_configure("fail", foreground=COLOUR_BAD)
        self.detail_text.tag_configure("muted", foreground=COLOUR_MUTED)
        self.detail_text.bind("<Key>", self._block_typing)   # read-only, but scrollable

        scroll = ttk.Scrollbar(text_wrap, orient="vertical", command=self.detail_text.yview)
        self.detail_text.configure(yscrollcommand=scroll.set)
        self.detail_text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        # ---- Footer buttons ----
        footer = ttk.Frame(root)
        footer.pack(fill="x", pady=(12, 0))

        ttk.Button(footer, text="Clear", command=self._clear).pack(side="left")
        ttk.Button(footer, text="Copy report", command=self._copy_report).pack(side="left", padx=8)
        ttk.Button(footer, text="Exit", command=self._on_close).pack(side="right")

        # ---- Status bar for errors / feedback ----
        self.status_var = tk.StringVar(value="Ready. Passwords are analysed locally and never stored.")
        self.status_label = ttk.Label(root, textvariable=self.status_var,
                                      style="Header.TLabel", font=FONT_SUBTITLE,
                                      foreground=COLOUR_MUTED)
        self.status_label.pack(anchor="w", pady=(10, 0))

        self.entry.focus_set()

    def _centre_window(self, width: int, height: int) -> None:
        """Size the window and place it in the middle of the screen.

        Tk reports logical sizes, so the geometry is adjusted downward on
        high-DPI displays to keep the whole window on screen.
        """
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        width = min(width, screen_w - 40)
        height = min(height, screen_h - 90)      # leave room for the taskbar
        x = max(0, (screen_w - width) // 2)
        y = max(0, (screen_h - height) // 2 - 20)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _card(
        self,
        parent: tk.Misc,
        *,
        grid: bool = False,
        expand: bool = False,
        **layout_options: object,
    ) -> ttk.Frame:
        """Create a white panel with a 1-pixel border and inner padding.

        Returns the *inner* frame, which is the widget callers add children to.
        Pass ``grid=True`` plus grid options when the parent uses a grid layout;
        otherwise the card is packed vertically like the other sections.
        Set ``expand=True`` to let the card absorb the leftover window height.
        """
        outer = tk.Frame(parent, bg=COLOUR_BORDER)     # 1 px border effect
        pady = layout_options.pop("pady", (0, 8))
        if grid:
            outer.grid(**layout_options)               # type: ignore[arg-type]
        else:
            outer.pack(fill="both" if expand else "x", expand=expand, pady=pady)

        inner = ttk.Frame(outer, style="Card.TFrame", padding=12)
        inner.pack(fill="both", expand=True, padx=1, pady=1)
        return inner

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------
    def _on_password_changed(self, *_args: object) -> None:
        """Debounce keystrokes, then refresh the view."""
        # Cancel the previous pending refresh so typing stays responsive.
        if self._debounce_job is not None:
            try:
                self.after_cancel(self._debounce_job)
            except tk.TclError:
                pass
        self._debounce_job = self.after(DEBOUNCE_MS, self._refresh)

    def _flip_visibility(self) -> None:
        """Button handler: invert the checkbox state, then apply it."""
        self._show_password.set(not self._show_password.get())
        self._toggle_visibility()

    def _toggle_visibility(self) -> None:
        """Switch the entry between masked (bullet) and plain text.

        Called both by the checkbox (which updates the variable itself) and
        indirectly by the Show/Hide button through :meth:`_flip_visibility`.
        """
        show = self._show_password.get()
        self.entry.configure(show="" if show else "\u2022")
        self.toggle_button.configure(text="Hide" if show else "Show")

    def _clear(self) -> None:
        """Reset the form to its initial state."""
        self.password_var.set("")
        self._refresh()          # render the empty state immediately
        self.entry.focus_set()
        self.status_var.set("Cleared.")

    def _copy_report(self) -> None:
        """Copy the visible analysis to the clipboard (useful for reports)."""
        content = self.detail_text.get("1.0", "end-1c").strip()
        if not content:
            return
        self.clipboard_clear()
        self.clipboard_append(content)
        self.status_var.set("Report copied to clipboard.")

    def _on_close(self) -> None:
        """Cancel pending timers and destroy the window cleanly."""
        if self._debounce_job is not None:
            try:
                self.after_cancel(self._debounce_job)
            except tk.TclError:
                pass
        self.destroy()

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------
    def _refresh(self, initial: bool = False) -> None:
        """Re-run the analysis and update every widget.

        All rendering is wrapped in try/except: a GUI must never crash because
        of an unexpected value, it should degrade gracefully and log it in the
        status bar instead.
        """
        self._debounce_job = None
        password = self.password_var.get()

        try:
            report = self.analyzer.analyse(password)
        except Exception as exc:                      # noqa: BLE001 - last-resort guard
            self.status_var.set(f"Analysis error: {exc}")
            return

        try:
            self._render(report, empty=not password)
            if not initial:
                self.status_var.set("Analysed locally - nothing is saved or sent anywhere.")
        except tk.TclError as exc:
            # Raised if the window was destroyed while a timer was pending.
            self.status_var.set(f"UI error: {exc}")

    def _render(self, report: PasswordReport, empty: bool) -> None:
        """Push a :class:`PasswordReport` into the widgets."""
        # 1) Meter ------------------------------------------------------
        self.meter.update_display(report.score, report.level, empty)

        # 2) Entropy line ----------------------------------------------
        if empty:
            self.entropy_label.configure(text="")
        else:
            self.entropy_label.configure(
                text=(f"Estimated entropy: {report.entropy_bits:.1f} bits   |   "
                      f"{report.passed_count}/{report.total_criteria} requirements met"
                      + (f"   |   penalty: -{report.penalty_points} pts" if report.penalty_points else ""))
            )

        # 3) Checklist --------------------------------------------------
        for criterion in report.criteria:
            label = self.criteria_rows[criterion.key]
            if criterion.passed:
                label.configure(text=f"\u2713  {criterion.label}", foreground=COLOUR_GOOD)
            else:
                label.configure(text=f"\u2717  {criterion.label}", foreground=COLOUR_BAD)

        # 4) Suggestions ------------------------------------------------
        if empty:
            self.suggestion_label.configure(
                text="Start typing a password to see live feedback.",
                foreground=COLOUR_MUTED,
            )
        else:
            bullets = "\n".join(f"\u2022  {s}" for s in report.suggestions[:5])
            self.suggestion_label.configure(text=bullets, foreground=COLOUR_TEXT)

        # 5) Detailed analysis ------------------------------------------
        self.detail_text.configure(state="normal")
        self.detail_text.delete("1.0", "end")

        if empty:
            self.detail_text.insert(
                "end",
                f"Type a password above.\n\nRules applied:\n"
                f"  - minimum length {MIN_LENGTH}\n"
                f"  - uppercase, lowercase, digit and special character\n"
                f"  - common/leaked password and pattern checks\n",
            )
        else:
            # First line: the verdict, coloured by level.
            verdict = f"{report.level.value}  -  {report.score}/100\n"
            self.detail_text.insert("end", verdict, report.level.name)
            self.detail_text.insert("end", "\n")

            for line in report.explanations:
                if line.startswith("[PASS]"):
                    self.detail_text.insert("end", line + "\n", "pass")
                elif line.startswith("[FAIL]"):
                    self.detail_text.insert("end", line + "\n", "fail")
                elif line.startswith("  - "):
                    self.detail_text.insert("end", line + "\n", "muted")
                else:
                    self.detail_text.insert("end", line + "\n")

        self.detail_text.configure(state="disabled")
        self.detail_text.yview_moveto(0.0)

    # ------------------------------------------------------------------
    # Small helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _block_typing(event: tk.Event) -> str | None:
        """Allow navigation/clipboard keys in the read-only Text widget."""
        allowed = {
            "Left", "Right", "Up", "Down", "Prior", "Next", "Home", "End",
            "Control-c", "Control-C", "Control-a", "Control-A",
            "Control-x", "Control-X",
        }
        key = event.keysym
        if key in allowed or (event.state & 0x4 and key.lower() in {"c", "a", "x"}):
            return None
        if key in {"Tab", "ISO_Left_Tab"}:
            return None
        return "break"


def run() -> None:
    """Create the application and enter the Tk event loop."""
    app = PasswordStrengthApp()
    app.mainloop()
