"""Minimalist, modern floating internet speed widget with bold digits."""

from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from typing import Any

from .config import APP_NAME, THEMES, load_config, save_config
from .monitor import NetworkMonitor, NetworkSnapshot, format_bytes, format_speed
from .win_effects import apply_window_effects, enable_dpi_awareness, get_top_level_hwnd, get_work_area

MODES = ("card", "pill", "vertical")
MODE_LABELS = {
    "card": "Minimal Card",
    "pill": "Compact Pill",
    "vertical": "Mini Vertical",
}
MODE_SIZES = {
    "card": (316, 186),
    "pill": (272, 46),
    "vertical": (166, 146),
}
UNIT_LABELS = {
    "bytes_auto": "Auto (B/s – GB/s)",
    "bits_auto": "Auto (bps – Gbps)",
    "MBps": "MB/s (Fixed)",
    "Mbps": "Mbps (Fixed)",
}


def blend_hex(c1: str, c2: str, ratio: float) -> str:
    """Blend two #RRGGBB colors (ratio=0 -> c1, ratio=1 -> c2)."""
    r = max(0.0, min(1.0, ratio))
    a = c1.lstrip("#")
    b = c2.lstrip("#")
    ar, ag, ab = int(a[0:2], 16), int(a[2:4], 16), int(a[4:6], 16)
    br, bg, bb = int(b[0:2], 16), int(b[2:4], 16), int(b[4:6], 16)
    rr = int(ar + (br - ar) * r)
    rg = int(ag + (bg - ag) * r)
    rb = int(ab + (bb - ab) * r)
    return f"#{rr:02X}{rg:02X}{rb:02X}"


def truncate_text(text: str, max_len: int = 18) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 1] + "…"


def pick_modern_font(root: tk.Tk) -> str:
    """Choose the sharpest modern sans-serif available on Windows."""
    available = set(tkfont.families(root))
    for name in ("Segoe UI Variable Display", "Segoe UI Variable Text", "Inter", "Segoe UI"):
        if name in available:
            return name
    return "Segoe UI"


