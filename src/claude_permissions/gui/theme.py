"""Cross-platform dark theme for the permissions GUI."""

import platform
import tkinter as tk
from tkinter import ttk

# ── Catppuccin-inspired dark palette ────────────────────────────────────

COLORS = {
    "bg": "#1e1e2e",
    "bg_secondary": "#252536",
    "bg_card": "#2a2a3d",
    "bg_hover": "#333348",
    "fg": "#cdd6f4",
    "fg_dim": "#6c7086",
    "fg_bright": "#ffffff",
    "accent": "#89b4fa",
    "accent_hover": "#74c7ec",
    "green": "#a6e3a1",
    "red": "#f38ba8",
    "yellow": "#f9e2af",
    "orange": "#fab387",
    "border": "#45475a",
    "button_bg": "#313244",
    "button_active": "#45475a",
}


def apply_dark_title_bar(window):
    """Apply dark title-bar chrome on Windows (no-op elsewhere)."""
    if platform.system() != "Windows":
        return
    try:
        import ctypes

        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        DWMWA_USE_IMMERSIVE_DARK_MODE = 20
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd,
            DWMWA_USE_IMMERSIVE_DARK_MODE,
            ctypes.byref(ctypes.c_int(1)),
            ctypes.sizeof(ctypes.c_int),
        )
    except Exception:
        pass


def configure_styles():
    """Set up ttk styles used by the scrollbar and other widgets."""
    style = ttk.Style()
    style.configure(
        "Dark.Vertical.TScrollbar",
        background=COLORS["bg_secondary"],
        troughcolor=COLORS["bg"],
        borderwidth=0,
        arrowsize=12,
    )
    return style


def position_window(window, width, height, corner="bottom-right"):
    """Place *window* in the given screen corner."""
    screen_w = window.winfo_screenwidth()
    screen_h = window.winfo_screenheight()

    pad_x, pad_y = 20, 80  # leave room for taskbar / dock

    if corner == "bottom-right":
        x = screen_w - width - pad_x
        y = screen_h - height - pad_y
    elif corner == "top-right":
        x = screen_w - width - pad_x
        y = 40
    elif corner == "bottom-left":
        x = pad_x
        y = screen_h - height - pad_y
    else:  # top-left
        x = pad_x
        y = 40

    window.geometry(f"{width}x{height}+{x}+{y}")
