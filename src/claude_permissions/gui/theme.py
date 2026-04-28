"""Cross-platform dark theme for the permissions GUI."""

import platform
import tkinter as tk
from tkinter import ttk

# ── Dark palette (high-contrast for macOS + Windows) ──────────────────────

COLORS = {
    "bg": "#1a1b26",
    "bg_secondary": "#24283b",
    "bg_card": "#292e42",
    "bg_hover": "#3b4261",
    "fg": "#c0caf5",
    "fg_dim": "#9aa5ce",
    "fg_bright": "#ffffff",
    "accent": "#7aa2f7",
    "accent_hover": "#89b4fa",
    "green": "#9ece6a",
    "red": "#f7768e",
    "yellow": "#e0af68",
    "orange": "#ff9e64",
    "border": "#565f89",
    "button_bg": "#3b4261",
    "button_active": "#565f89",
    "button_border": "#565f89",
}

# ── Button style kwargs ──────────────────────────────────────────────────

BTN_STYLE = {
    "relief": "flat",
    "bd": 0,
    "padx": 10,
    "pady": 5,
    "cursor": "hand2",
    "highlightthickness": 1,
}


def make_button(parent, text, *, fg=None, bg=None, font=None,
                command=None, width=None, **extra):
    """Create a consistently styled button."""
    kw = {
        **BTN_STYLE,
        "text": text,
        "fg": fg or COLORS["fg"],
        "bg": bg or COLORS["button_bg"],
        "activebackground": extra.pop("activebackground", COLORS["button_active"]),
        "activeforeground": extra.pop("activeforeground", COLORS["fg_bright"]),
        "highlightbackground": COLORS["button_border"],
        "font": font or ("Helvetica", 10, "bold"),
    }
    if command:
        kw["command"] = command
    if width is not None:
        kw["width"] = width
    kw.update(extra)
    return tk.Button(parent, **kw)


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