class NetPulseApp:
    """Main floating desktop widget application."""

    def __init__(self) -> None:
        enable_dpi_awareness()

        self.cfg: dict[str, Any] = load_config()
        self.monitor = NetworkMonitor(interface=self.cfg["interface"], history_len=48)
        self.monitor.start()

        self.root = tk.Tk()
        self.root.title(APP_NAME)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", bool(self.cfg["always_on_top"]))
        self.root.attributes("-alpha", float(self.cfg["opacity"]))

        self.FONT = pick_modern_font(self.root)

        self._drag_offset_x = 0
        self._drag_offset_y = 0
        self._dragging = False
        self._after_id: str | None = None
        self._settings_win: tk.Toplevel | None = None
        self._last_snapshot: NetworkSnapshot | None = None
        self._hover_btns: dict[str, bool] = {}

        self.canvas = tk.Canvas(
            self.root,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Mouse interactions
        self.canvas.bind("<ButtonPress-1>", self._on_mouse_down)
        self.canvas.bind("<B1-Motion>", self._on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_mouse_up)
        self.canvas.bind("<Double-Button-1>", self._on_double_click)
        self.canvas.bind("<Button-3>", self._show_context_menu)
        self.canvas.bind("<Motion>", self._on_mouse_move)
        self.canvas.bind("<Leave>", self._on_mouse_leave)

        # Keyboard shortcuts
        self.root.bind("<Control-m>", lambda _e: self.cycle_mode())
        self.root.bind("<Control-t>", lambda _e: self.cycle_theme())
        self.root.bind("<Control-p>", lambda _e: self.toggle_pause())
        self.root.bind("<Control-q>", lambda _e: self.quit())

        self._btn_rects: dict[str, tuple[int, int, int, int]] = {}

        self._apply_geometry(initial=True)
        self._apply_theme()
        self.root.protocol("WM_DELETE_WINDOW", self.quit)

        self._tick()

    @property
    def theme(self) -> dict[str, str]:
        return THEMES.get(self.cfg["theme"], THEMES["midnight"])

    def _apply_theme(self) -> None:
        t = self.theme
        self.root.configure(bg=t["bg"])
        self.canvas.configure(bg=t["bg"])
        self.root.update_idletasks()
        hwnd = get_top_level_hwnd(self.root)
        is_dark = self.cfg["theme"] != "arctic"
        apply_window_effects(hwnd, border_hex=t["border"], dark_mode=is_dark)

    def _apply_geometry(self, initial: bool = False) -> None:
        w, h = MODE_SIZES[self.cfg["mode"]]
        left, top, right, bottom = get_work_area()

        x = self.cfg.get("x")
        y = self.cfg.get("y")

        if initial and (x is None or y is None):
            x = right - w - 20
            y = bottom - h - 20
        elif x is None or y is None:
            x = right - w - 20
            y = bottom - h - 20
        else:
            x = int(x)
            y = int(y)

        x = max(left + 4, min(x, right - w - 4))
        y = max(top + 4, min(y, bottom - h - 4))

        self.cfg["x"] = x
        self.cfg["y"] = y
        self.root.geometry(f"{w}x{h}+{x}+{y}")
        self.canvas.configure(width=w, height=h)

    def _save(self) -> None:
        save_config(self.cfg)

    # ── Interactions ────────────────────────────────────────────────────

    def _hit_button(self, x: int, y: int) -> str | None:
        for name, (x1, y1, x2, y2) in self._btn_rects.items():
            if x1 <= x <= x2 and y1 <= y <= y2:
                return name
        return None

    def _on_mouse_down(self, event: tk.Event) -> None:
        btn = self._hit_button(event.x, event.y)
        if btn:
            self._handle_button_click(btn)
            return
        self._dragging = True
        self._drag_offset_x = event.x_root - self.root.winfo_x()
        self._drag_offset_y = event.y_root - self.root.winfo_y()

    def _on_mouse_drag(self, event: tk.Event) -> None:
        if not self._dragging:
            return
        nx = event.x_root - self._drag_offset_x
        ny = event.y_root - self._drag_offset_y
        self.root.geometry(f"+{nx}+{ny}")
        self.cfg["x"] = nx
        self.cfg["y"] = ny

    def _on_mouse_up(self, _event: tk.Event) -> None:
        if self._dragging:
            self._dragging = False
            self._save()

    def _on_double_click(self, event: tk.Event) -> None:
        if self._hit_button(event.x, event.y):
            return
        self.cycle_mode()

    def _on_mouse_move(self, event: tk.Event) -> None:
        hit = self._hit_button(event.x, event.y)
        self.canvas.configure(cursor="hand2" if hit else "fleur")
        changed = False
        for name in list(self._btn_rects):
            active = name == hit
            if self._hover_btns.get(name, False) != active:
                self._hover_btns[name] = active
                changed = True
        if changed and self._last_snapshot is not None:
            self._render(self._last_snapshot)

    def _on_mouse_leave(self, _event: tk.Event) -> None:
        if any(self._hover_btns.values()):
            self._hover_btns.clear()
            if self._last_snapshot is not None:
                self._render(self._last_snapshot)

    def _handle_button_click(self, name: str) -> None:
        if name == "close":
            self.quit()
        elif name == "mode":
            self.cycle_mode()
        elif name == "pin":
            self.toggle_topmost()
        elif name == "settings":
            self.open_settings()

    # ── Actions ─────────────────────────────────────────────────────────

    def set_mode(self, mode: str) -> None:
        if mode not in MODES:
            return
        old_w = MODE_SIZES[self.cfg["mode"]][0]
        new_w = MODE_SIZES[mode][0]
        cur_right = self.root.winfo_x() + old_w
        self.cfg["mode"] = mode
        self.cfg["x"] = cur_right - new_w
        self.cfg["y"] = self.root.winfo_y()
        self._apply_geometry()
        self._save()
        if self._last_snapshot is not None:
            self._render(self._last_snapshot)

    def cycle_mode(self) -> None:
        idx = MODES.index(self.cfg["mode"])
        self.set_mode(MODES[(idx + 1) % len(MODES)])

    def set_theme(self, theme_key: str) -> None:
        if theme_key not in THEMES:
            return
        self.cfg["theme"] = theme_key
        self._apply_theme()
        self._save()
        if self._last_snapshot is not None:
            self._render(self._last_snapshot)
        if self._settings_win and self._settings_win.winfo_exists():
            self._settings_win.destroy()
            self.open_settings()

    def cycle_theme(self) -> None:
        keys = list(THEMES.keys())
        idx = keys.index(self.cfg["theme"])
        self.set_theme(keys[(idx + 1) % len(keys)])

    def set_unit(self, unit: str) -> None:
        self.cfg["unit"] = unit
        self._save()
        if self._last_snapshot is not None:
            self._render(self._last_snapshot)

    def set_opacity(self, alpha: float) -> None:
        val = max(0.45, min(1.0, float(alpha)))
        self.cfg["opacity"] = val
        self.root.attributes("-alpha", val)
        self._save()

    def set_refresh_ms(self, ms: int) -> None:
        self.cfg["refresh_ms"] = max(500, min(5000, int(ms)))
        self._save()

    def set_interface(self, iface: str) -> None:
        self.cfg["interface"] = iface
        self.monitor.set_interface(iface)
        self._save()

    def toggle_topmost(self) -> None:
        val = not bool(self.cfg["always_on_top"])
        self.cfg["always_on_top"] = val
        self.root.attributes("-topmost", val)
        self._save()
        if self._last_snapshot is not None:
            self._render(self._last_snapshot)

    def toggle_pause(self) -> None:
        self.monitor.set_paused(not self.monitor.paused)
        if self._last_snapshot is not None:
            self._last_snapshot.paused = self.monitor.paused
            self._render(self._last_snapshot)

    def toggle_ping(self) -> None:
        self.cfg["show_ping"] = not bool(self.cfg["show_ping"])
        self._save()
        if self._last_snapshot is not None:
            self._render(self._last_snapshot)

    def reset_session(self) -> None:
        self.monitor.reset_session()

    def snap_to(self, corner: str) -> None:
        w, h = MODE_SIZES[self.cfg["mode"]]
        left, top, right, bottom = get_work_area()
        pad = 16
        positions = {
            "tl": (left + pad, top + pad),
            "tr": (right - w - pad, top + pad),
            "bl": (left + pad, bottom - h - pad),
            "br": (right - w - pad, bottom - h - pad),
        }
        if corner in positions:
            x, y = positions[corner]
            self.cfg["x"], self.cfg["y"] = x, y
            self.root.geometry(f"{w}x{h}+{x}+{y}")
            self._save()

    # ── Context Menu ────────────────────────────────────────────────────

    def _show_context_menu(self, event: tk.Event) -> None:
        self._popup_menu(event.x_root, event.y_root)

    def _popup_menu(self, x_root: int, y_root: int) -> None:
        t = self.theme
        menu_opts = dict(
            tearoff=0,
            bg=t["surface"],
            fg=t["text"],
            activebackground=t["down"],
            activeforeground="#09090B",
            bd=0,
            font=(self.FONT, 9, "bold"),
        )
        menu = tk.Menu(self.root, **menu_opts)

        mode_menu = tk.Menu(menu, **menu_opts)
        for m in MODES:
            mark = "● " if self.cfg["mode"] == m else "   "
            mode_menu.add_command(label=f"{mark}{MODE_LABELS[m]}", command=lambda mm=m: self.set_mode(mm))
        menu.add_cascade(label="Widget Mode", menu=mode_menu)

        theme_menu = tk.Menu(menu, **menu_opts)
        for key, pal in THEMES.items():
            mark = "● " if self.cfg["theme"] == key else "   "
            theme_menu.add_command(label=f"{mark}{pal['label']}", command=lambda k=key: self.set_theme(k))
        menu.add_cascade(label="Theme", menu=theme_menu)

        unit_menu = tk.Menu(menu, **menu_opts)
        for key, label in UNIT_LABELS.items():
            mark = "● " if self.cfg["unit"] == key else "   "
            unit_menu.add_command(label=f"{mark}{label}", command=lambda k=key: self.set_unit(k))
        menu.add_cascade(label="Speed Units", menu=unit_menu)

        snap_menu = tk.Menu(menu, **menu_opts)
        snap_menu.add_command(label="Top Left", command=lambda: self.snap_to("tl"))
        snap_menu.add_command(label="Top Right", command=lambda: self.snap_to("tr"))
        snap_menu.add_command(label="Bottom Left", command=lambda: self.snap_to("bl"))
        snap_menu.add_command(label="Bottom Right", command=lambda: self.snap_to("br"))
        menu.add_cascade(label="Snap to Corner", menu=snap_menu)

        op_menu = tk.Menu(menu, **menu_opts)
        for pct in (100, 96, 85, 75, 60):
            alpha = pct / 100.0
            mark = "● " if abs(float(self.cfg["opacity"]) - alpha) < 0.03 else "   "
            op_menu.add_command(label=f"{mark}{pct}%", command=lambda a=alpha: self.set_opacity(a))
        menu.add_cascade(label="Opacity", menu=op_menu)

        rate_menu = tk.Menu(menu, **menu_opts)
        for ms, lbl in ((500, "Fast (0.5s)"), (1000, "Normal (1.0s)"), (2000, "Eco (2.0s)")):
            mark = "● " if int(self.cfg["refresh_ms"]) == ms else "   "
            rate_menu.add_command(label=f"{mark}{lbl}", command=lambda v=ms: self.set_refresh_ms(v))
        menu.add_cascade(label="Refresh Rate", menu=rate_menu)

        iface_menu = tk.Menu(menu, **menu_opts)
        mark = "● " if self.cfg["interface"] == "ALL" else "   "
        iface_menu.add_command(label=f"{mark}All Adapters", command=lambda: self.set_interface("ALL"))
        iface_menu.add_separator()
        for iface in self.monitor.list_interfaces():
            mark = "● " if self.cfg["interface"] == iface else "   "
            iface_menu.add_command(label=f"{mark}{iface}", command=lambda n=iface: self.set_interface(n))
        menu.add_cascade(label="Network Adapter", menu=iface_menu)

        menu.add_separator()
        pin_mark = "✓ " if self.cfg["always_on_top"] else "   "
        menu.add_command(label=f"{pin_mark}Always on Top", command=self.toggle_topmost)
        ping_mark = "✓ " if self.cfg["show_ping"] else "   "
        menu.add_command(label=f"{ping_mark}Show Ping", command=self.toggle_ping)
        menu.add_command(
            label="Resume" if self.monitor.paused else "Pause",
            command=self.toggle_pause,
        )
        menu.add_command(label="Reset Session", command=self.reset_session)
        menu.add_command(label="Settings…", command=self.open_settings)
        menu.add_separator()
        menu.add_command(label="Exit", command=self.quit)

        try:
            menu.tk_popup(x_root, y_root)
        finally:
            menu.grab_release()

    # ── Settings Dialog ─────────────────────────────────────────────────

    def open_settings(self) -> None:
        if self._settings_win and self._settings_win.winfo_exists():
            self._settings_win.lift()
            return

        t = self.theme
        win = tk.Toplevel(self.root)
        self._settings_win = win
        win.title(f"{APP_NAME} Settings")
        win.configure(bg=t["bg"])
        win.resizable(False, False)
        win.attributes("-topmost", True)

        wx = max(20, self.root.winfo_x() - 280)
        wy = max(20, self.root.winfo_y() - 60)
        win.geometry(f"272x352+{wx}+{wy}")
        win.update_idletasks()
        apply_window_effects(get_top_level_hwnd(win), border_hex=t["border"], dark_mode=self.cfg["theme"] != "arctic")

        pad = tk.Frame(win, bg=t["bg"], padx=18, pady=16)
        pad.pack(fill=tk.BOTH, expand=True)

        tk.Label(pad, text="SETTINGS", font=(self.FONT, 11, "bold"), bg=t["bg"], fg=t["text"]).pack(
            anchor="w", pady=(0, 12)
        )

        # Theme selector
        tk.Label(pad, text="THEME", font=(self.FONT, 7, "bold"), bg=t["bg"], fg=t["muted"]).pack(anchor="w")
        tf = tk.Frame(pad, bg=t["bg"])
        tf.pack(fill=tk.X, pady=(4, 12))
        for key, pal in THEMES.items():
            active = self.cfg["theme"] == key
            btn = tk.Button(
                tf,
                text=pal["label"].split()[0],
                font=(self.FONT, 8, "bold"),
                bg=pal["down"] if active else t["surface"],
                fg="#09090B" if active else t["text"],
                activebackground=t["surface_hover"],
                activeforeground=t["text"],
                relief=tk.FLAT,
                bd=0,
                padx=8,
                pady=5,
                cursor="hand2",
                command=lambda k=key: self.set_theme(k),
            )
            btn.pack(side=tk.LEFT, padx=(0, 4))

        # Mode selector
        tk.Label(pad, text="LAYOUT", font=(self.FONT, 7, "bold"), bg=t["bg"], fg=t["muted"]).pack(anchor="w")
        mf = tk.Frame(pad, bg=t["bg"])
        mf.pack(fill=tk.X, pady=(4, 12))
        for m in MODES:
            active = self.cfg["mode"] == m
            btn = tk.Button(
                mf,
                text=m.capitalize(),
                font=(self.FONT, 8, "bold"),
                bg=t["text"] if active else t["surface"],
                fg=t["bg"] if active else t["text"],
                activebackground=t["surface_hover"],
                activeforeground=t["text"],
                relief=tk.FLAT,
                bd=0,
                padx=12,
                pady=5,
                cursor="hand2",
                command=lambda mm=m: (self.set_mode(mm), win.destroy(), self.open_settings()),
            )
            btn.pack(side=tk.LEFT, padx=(0, 4))

        # Units selector
        tk.Label(pad, text="UNITS", font=(self.FONT, 7, "bold"), bg=t["bg"], fg=t["muted"]).pack(anchor="w")
        unit_var = tk.StringVar(value=self.cfg["unit"])
        uf = tk.Frame(pad, bg=t["bg"])
        uf.pack(fill=tk.X, pady=(4, 10))
        for key, short_lbl in (("bytes_auto", "Auto B/s"), ("bits_auto", "Auto bps"), ("MBps", "MB/s"), ("Mbps", "Mbps")):
            tk.Radiobutton(
                uf,
                text=short_lbl,
                variable=unit_var,
                value=key,
                bg=t["bg"],
                fg=t["text"],
                selectcolor=t["surface"],
                activebackground=t["bg"],
                activeforeground=t["text"],
                font=(self.FONT, 8, "bold"),
                command=lambda v=key: self.set_unit(v),
            ).pack(side=tk.LEFT, padx=(0, 1))

        # Opacity slider
        tk.Label(pad, text="OPACITY", font=(self.FONT, 7, "bold"), bg=t["bg"], fg=t["muted"]).pack(anchor="w")
        op_var = tk.DoubleVar(value=round(float(self.cfg["opacity"]) * 100))
        tk.Scale(
            pad,
            from_=50,
            to=100,
            orient=tk.HORIZONTAL,
            variable=op_var,
            bg=t["bg"],
            fg=t["text"],
            troughcolor=t["surface"],
            activebackground=t["down"],
            highlightthickness=0,
            bd=0,
            font=(self.FONT, 8, "bold"),
            command=lambda val: self.set_opacity(float(val) / 100.0),
        ).pack(fill=tk.X, pady=(0, 8))

        # Toggles
        top_var = tk.BooleanVar(value=bool(self.cfg["always_on_top"]))
        tk.Checkbutton(
            pad,
            text="Always on top",
            variable=top_var,
            bg=t["bg"],
            fg=t["text"],
            selectcolor=t["surface"],
            activebackground=t["bg"],
            activeforeground=t["text"],
            font=(self.FONT, 9, "bold"),
            command=self.toggle_topmost,
        ).pack(anchor="w", pady=1)

        ping_var = tk.BooleanVar(value=bool(self.cfg["show_ping"]))
        tk.Checkbutton(
            pad,
            text="Show live ping",
            variable=ping_var,
            bg=t["bg"],
            fg=t["text"],
            selectcolor=t["surface"],
            activebackground=t["bg"],
            activeforeground=t["text"],
            font=(self.FONT, 9, "bold"),
            command=self.toggle_ping,
        ).pack(anchor="w", pady=1)

        af = tk.Frame(pad, bg=t["bg"])
        af.pack(fill=tk.X, side=tk.BOTTOM, pady=(10, 0))
        tk.Button(
            af,
            text="Reset",
            font=(self.FONT, 8, "bold"),
            bg=t["surface"],
            fg=t["text"],
            activebackground=t["surface_hover"],
            activeforeground=t["text"],
            relief=tk.FLAT,
            bd=0,
            padx=12,
            pady=5,
            cursor="hand2",
            command=self.reset_session,
        ).pack(side=tk.LEFT)
        tk.Button(
            af,
            text="Done",
            font=(self.FONT, 8, "bold"),
            bg=t["down"],
            fg="#09090B",
            activebackground=t["accent"],
            activeforeground="#09090B",
            relief=tk.FLAT,
            bd=0,
            padx=16,
            pady=5,
            cursor="hand2",
            command=win.destroy,
        ).pack(side=tk.RIGHT)

    # ── Canvas Drawing Helpers ──────────────────────────────────────────

    def _round_rect(self, x1: float, y1: float, x2: float, y2: float, r: float = 8, **kwargs) -> int:
        pts = [
            x1 + r, y1,
            x2 - r, y1,
            x2, y1,
            x2, y1 + r,
            x2, y2 - r,
            x2, y2,
            x2 - r, y2,
            x1 + r, y2,
            x1, y2,
            x1, y2 - r,
            x1, y1 + r,
            x1, y1,
        ]
        return self.canvas.create_polygon(pts, smooth=True, **kwargs)

    def _draw_button(self, name: str, cx: int, cy: int, glyph: str, danger: bool = False) -> None:
        t = self.theme
        hovered = self._hover_btns.get(name, False)
        r = 10
        x1, y1, x2, y2 = cx - r, cy - r, cx + r, cy + r
        self._btn_rects[name] = (x1, y1, x2, y2)
        if hovered:
            bg = t["bad"] if danger else t["surface_hover"]
            self._round_rect(x1, y1, x2, y2, r=5, fill=bg, outline="")
            fg = "#FFFFFF" if danger else t["text"]
        else:
            fg = blend_hex(t["bg"], t["muted"], 0.72)
            if name == "pin" and self.cfg["always_on_top"]:
                fg = t["down"]
        self.canvas.create_text(cx, cy, text=glyph, fill=fg, font=(self.FONT, 9, "bold"))

    def _draw_minimal_sparkline(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        down_data: list[float],
        up_data: list[float],
    ) -> None:
        t = self.theme
        w = x2 - x1
        h = y2 - y1
        if w <= 10 or h <= 6:
            return

        peak = max(max(down_data, default=0.0), max(up_data, default=0.0), 1024.0)
        scale_max = peak * 1.15

        def build_pts(series: list[float]) -> list[float]:
            n = len(series)
            if n < 2:
                return [x1, y2, x2, y2]
            pts: list[float] = []
            step = w / (n - 1)
            for i, val in enumerate(series):
                px = x1 + i * step
                ratio = max(0.0, min(1.0, val / scale_max))
                py = y2 - 1 - ratio * (h - 4)
                pts.extend([px, py])
            return pts

        d_pts = build_pts(down_data)
        u_pts = build_pts(up_data)

        # Clean translucent-look download fill only (keeps it ultra-minimal)
        fill_col = blend_hex(t["bg"], t["down"], 0.14)
        self.canvas.create_polygon([x1, y2] + d_pts + [x2, y2], fill=fill_col, outline="")

        # Crisp upload line + bold download line
        self.canvas.create_line(u_pts, fill=t["up"], width=1.6, smooth=True, capstyle=tk.ROUND)
        self.canvas.create_line(d_pts, fill=t["down"], width=2.2, smooth=True, capstyle=tk.ROUND)

        # Minimal live dot at latest download point
        if len(d_pts) >= 2:
            dx, dy = d_pts[-2], d_pts[-1]
            self.canvas.create_oval(dx - 3, dy - 3, dx + 3, dy + 3, fill=t["down"], outline=t["bg"], width=1.2)

    def _ping_color_and_text(self, snap: NetworkSnapshot) -> tuple[str, str]:
        t = self.theme
        if snap.paused:
            return t["warn"], "PAUSED"
        if not snap.is_online or snap.ping_ms is None:
            return t["bad"], "OFFLINE"
        ms = snap.ping_ms
        if ms < 50:
            col = t["good"]
        elif ms < 120:
            col = t["warn"]
        else:
            col = t["bad"]
        return col, f"{ms:.0f} ms"

    # ── Render Modes ────────────────────────────────────────────────────

    def _render(self, snap: NetworkSnapshot) -> None:
        self.canvas.delete("all")
        self._btn_rects.clear()

        mode = self.cfg["mode"]
        if mode == "pill":
            self._render_pill(snap)
        elif mode == "vertical":
            self._render_vertical(snap)
        else:
            self._render_card(snap)

    def _render_card(self, snap: NetworkSnapshot) -> None:
        t = self.theme
        w, h = MODE_SIZES["card"]
        unit = self.cfg["unit"]
        status_col, ping_txt = self._ping_color_and_text(snap)

        # Razor-clean outer hairline border
        self.canvas.create_rectangle(0, 0, w - 1, h - 1, outline=t["border"], width=1)

        # Top minimal row: status dot + bold ping | subtle action icons
        self.canvas.create_oval(18, 16, 26, 24, fill=status_col, outline="")
        if self.cfg["show_ping"]:
            self.canvas.create_text(
                33, 20, anchor="w", text=ping_txt, fill=t["text"], font=(self.FONT, 9, "bold")
            )
        else:
            self.canvas.create_text(
                33, 20, anchor="w", text="LIVE", fill=t["muted"], font=(self.FONT, 8, "bold")
            )

        self._draw_button("mode", w - 82, 20, "▣")
        self._draw_button("pin", w - 60, 20, "◆" if self.cfg["always_on_top"] else "•")
        self._draw_button("settings", w - 38, 20, "⚙")
        self._draw_button("close", w - 17, 20, "×", danger=True)

        # Main hero numbers — zero inner boxes, huge bold digits, pure whitespace
        d_val, d_unit = format_speed(snap.down_bps, unit)
        u_val, u_unit = format_speed(snap.up_bps, unit)

        left_x = 18
        right_x = w // 2 + 12

        # Download column
        self.canvas.create_text(left_x, 47, anchor="w", text="↓  DOWN", fill=t["down"], font=(self.FONT, 8, "bold"))
        self.canvas.create_text(left_x, 76, anchor="w", text=d_val, fill=t["text"], font=(self.FONT, 27, "bold"))
        self.canvas.create_text(left_x, 102, anchor="w", text=d_unit, fill=t["muted"], font=(self.FONT, 9, "bold"))

        # Upload column
        self.canvas.create_text(right_x, 47, anchor="w", text="↑  UP", fill=t["up"], font=(self.FONT, 8, "bold"))
        self.canvas.create_text(right_x, 76, anchor="w", text=u_val, fill=t["text"], font=(self.FONT, 27, "bold"))
        self.canvas.create_text(right_x, 102, anchor="w", text=u_unit, fill=t["muted"], font=(self.FONT, 9, "bold"))

        # Clean borderless sparkline across full width
        self._draw_minimal_sparkline(18, 114, w - 18, 152, snap.history_down, snap.history_up)

        # Subtle divider + clean bold footer
        self.canvas.create_line(18, 159, w - 18, 159, fill=t["grid"], width=1)
        self.canvas.create_text(
            18,
            172,
            anchor="w",
            text=f"↓ {format_bytes(snap.session_down)}   ↑ {format_bytes(snap.session_up)}",
            fill=t["text"],
            font=(self.FONT, 8, "bold"),
        )
        iface = truncate_text(snap.interface_label, 16)
        self.canvas.create_text(
            w - 18,
            172,
            anchor="e",
            text=iface,
            fill=t["muted"],
            font=(self.FONT, 8, "bold"),
        )

    def _render_pill(self, snap: NetworkSnapshot) -> None:
        t = self.theme
        w, h = MODE_SIZES["pill"]
        unit = self.cfg["unit"]
        status_col, _ = self._ping_color_and_text(snap)

        self.canvas.create_rectangle(0, 0, w - 1, h - 1, outline=t["border"], width=1)

        # Live dot
        self.canvas.create_oval(13, h // 2 - 4, 21, h // 2 + 4, fill=status_col, outline="")

        d_val, d_unit = format_speed(snap.down_bps, unit)
        u_val, u_unit = format_speed(snap.up_bps, unit)

        # Bold download readout
        self.canvas.create_text(28, h // 2, anchor="w", text="↓", fill=t["down"], font=(self.FONT, 12, "bold"))
        self.canvas.create_text(42, h // 2, anchor="w", text=d_val, fill=t["text"], font=(self.FONT, 12, "bold"))
        self.canvas.create_text(86, h // 2 + 1, anchor="w", text=d_unit, fill=t["muted"], font=(self.FONT, 8, "bold"))

        # Subtle vertical divider
        self.canvas.create_line(124, 13, 124, h - 13, fill=t["border"], width=1)

        # Bold upload readout
        self.canvas.create_text(133, h // 2, anchor="w", text="↑", fill=t["up"], font=(self.FONT, 12, "bold"))
        self.canvas.create_text(147, h // 2, anchor="w", text=u_val, fill=t["text"], font=(self.FONT, 12, "bold"))
        self.canvas.create_text(191, h // 2 + 1, anchor="w", text=u_unit, fill=t["muted"], font=(self.FONT, 8, "bold"))

        self._draw_button("mode", w - 36, h // 2, "⤢")
        self._draw_button("close", w - 16, h // 2, "×", danger=True)

    def _render_vertical(self, snap: NetworkSnapshot) -> None:
        t = self.theme
        w, h = MODE_SIZES["vertical"]
        unit = self.cfg["unit"]
        status_col, ping_txt = self._ping_color_and_text(snap)

        self.canvas.create_rectangle(0, 0, w - 1, h - 1, outline=t["border"], width=1)

        # Header
        self.canvas.create_oval(13, 13, 20, 20, fill=status_col, outline="")
        self.canvas.create_text(27, 16, anchor="w", text=ping_txt, fill=t["text"], font=(self.FONT, 8, "bold"))
        self._draw_button("mode", w - 35, 16, "▣")
        self._draw_button("close", w - 15, 16, "×", danger=True)

        d_val, d_unit = format_speed(snap.down_bps, unit)
        u_val, u_unit = format_speed(snap.up_bps, unit)

        # Bold stacked digits (no inner boxes)
        self.canvas.create_text(14, 49, anchor="w", text="↓", fill=t["down"], font=(self.FONT, 15, "bold"))
        self.canvas.create_text(32, 48, anchor="w", text=d_val, fill=t["text"], font=(self.FONT, 19, "bold"))
        self.canvas.create_text(w - 13, 50, anchor="e", text=d_unit, fill=t["muted"], font=(self.FONT, 8, "bold"))

        self.canvas.create_text(14, 86, anchor="w", text="↑", fill=t["up"], font=(self.FONT, 15, "bold"))
        self.canvas.create_text(32, 85, anchor="w", text=u_val, fill=t["text"], font=(self.FONT, 19, "bold"))
        self.canvas.create_text(w - 13, 87, anchor="e", text=u_unit, fill=t["muted"], font=(self.FONT, 8, "bold"))

        # Clean bottom sparkline
        self._draw_minimal_sparkline(12, 108, w - 12, h - 10, snap.history_down[-24:], snap.history_up[-24:])

    # ── Loop & Shutdown ─────────────────────────────────────────────────

    def _tick(self) -> None:
        snap = self.monitor.sample()
        self._last_snapshot = snap
        self._render(snap)
        self._after_id = self.root.after(int(self.cfg["refresh_ms"]), self._tick)

    def quit(self) -> None:
        if self._after_id is not None:
            try:
                self.root.after_cancel(self._after_id)
            except Exception:
                pass
        self._save()
        self.monitor.stop()
        try:
            self.root.destroy()
        except Exception:
            pass

    def run(self) -> None:
        self.root.mainloop()
