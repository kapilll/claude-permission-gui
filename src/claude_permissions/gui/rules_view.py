"""Rules management panel for the GUI."""

import tkinter as tk
from tkinter import scrolledtext

from ..rules import Rule
from ..rules.builtin_rules import get_builtin_rules
from ..rules.engine import (
    get_active_rule_ids,
    get_claude_md_path,
    enable_rule,
    disable_rule,
    read_claude_md,
    parse_managed_sections,
)
from .theme import COLORS


class RulesView:
    """Builds the Rules tab content inside a parent frame."""

    def __init__(self, parent: tk.Frame, app):
        self.app = app
        self.parent = parent
        self.scope = "global"
        self.rule_vars: dict[str, tk.BooleanVar] = {}
        self._build()

    # ── build ───────────────────────────────────────────────────────────

    def _build(self):
        frame = self.parent

        # scope selector
        scope_row = tk.Frame(frame, bg=COLORS["bg"])
        scope_row.pack(fill="x", padx=12, pady=(12, 4))

        tk.Label(
            scope_row,
            text="Scope:",
            font=("Helvetica", 10),
            fg=COLORS["fg_dim"],
            bg=COLORS["bg"],
        ).pack(side="left", padx=(0, 6))

        self._scope_buttons = {}
        for label, scope in [("Global", "global"), ("Project", "project")]:
            btn = tk.Button(
                scope_row,
                text=label,
                font=("Helvetica", 10, "bold"),
                width=8,
                bd=0,
                cursor="hand2",
                command=lambda s=scope: self._switch_scope(s),
            )
            btn.pack(side="left", padx=2)
            self._scope_buttons[scope] = btn

        # path display
        self._path_label = tk.Label(
            frame,
            text="",
            font=("Helvetica", 8),
            fg=COLORS["fg_dim"],
            bg=COLORS["bg"],
            anchor="w",
        )
        self._path_label.pack(fill="x", padx=14, pady=(0, 8))

        # scrollable rules list
        canvas = tk.Canvas(frame, bg=COLORS["bg"], highlightthickness=0)
        scrollbar = tk.Scrollbar(
            frame, orient="vertical", command=canvas.yview,
            bg=COLORS["bg_secondary"], troughcolor=COLORS["bg"],
        )
        self._rules_frame = tk.Frame(canvas, bg=COLORS["bg"])
        self._rules_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.create_window((0, 0), window=self._rules_frame, anchor="nw")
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

        self._refresh()

    # ── scope switching ─────────────────────────────────────────────────

    def _switch_scope(self, scope: str):
        self.scope = scope
        self._refresh()

    # ── refresh ─────────────────────────────────────────────────────────

    def _refresh(self):
        # Update scope button highlights
        for s, btn in self._scope_buttons.items():
            if s == self.scope:
                btn.config(bg=COLORS["accent"], fg=COLORS["bg"])
            else:
                btn.config(bg=COLORS["button_bg"], fg=COLORS["fg"])

        md_path = get_claude_md_path(self.scope)
        self._path_label.config(text=md_path)

        active_ids = get_active_rule_ids(md_path)

        # Clear existing rule widgets
        for widget in self._rules_frame.winfo_children():
            widget.destroy()
        self.rule_vars.clear()

        # Group rules by category
        rules = get_builtin_rules()
        scope_rules = [
            r for r in rules if r.scope == self.scope or r.scope == "both"
        ]

        categories: dict[str, list[Rule]] = {}
        for rule in scope_rules:
            categories.setdefault(rule.category, []).append(rule)

        category_labels = {
            "security": "Security",
            "workflow": "Workflow",
            "code-style": "Code Style",
            "quality": "Quality",
        }

        for cat_id, cat_rules in categories.items():
            cat_label = category_labels.get(cat_id, cat_id.title())

            tk.Label(
                self._rules_frame,
                text=cat_label,
                font=("Helvetica", 11, "bold"),
                fg=COLORS["accent"],
                bg=COLORS["bg"],
                anchor="w",
            ).pack(fill="x", padx=14, pady=(10, 4))

            card = tk.Frame(
                self._rules_frame,
                bg=COLORS["bg_card"],
                highlightbackground=COLORS["border"],
                highlightthickness=1,
            )
            card.pack(fill="x", padx=12, pady=(0, 4))

            for rule in cat_rules:
                self._build_rule_row(card, rule, rule.id in active_ids)

    # ── rule row ────────────────────────────────────────────────────────

    def _build_rule_row(self, parent: tk.Frame, rule: Rule, is_active: bool):
        row = tk.Frame(parent, bg=COLORS["bg_card"])
        row.pack(fill="x", padx=4, pady=2)

        var = tk.BooleanVar(value=is_active)
        self.rule_vars[rule.id] = var

        cb = tk.Checkbutton(
            row,
            text=rule.title,
            variable=var,
            font=("Helvetica", 10, "bold"),
            fg=COLORS["fg"],
            bg=COLORS["bg_card"],
            selectcolor=COLORS["bg_secondary"],
            activebackground=COLORS["bg_card"],
            activeforeground=COLORS["fg_bright"],
            bd=0,
            highlightthickness=0,
            anchor="w",
            command=lambda r=rule: self._on_toggle(r),
        )
        cb.pack(side="left", fill="x", expand=True)

        # preview button
        tk.Button(
            row,
            text="?",
            font=("Helvetica", 9, "bold"),
            fg=COLORS["fg_dim"],
            bg=COLORS["bg_card"],
            bd=0,
            activebackground=COLORS["bg_hover"],
            activeforeground=COLORS["accent"],
            cursor="hand2",
            command=lambda r=rule: self._preview_rule(r),
        ).pack(side="right", padx=(0, 4))

        # description
        tk.Label(
            parent,
            text=f"  {rule.description}",
            font=("Helvetica", 9),
            fg=COLORS["fg_dim"],
            bg=COLORS["bg_card"],
            anchor="w",
        ).pack(fill="x", padx=8, pady=(0, 4))

    # ── toggle handler ──────────────────────────────────────────────────

    def _on_toggle(self, rule: Rule):
        md_path = get_claude_md_path(self.scope)
        var = self.rule_vars[rule.id]

        if var.get():
            enable_rule(md_path, rule.id, rule.content)
        else:
            disable_rule(md_path, rule.id)

    # ── preview popup ───────────────────────────────────────────────────

    def _preview_rule(self, rule: Rule):
        popup = tk.Toplevel(self.parent)
        popup.title(f"Rule: {rule.title}")
        popup.configure(bg=COLORS["bg"])
        popup.geometry("500x420")
        popup.attributes("-topmost", True)
        popup.resizable(True, True)

        # Header
        tk.Label(
            popup,
            text=rule.title,
            font=("Helvetica", 13, "bold"),
            fg=COLORS["fg_bright"],
            bg=COLORS["bg"],
        ).pack(padx=12, pady=(12, 2), anchor="w")

        tk.Label(
            popup,
            text=f"Scope: {rule.scope}  |  Category: {rule.category}",
            font=("Helvetica", 9),
            fg=COLORS["fg_dim"],
            bg=COLORS["bg"],
        ).pack(padx=12, pady=(0, 8), anchor="w")

        # Content - check if there's a live version in the file
        md_path = get_claude_md_path(self.scope)
        content = read_claude_md(md_path)
        sections = parse_managed_sections(content)
        display_content = sections.get(rule.id, rule.content)

        text = scrolledtext.ScrolledText(
            popup,
            font=("Courier", 11),
            fg=COLORS["fg"],
            bg=COLORS["bg_card"],
            insertbackground=COLORS["fg"],
            selectbackground=COLORS["accent"],
            wrap="word",
            bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["border"],
        )
        text.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        text.insert("1.0", display_content)

        # Bottom buttons
        btn_row = tk.Frame(popup, bg=COLORS["bg"])
        btn_row.pack(fill="x", padx=12, pady=(0, 12))

        def _save_edits():
            edited = text.get("1.0", "end-1c")
            md_path_save = get_claude_md_path(self.scope)
            enable_rule(md_path_save, rule.id, edited)
            # Make sure checkbox is checked
            if rule.id in self.rule_vars:
                self.rule_vars[rule.id].set(True)
            save_btn.config(text="Saved!", fg=COLORS["green"])
            popup.after(1500, lambda: save_btn.config(text="Save edits", fg=COLORS["fg"]))

        save_btn = tk.Button(
            btn_row,
            text="Save edits",
            font=("Helvetica", 10, "bold"),
            fg=COLORS["fg"],
            bg=COLORS["accent"],
            bd=0,
            cursor="hand2",
            activebackground=COLORS["accent_hover"],
            command=_save_edits,
        )
        save_btn.pack(side="right", padx=4)

        tk.Button(
            btn_row,
            text="Close",
            font=("Helvetica", 10),
            fg=COLORS["fg_dim"],
            bg=COLORS["button_bg"],
            bd=0,
            cursor="hand2",
            activebackground=COLORS["button_active"],
            command=popup.destroy,
        ).pack(side="right", padx=4)
