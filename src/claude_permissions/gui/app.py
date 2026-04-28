"""Main GUI application for Claude Permissions."""

import tkinter as tk
from tkinter import ttk

from ..config import load_config, save_config, clear_active_config
from ..installer import register_hook, unregister_hook, is_hook_registered
from ..patterns import ALLOW_CATEGORIES, BLOCK_PATTERN_LABELS
from .theme import COLORS, apply_dark_title_bar, configure_styles, position_window, make_button

# ── Template presets ────────────────────────────────────────────────────

TEMPLATES = {
    "off": {
        "allow": {k: False for k in ALLOW_CATEGORIES},
        "block": {k: True for k in BLOCK_PATTERN_LABELS},
    },
    "all_safe": {
        "allow": {**{k: True for k in ALLOW_CATEGORIES}, "bash_delete": False},
        "block": {k: True for k in BLOCK_PATTERN_LABELS},
    },
    "all": {
        "allow": {k: True for k in ALLOW_CATEGORIES},
        "block": {k: False for k in BLOCK_PATTERN_LABELS},
    },
}


class PermissionsApp:
    """Tkinter GUI for managing Claude Code hook permissions."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw()  # hide until UI is ready

        # Ensure the hook is registered
        if not is_hook_registered():
            register_hook()

        configure_styles()

        # State
        self.config = load_config()
        self.current_template = self._detect_template()
        self.minimal_mode = self.config.get("minimal_mode", False)
        self.last_active_template = self.config.get("last_active_template", "off")
        self.write_edit_on = self.config.get("write_edit_on", True)
        self.is_on = self.current_template != "off"

        # UI variable dicts (populated by builders)
        self.allow_vars: dict[str, tk.BooleanVar] = {}
        self.block_vars: dict[str, tk.BooleanVar] = {}

        # Track active tab
        self.active_tab = "permissions"
        self._content_area: tk.Frame | None = None
        self._tab_buttons: dict[str, tk.Button] = {}

        if self.minimal_mode:
            self._build_minimal_ui()
        else:
            self._build_full_ui()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.deiconify()

    # ── template helpers ────────────────────────────────────────────────

    def _detect_template(self):
        for name, preset in TEMPLATES.items():
            if all(
                self.config["allow"].get(k) == v for k, v in preset["allow"].items()
            ) and all(
                self.config["block"].get(k) == v for k, v in preset["block"].items()
            ):
                return name
        return "custom"

    def _apply_template(self, name):
        """Apply a named template (off / all_safe / all)."""
        preset = TEMPLATES[name]
        for k, v in preset["allow"].items():
            self.config["allow"][k] = v
            if k in self.allow_vars:
                self.allow_vars[k].set(v)
        for k, v in preset["block"].items():
            self.config["block"][k] = v
            if k in self.block_vars:
                self.block_vars[k].set(v)
        self.current_template = name

        if name == "off":
            self.is_on = False
            clear_active_config()
        else:
            self.is_on = True
            self.last_active_template = name
            self.config["last_active_template"] = name
            self.config["enabled"] = True
            save_config(self.config)

        self._update_display()

    def _apply_template_silent(self, name):
        """Apply a template without touching the UI (used by minimal mode)."""
        if name not in TEMPLATES:
            name = "all_safe"
        preset = TEMPLATES[name]
        for k, v in preset["allow"].items():
            self.config["allow"][k] = v
        for k, v in preset["block"].items():
            self.config["block"][k] = v
        self.current_template = name

    # ── custom save / load ──────────────────────────────────────────────

    def _save_custom(self):
        self.config["saved_custom"] = {
            "allow": dict(self.config["allow"]),
            "block": dict(self.config["block"]),
        }
        save_config(self.config)
        if hasattr(self, "_save_btn"):
            self._save_btn.config(fg=COLORS["green"], text="Saved!")
            self.root.after(
                1500,
                lambda: self._save_btn.config(fg=COLORS["fg_dim"], text="Save"),
            )

    def _load_custom(self):
        saved = self.config.get("saved_custom", {})
        if not saved:
            return
        for k, v in saved.get("allow", {}).items():
            self.config["allow"][k] = v
            if k in self.allow_vars:
                self.allow_vars[k].set(v)
        for k, v in saved.get("block", {}).items():
            self.config["block"][k] = v
            if k in self.block_vars:
                self.block_vars[k].set(v)
        self.current_template = "custom"
        self.last_active_template = "custom"
        self.config["last_active_template"] = "custom"
        self.config["enabled"] = True
        self.is_on = True
        save_config(self.config)
        self._update_display()

    # ── checkbox change handler ─────────────────────────────────────────

    def _on_change(self, *_args):
        for k, var in self.allow_vars.items():
            self.config["allow"][k] = var.get()
        for k, var in self.block_vars.items():
            self.config["block"][k] = var.get()

        self.current_template = self._detect_template()
        if self.current_template != "off":
            self.is_on = True
            self.last_active_template = self.current_template
            self.config["last_active_template"] = self.current_template
            self.config["enabled"] = True
        save_config(self.config)
        self._update_display()

    # ── write/edit toggle (minimal mode) ────────────────────────────────

    def _apply_write_edit_state(self):
        for key in ("write", "edit", "notebook"):
            self.config["allow"][key] = self.write_edit_on

    def _toggle_write_edit(self):
        if not self.is_on:
            return
        self.write_edit_on = not self.write_edit_on
        self._apply_write_edit_state()
        self.config["write_edit_on"] = self.write_edit_on
        save_config(self.config)
        self._update_minimal_display()

    # ── power toggle (minimal mode) ─────────────────────────────────────

    def _toggle_power(self):
        if self.is_on:
            self.is_on = False
            clear_active_config()
        else:
            self.is_on = True
            register_hook()
            self._apply_template_silent(self.last_active_template)
            self._apply_write_edit_state()
            self.config["enabled"] = True
            save_config(self.config)
        self._update_minimal_display()

    # ════════════════════════════════════════════════════════════════════
    #  FULL UI  (tab bar + switchable content area)
    # ════════════════════════════════════════════════════════════════════

    def _build_full_ui(self):
        root = self.root
        root.title("Claude Permissions")
        root.configure(bg=COLORS["bg"])
        root.resizable(False, False)
        root.attributes("-topmost", True)
        position_window(root, 380, 700)
        apply_dark_title_bar(root)

        # ── header row (title + minimize) ───────────────────────────────
        hdr = tk.Frame(root, bg=COLORS["bg"])
        hdr.pack(fill="x", padx=14, pady=(12, 0))

        tk.Label(
            hdr,
            text="Claude Permissions",
            font=("Helvetica", 15, "bold"),
            fg=COLORS["fg_bright"],
            bg=COLORS["bg"],
        ).pack(side="left")

        make_button(
            hdr, "_",
            fg=COLORS["fg_dim"], bg=COLORS["bg"],
            font=("Helvetica", 11),
            command=self._minimize_ui,
            highlightthickness=0,
            padx=4, pady=2,
        ).pack(side="right")

        # ── tab bar ─────────────────────────────────────────────────────
        tab_bar = tk.Frame(root, bg=COLORS["bg"])
        tab_bar.pack(fill="x", padx=14, pady=(8, 0))

        self._tab_buttons = {}
        for label, tab_id in [
            ("Permissions", "permissions"),
            ("Custom Cmds", "custom_cmds"),
            ("Rules", "rules"),
        ]:
            btn = make_button(
                tab_bar, label,
                font=("Helvetica", 10, "bold"),
                command=lambda t=tab_id: self._switch_tab(t),
                padx=10, pady=4,
            )
            btn.pack(side="left", padx=(0, 3))
            self._tab_buttons[tab_id] = btn

        # tab underline
        tk.Frame(root, bg=COLORS["border"], height=2).pack(fill="x", padx=14, pady=(4, 0))

        # ── content area (swapped by tab switch) ────────────────────────
        self._content_area = tk.Frame(root, bg=COLORS["bg"])
        self._content_area.pack(fill="both", expand=True)

        self._switch_tab(self.active_tab)

    # ── tab switching ───────────────────────────────────────────────────

    def _switch_tab(self, tab_id: str):
        self.active_tab = tab_id

        # Highlight active tab
        for tid, btn in self._tab_buttons.items():
            if tid == tab_id:
                btn.config(bg=COLORS["accent"], fg=COLORS["bg"],
                           highlightbackground=COLORS["accent"])
            else:
                btn.config(bg=COLORS["button_bg"], fg=COLORS["fg"],
                           highlightbackground=COLORS["button_border"])

        # Clear content area
        for widget in self._content_area.winfo_children():
            widget.destroy()
        self.allow_vars.clear()
        self.block_vars.clear()

        if tab_id == "permissions":
            self._build_permissions_content(self._content_area)
        elif tab_id == "custom_cmds":
            self._build_custom_cmds_content(self._content_area)
        elif tab_id == "rules":
            self._build_rules_content(self._content_area)

    # ── permissions tab content ─────────────────────────────────────────

    def _build_permissions_content(self, parent: tk.Frame):
        # Scrollable area
        canvas = tk.Canvas(parent, bg=COLORS["bg"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(
            parent, orient="vertical", command=canvas.yview,
            style="Dark.Vertical.TScrollbar",
        )
        scroll_frame = tk.Frame(canvas, bg=COLORS["bg"])
        scroll_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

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

        frame = scroll_frame

        # Status label
        self._status_label = tk.Label(
            frame,
            text="",
            font=("Helvetica", 11),
            fg=COLORS["fg"],
            bg=COLORS["bg"],
            anchor="w",
        )
        self._status_label.pack(fill="x", padx=14, pady=(10, 6))

        # Template buttons
        btn_row = tk.Frame(frame, bg=COLORS["bg"])
        btn_row.pack(fill="x", padx=12, pady=(0, 4))

        self._tpl_buttons = {}
        for label, tpl in [("OFF", "off"), ("ALL*", "all_safe"), ("ALL", "all")]:
            b = make_button(
                btn_row, label,
                font=("Helvetica", 10, "bold"),
                width=5,
                command=lambda t=tpl: self._apply_template(t),
            )
            b.pack(side="left", padx=2)
            self._tpl_buttons[tpl] = b

        custom_btn = make_button(
            btn_row, "CUSTOM",
            font=("Helvetica", 10, "bold"),
            width=7,
            command=self._load_custom,
        )
        custom_btn.pack(side="left", padx=2)
        self._tpl_buttons["custom"] = custom_btn

        self._save_btn = make_button(
            btn_row, "Save",
            fg=COLORS["fg_dim"], bg=COLORS["bg"],
            font=("Helvetica", 9),
            command=self._save_custom,
            highlightthickness=0,
            padx=4, pady=2,
        )
        self._save_btn.pack(side="right", padx=4)

        # Legend
        tk.Label(
            frame,
            text="ALL* = everything allowed, destructive patterns blocked",
            font=("Helvetica", 9),
            fg=COLORS["fg_dim"],
            bg=COLORS["bg"],
        ).pack(padx=14, anchor="w")

        # Sections
        self._build_section(
            frame, "Allow Categories", ALLOW_CATEGORIES, self.allow_vars, "allow",
        )
        self._build_section(
            frame,
            "Block Patterns (deny even when allowed above)",
            BLOCK_PATTERN_LABELS,
            self.block_vars,
            "block",
            small=True,
        )

        # Footer info
        self._info_label = tk.Label(
            frame,
            text="",
            font=("Helvetica", 9),
            fg=COLORS["fg_dim"],
            bg=COLORS["bg"],
            wraplength=340,
            justify="left",
        )
        self._info_label.pack(fill="x", padx=14, pady=(4, 12))

        self._update_display()

    # ── custom commands tab content ──────────────────────────────────────

    def _build_custom_cmds_content(self, parent: tk.Frame):
        from .custom_cmds_view import CustomCmdsView
        CustomCmdsView(parent, self)

    # ── rules tab content ───────────────────────────────────────────────

    def _build_rules_content(self, parent: tk.Frame):
        from .rules_view import RulesView
        RulesView(parent, self)

    # ── section builder ─────────────────────────────────────────────────

    def _build_section(self, parent, title, items, var_dict, config_key, small=False):
        font_size = 9 if small else 10

        tk.Label(
            parent,
            text=title,
            font=("Helvetica", 11, "bold"),
            fg=COLORS["accent"],
            bg=COLORS["bg"],
            anchor="w",
        ).pack(fill="x", padx=14, pady=(12, 4))

        card = tk.Frame(
            parent, bg=COLORS["bg_card"],
            highlightbackground=COLORS["border"], highlightthickness=1,
        )
        card.pack(fill="x", padx=12, pady=(0, 4))

        for key, label in items.items():
            var = tk.BooleanVar(value=self.config[config_key].get(key, False))
            var_dict[key] = var

            cb = tk.Checkbutton(
                card,
                text=label,
                variable=var,
                font=("Helvetica", font_size),
                fg=COLORS["fg"],
                bg=COLORS["bg_card"],
                selectcolor=COLORS["bg_secondary"],
                activebackground=COLORS["bg_card"],
                activeforeground=COLORS["fg_bright"],
                bd=0,
                highlightthickness=0,
                anchor="w",
                command=self._on_change,
            )
            cb.pack(fill="x", padx=10, pady=2)

    # ── display update ──────────────────────────────────────────────────

    def _update_display(self):
        if not hasattr(self, "_tpl_buttons"):
            return

        # Highlight active template button
        for name, btn in self._tpl_buttons.items():
            if name == self.current_template:
                btn.config(bg=COLORS["accent"], fg=COLORS["bg"],
                           highlightbackground=COLORS["accent"])
            else:
                btn.config(bg=COLORS["button_bg"], fg=COLORS["fg"],
                           highlightbackground=COLORS["button_border"])

        # Counts
        allowed = sum(1 for v in self.config["allow"].values() if v)
        blocked = sum(1 for v in self.config["block"].values() if v)

        # Status text
        tpl = self.current_template
        if tpl == "off":
            status = "OFF — all tools require approval"
        elif tpl == "all_safe":
            status = f"ALL* — {blocked} destructive pattern{'s' if blocked != 1 else ''} blocked"
        elif tpl == "all":
            status = "ALL — everything auto-approved (no safety net!)"
        elif tpl == "custom":
            status = f"CUSTOM — {allowed} allowed, {blocked} blocked"
        else:
            status = ""
        self._status_label.config(text=status)

        # Window title
        self.root.title(f"Claude: {tpl.upper()}")

        # Info text
        custom_safe_count = len(self.config.get("custom_safe_prefixes", []))
        custom_block_count = len(self.config.get("custom_block_patterns", []))
        custom_info = ""
        if custom_safe_count or custom_block_count:
            parts = []
            if custom_safe_count:
                parts.append(f"{custom_safe_count} custom safe cmd{'s' if custom_safe_count != 1 else ''}")
            if custom_block_count:
                parts.append(f"{custom_block_count} custom block pattern{'s' if custom_block_count != 1 else ''}")
            custom_info = " + " + ", ".join(parts)

        if tpl == "all":
            self._info_label.config(
                text="Warning: ALL destructive commands are allowed!" + custom_info,
                fg=COLORS["red"],
            )
        elif blocked > 0:
            self._info_label.config(
                text=f"{blocked} destructive pattern{'s' if blocked != 1 else ''} will be auto-denied" + custom_info,
                fg=COLORS["green"],
            )
        else:
            self._info_label.config(
                text="No destructive patterns blocked" + custom_info,
                fg=COLORS["yellow"],
            )

    # ════════════════════════════════════════════════════════════════════
    #  MINIMAL UI
    # ════════════════════════════════════════════════════════════════════

    def _build_minimal_ui(self):
        root = self.root
        root.title("Claude")
        root.configure(bg=COLORS["bg"])
        root.resizable(False, False)
        root.attributes("-topmost", True)
        position_window(root, 250, 50)
        apply_dark_title_bar(root)

        bar = tk.Frame(root, bg=COLORS["bg"])
        bar.pack(fill="both", expand=True, padx=4, pady=4)

        # expand button
        make_button(
            bar, "...",
            font=("Helvetica", 10, "bold"),
            fg=COLORS["fg_dim"],
            width=3,
            command=self._expand_ui,
            padx=4, pady=2,
        ).pack(side="left", padx=(0, 2))

        # write/edit toggle
        self._we_btn = make_button(
            bar, "W",
            font=("Helvetica", 10, "bold"),
            width=3,
            command=self._toggle_write_edit,
            padx=4, pady=2,
        )
        self._we_btn.pack(side="left", padx=(0, 4))

        # separator
        tk.Frame(bar, bg=COLORS["border"], width=2).pack(
            side="left", fill="y", padx=4, pady=4,
        )

        # power / mode button
        self._power_btn = make_button(
            bar, "",
            font=("Helvetica", 11, "bold"),
            command=self._toggle_power,
            padx=6, pady=2,
        )
        self._power_btn.pack(side="left", fill="x", expand=True, padx=(4, 0))

        self._update_minimal_display()

    def _update_minimal_display(self):
        if not hasattr(self, "_power_btn"):
            return

        if self.is_on:
            tpl = self.current_template
            label = {"all_safe": "ALL*", "all": "ALL", "custom": "CUSTOM"}.get(
                tpl, tpl.upper(),
            )
            self._power_btn.config(
                text=label,
                fg=COLORS["bg"],
                bg=COLORS["green"],
                activebackground=COLORS["accent"],
            )
            if self.write_edit_on:
                self._we_btn.config(
                    fg=COLORS["bg"],
                    bg=COLORS["accent"],
                    activebackground=COLORS["accent_hover"],
                    state="normal",
                )
                title_prefix = "W/E"
            else:
                self._we_btn.config(
                    fg=COLORS["fg_dim"],
                    bg=COLORS["button_bg"],
                    activebackground=COLORS["button_active"],
                    state="normal",
                )
                title_prefix = "R/O"
            self.root.title(f"Claude: {title_prefix}|{label}")
        else:
            self._power_btn.config(
                text="OFF",
                fg=COLORS["fg_dim"],
                bg=COLORS["button_bg"],
                activebackground=COLORS["button_active"],
            )
            self._we_btn.config(
                fg=COLORS["fg_dim"],
                bg=COLORS["button_bg"],
                activebackground=COLORS["button_active"],
                state="disabled",
            )
            self.root.title("Claude: OFF")

    # ── view switching ──────────────────────────────────────────────────

    def _minimize_ui(self):
        self.minimal_mode = True
        self.config["minimal_mode"] = True

        if self.current_template != "off":
            self.last_active_template = self.current_template
            self.config["last_active_template"] = self.current_template

        self.write_edit_on = (
            self.config["allow"].get("write", False)
            and self.config["allow"].get("edit", False)
        )
        self.config["write_edit_on"] = self.write_edit_on
        save_config(self.config)

        for widget in self.root.winfo_children():
            widget.destroy()
        self.allow_vars.clear()
        self.block_vars.clear()
        self._tab_buttons.clear()
        self._build_minimal_ui()

    def _expand_ui(self):
        self.minimal_mode = False
        self.config["minimal_mode"] = False
        self._apply_write_edit_state()
        save_config(self.config)

        for widget in self.root.winfo_children():
            widget.destroy()
        self._build_full_ui()

    # ── close handler ───────────────────────────────────────────────────

    def _on_close(self):
        """Save preferences and exit.  Hook stays registered."""
        self.config["minimal_mode"] = self.minimal_mode
        self.config["last_active_template"] = self.last_active_template
        self.config["write_edit_on"] = self.write_edit_on
        save_config(self.config)
        self.root.destroy()

    # ── main loop ───────────────────────────────────────────────────────

    def run(self):
        self.root.mainloop()


def main():
    app = PermissionsApp()
    app.run()
