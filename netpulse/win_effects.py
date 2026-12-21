"""Windows DWM and DPI helpers for native rounded corners and geometry."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import sys


# DWM Window Attributes (Windows 11 / 10)
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWA_BORDER_COLOR = 34
DWMWA_USE_IMMERSIVE_DARK_MODE = 20

DWMWCP_ROUND = 2
DWMWCP_ROUNDSMALL = 3


def enable_dpi_awareness() -> None:
    """Enable sharp Per-Monitor DPI rendering on Windows."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _hex_to_colorref(hex_color: str) -> int:
    """Convert #RRGGBB to Win32 COLORREF (0x00BBGGRR)."""
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return 0x00262020
    r = int(h[0:2], 16)
    g = int(h[2:4], 16)
    b = int(h[4:6], 16)
    return (b << 16) | (g << 8) | r


def apply_window_effects(hwnd: int, border_hex: str | None = None, dark_mode: bool = True) -> None:
    """Apply Windows 11 rounded corners and optional subtle border."""
    if sys.platform != "win32" or not hwnd:
        return
    try:
        dwmapi = ctypes.windll.dwmapi
        # Immersive dark mode (affects DWM shadow / menus on Win10/11)
        dark = ctypes.c_int(1 if dark_mode else 0)
        dwmapi.DwmSetWindowAttribute(
            wintypes.HWND(hwnd),
            DWMWA_USE_IMMERSIVE_DARK_MODE,
            ctypes.byref(dark),
            ctypes.sizeof(dark),
        )
        # Rounded corners on Windows 11
        pref = ctypes.c_int(DWMWCP_ROUND)
        dwmapi.DwmSetWindowAttribute(
            wintypes.HWND(hwnd),
            DWMWA_WINDOW_CORNER_PREFERENCE,
            ctypes.byref(pref),
            ctypes.sizeof(pref),
        )
        if border_hex:
            col = ctypes.c_uint32(_hex_to_colorref(border_hex))
            dwmapi.DwmSetWindowAttribute(
                wintypes.HWND(hwnd),
                DWMWA_BORDER_COLOR,
                ctypes.byref(col),
                ctypes.sizeof(col),
            )
    except Exception:
        pass


def get_work_area() -> tuple[int, int, int, int]:
    """Return usable screen rectangle (left, top, right, bottom) excluding taskbar."""
    if sys.platform == "win32":
        try:
            rect = wintypes.RECT()
            SPI_GETWORKAREA = 0x0030
            if ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0):
                return rect.left, rect.top, rect.right, rect.bottom
        except Exception:
            pass
    return 0, 0, 1920, 1080


def get_top_level_hwnd(tk_widget) -> int:
    """Retrieve the native Win32 HWND for a Tk window."""
    if sys.platform != "win32":
        return 0
    try:
        wid = tk_widget.winfo_id()
        parent = ctypes.windll.user32.GetParent(wintypes.HWND(wid))
        return parent if parent else wid
    except Exception:
        return 0
