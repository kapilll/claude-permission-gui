"""Custom commands management panel for the GUI."""

import re
import tkinter as tk
from tkinter import ttk

from ..config import save_config
from .theme import COLORS, make_button


class CustomCmdsView:
    """Builds the Custom Commands tab for adding/removing safe prefixes and block patterns."""

    def __init__(self, parent: tk.Frame, app):
        self.app = app
        self.parent = parent
        self._build()

    def _build(self):
        # Scrollable area
        canvas = tk.Canvas(self.parent, bg=COLORS["bg"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(
            self.parent, orient="vertical", command=canvas.yview,
            style="Dark.Vertical.TScrollbar",
        )
        self._scroll_frame = tk.Frame(canvas, bg=COLORS["bg"])
        self._scroll_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.create_window((0, 0), window=self._scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self._canvas = canvas

        def _on_mousewheel(event):
            if event.num == 4:
                canvas.yview_scroll(-1, "units")
            elif event.num == 5:
                canvas.yview_scroll(1, "units")
            else:
                canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        canvas.bind_all("<Button-4>", _on_mousewheel)
        canvas.bind_all("<Button-5>", _on_mousewheel)

        self._rebuild_lists()

    def _rebuild_lists(self):
        """Rebuild the safe prefixes and block patterns lists."""
        for widget in self._scroll_frame.winfo_children():
            widget.destroy()

        frame = self._scroll_frame

        # ── Safe Command Prefixes ──────────────────────────────────────
        tk.Label(
            frame,
            text="Custom Safe Commands",
            font=("Helvetica", 11, "bold"),
            fg=COLORS["accent"],
            bg=COLORS["bg"],
            anchor="w",
        ).pack(fill="x", padx=14, pady=(12, 2))

        tk.Label(
            frame,
            text="Commands that auto-approve when 'Bash (safe)' is ON",
            font=("Helvetica", 9),
            fg=COLORS["fg_dim"],
            bg=COLORS["bg"],
            anchor="w",
        ).pack(fill="x", padx=14, pady=(0, 6))

        # Add input row
        add_safe_row = tk.Frame(frame, bg=COLORS["bg"])
        add_safe_row.pack(fill="x", padx=12, pady=(0, 4))

        self._safe_entry = tk.Entry(
            add_safe_row,
            font=("Courier", 11),
            fg=COLORS["fg"],
            bg=COLORS["bg_card"],
            insertbackground=COLORS["fg"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            highlightcolor=COLORS["accent"],
        )
        self._safe_entry.pack(side="left", fill="x", expand=True, padx=(0, 6), ipady=4)
        self._safe_entry.insert(0, "e.g. mytool")
        self._safe_entry.bind("<FocusIn>", lambda e: self._clear_placeholder(self._safe_entry, "e.g. mytool"))
        self._safe_entry.bind("<Return>", lambda e: self._add_safe_prefix())
        self._safe_entry.config(fg=COLORS["fg_dim"])

        make_button(
            add_safe_row, "+ Add",
            fg=COLORS["bg"], bg=COLORS["green"],
            font=("Helvetica", 10, "bold"),
            command=self._add_safe_prefix,
            activebackground=COLORS["accent"],
            padx=8, pady=3,
        ).pack(side="right")

        # List of current safe prefixes
        safe_prefixes = self.app.config.get("custom_safe_prefixes", [])
        if safe_prefixes:
            safe_card = tk.Frame(
                frame, bg=COLORS["bg_card"],
                highlightbackground=COLORS["border"], highlightthickness=1,
            )
            safe_card.pack(fill="x", padx=12, pady=(0, 4))

            for i, prefix in enumerate(safe_prefixes):
                self._build_item_row(safe_card, prefix, "safe", i)
        else:
            tk.Label(
                frame,
                text="No custom safe commands added yet",
                font=("Helvetica", 9),
                fg=COLORS["fg_dim"],
                bg=COLORS["bg"],
            ).pack(padx=14, pady=(0, 4), anchor="w")

        # ── Custom Block Patterns ──────────────────────────────────────
        tk.Frame(frame, bg=COLORS["border"], height=1).pack(fill="x", padx=14, pady=(12, 0))

        tk.Label(
            frame,
            text="Custom Block Patterns",
            font=("Helvetica", 11, "bold"),
            fg=COLORS["red"],
            bg=COLORS["bg"],
            anchor="w",
        ).pack(fill="x", padx=14, pady=(12, 2))

        tk.Label(
            frame,
            text="Regex patterns that always DENY (even when everything is allowed)",
            font=("Helvetica", 9),
            fg=COLORS["fg_dim"],
            bg=COLORS["bg"],
            anchor="w",
        ).pack(fill="x", padx=14, pady=(0, 6))

        # Add input rows
        add_block_frame = tk.Frame(frame, bg=COLORS["bg"])
        add_block_frame.pack(fill="x", padx=12, pady=(0, 2))

        tk.Label(
            add_block_frame,
            text="Label:",
            font=("Helvetica", 9),
            fg=COLORS["fg_dim"],
            bg=COLORS["bg"],
        ).pack(side="left")

        self._block_label_entry = tk.Entry(
            add_block_frame,
            font=("Courier", 11),
            fg=COLORS["fg"],
            bg=COLORS["bg_card"],
            insertbackground=COLORS["fg"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            highlightcolor=COLORS["accent"],
            width=14,
        )
        self._block_label_entry.pack(side="left", padx=(4, 8), ipady=4)
        self._block_label_entry.insert(0, "e.g. drop-db")
        self._block_label_entry.bind("<FocusIn>", lambda e: self._clear_placeholder(self._block_label_entry, "e.g. drop-db"))
        self._block_label_entry.config(fg=COLORS["fg_dim"])

        tk.Label(
            add_block_frame,
            text="Regex:",
            font=("Helvetica", 9),
            fg=COLORS["fg_dim"],
            bg=COLORS["bg"],
        ).pack(side="left")

        self._block_regex_entry = tk.Entry(
            add_block_frame,
            font=("Courier", 11),
            fg=COLORS["fg"],
            bg=COLORS["bg_card"],
            insertbackground=COLORS["fg"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            highlightcolor=COLORS["accent"],
        )
        self._block_regex_entry.pack(side="left", fill="x", expand=True, padx=(4, 0), ipady=4)
        self._block_regex_entry.insert(0, r"e.g. DROP\s+TABLE")
        self._block_regex_entry.bind("<FocusIn>", lambda e: self._clear_placeholder(self._block_regex_entry, r"e.g. DROP\s+TABLE"))
        self._block_regex_entry.bind("<Return>", lambda e: self._add_block_pattern())
        self._block_regex_entry.config(fg=COLORS["fg_dim"])

        add_block_btn_row = tk.Frame(frame, bg=COLORS["bg"])
        add_block_btn_row.pack(fill="x", padx=12, pady=(4, 4))

        self._block_error_label = tk.Label(
            add_block_btn_row,
            text="",
            font=("Helvetica", 9),
            fg=COLORS["red"],
            bg=COLORS["bg"],
            anchor="w",
        )
        self._block_error_label.pack(side="left", fill="x", expand=True)

        make_button(
            add_block_btn_row, "+ Add Block",
            fg=COLORS["bg"], bg=COLORS["red"],
            font=("Helvetica", 10, "bold"),
            command=self._add_block_pattern,
            activebackground=COLORS["orange"],
            padx=8, pady=3,
        ).pack(side="right")

        # List of current block patterns
        block_patterns = self.app.config.get("custom_block_patterns", [])
        if block_patterns:
            block_card = tk.Frame(
                frame, bg=COLORS["bg_card"],
                highlightbackground=COLORS["border"], highlightthickness=1,
            )
            block_card.pack(fill="x", padx=12, pady=(0, 4))

            for i, entry in enumerate(block_patterns):
                self._build_block_row(block_card, entry, i)
        else:
            tk.Label(
                frame,
                text="No custom block patterns added yet",
                font=("Helvetica", 9),
                fg=COLORS["fg_dim"],
                bg=COLORS["bg"],
            ).pack(padx=14, pady=(0, 4), anchor="w")

        # Bottom padding
        tk.Frame(frame, bg=COLORS["bg"], height=12).pack()

    def _clear_placeholder(self, entry, placeholder):
        if entry.get() == placeholder:
            entry.delete(0, "end")
            entry.config(fg=COLORS["fg"])

    def _build_item_row(self, parent, text, kind, index):
        """Build a row for a safe prefix item with a remove button."""
        row = tk.Frame(parent, bg=COLORS["bg_card"])
        row.pack(fill="x", padx=6, pady=2)

        tk.Label(
            row,
            text=f"  {text}",
            font=("Courier", 10),
            fg=COLORS["fg"],
            bg=COLORS["bg_card"],
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        make_button(
            row, "x",
            fg=COLORS["red"], bg=COLORS["bg_card"],
            font=("Helvetica", 9, "bold"),
            command=lambda: self._remove_safe_prefix(index),
            highlightthickness=0,
            padx=4, pady=1,
        ).pack(side="right", padx=(0, 4))

    def _build_block_row(self, parent, entry, index):
        """Build a row for a block pattern item with label + regex + remove."""
        row = tk.Frame(parent, bg=COLORS["bg_card"])
        row.pack(fill="x", padx=6, pady=3)

        tk.Label(
            row,
            text=f"  {entry['label']}",
            font=("Helvetica", 10, "bold"),
            fg=COLORS["red"],
            bg=COLORS["bg_card"],
            anchor="w",
        ).pack(side="left")

        tk.Label(
            row,
            text=f"  /{entry['regex']}/",
            font=("Courier", 9),
            fg=COLORS["fg_dim"],
            bg=COLORS["bg_card"],
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        make_button(
            row, "x",
            fg=COLORS["red"], bg=COLORS["bg_card"],
            font=("Helvetica", 9, "bold"),
            command=lambda: self._remove_block_pattern(index),
            highlightthickness=0,
            padx=4, pady=1,
        ).pack(side="right", padx=(0, 4))

    # ── add / remove handlers ────────────────────────────────────────────

    def _add_safe_prefix(self):
        value = self._safe_entry.get().strip()
        if not value or value == "e.g. mytool":
            return
        prefixes = self.app.config.get("custom_safe_prefixes", [])
        if value not in prefixes:
            prefixes.append(value)
            self.app.config["custom_safe_prefixes"] = prefixes
            save_config(self.app.config)
        self._rebuild_lists()

    def _remove_safe_prefix(self, index):
        prefixes = self.app.config.get("custom_safe_prefixes", [])
        if 0 <= index < len(prefixes):
            prefixes.pop(index)
            self.app.config["custom_safe_prefixes"] = prefixes
            save_config(self.app.config)
        self._rebuild_lists()

    def _add_block_pattern(self):
        label = self._block_label_entry.get().strip()
        regex = self._block_regex_entry.get().strip()

        if not label or label == "e.g. drop-db":
            self._block_error_label.config(text="Label is required")
            return
        if not regex or regex == r"e.g. DROP\s+TABLE":
            self._block_error_label.config(text="Regex is required")
            return

        # Validate regex
        try:
            re.compile(regex)
        except re.error as e:
            self._block_error_label.config(text=f"Invalid regex: {e}")
            return

        patterns = self.app.config.get("custom_block_patterns", [])
        # Check for duplicate label
        if any(p["label"] == label for p in patterns):
            self._block_error_label.config(text=f"Label '{label}' already exists")
            return

        patterns.append({"label": label, "regex": regex})
        self.app.config["custom_block_patterns"] = patterns
        save_config(self.app.config)
        self._rebuild_lists()

    def _remove_block_pattern(self, index):
        patterns = self.app.config.get("custom_block_patterns", [])
        if 0 <= index < len(patterns):
            patterns.pop(index)
            self.app.config["custom_block_patterns"] = patterns
            save_config(self.app.config)
        self._rebuild_lists()
