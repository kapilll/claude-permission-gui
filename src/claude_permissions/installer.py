"""Hook registration and CLI entry-points for install / uninstall."""

import json
import os
import sys


def get_python_path():
    """Return the *console* Python executable (avoids pythonw.exe on Windows)."""
    exe = sys.executable
    if exe.lower().endswith("pythonw.exe"):
        exe = exe[: -len("pythonw.exe")] + "python.exe"
    return exe


def to_hook_path(path):
    """Normalise to forward slashes (Git-Bash on Windows needs this)."""
    return os.path.abspath(path).replace("\\", "/")


def get_settings_path():
    """Return ``~/.claude/settings.json``."""
    return os.path.join(os.path.expanduser("~"), ".claude", "settings.json")


def build_hook_command():
    """Build the shell command that Claude Code will execute as a hook."""
    python_exe = to_hook_path(get_python_path())
    return f'"{python_exe}" -m claude_permissions.hook'


# ── Settings helpers ────────────────────────────────────────────────────


def load_settings():
    path = get_settings_path()
    try:
        with open(path, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_settings(settings):
    path = get_settings_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(settings, f, indent=2)


def _is_our_hook(command_str):
    return (
        "claude_permissions" in command_str
        or "claude-permissions" in command_str
        or "auto-yes" in command_str
    )


# ── Public API ──────────────────────────────────────────────────────────


def is_hook_registered():
    """Return True if our hook already exists in the Claude settings."""
    settings = load_settings()
    for entry in settings.get("hooks", {}).get("PreToolUse", []):
        for hook in entry.get("hooks", []):
            if _is_our_hook(hook.get("command", "")):
                return True
    return False


def register_hook():
    """Add (or replace) the permissions hook in ``~/.claude/settings.json``."""
    settings = load_settings()
    settings.setdefault("hooks", {}).setdefault("PreToolUse", [])

    hook_command = build_hook_command()
    hook_entry = {
        "matcher": "*",
        "hooks": [{"type": "command", "command": hook_command}],
    }

    # Remove any previous entries that belong to us
    settings["hooks"]["PreToolUse"] = [
        entry
        for entry in settings["hooks"]["PreToolUse"]
        if not any(_is_our_hook(h.get("command", "")) for h in entry.get("hooks", []))
    ]
    settings["hooks"]["PreToolUse"].append(hook_entry)
    save_settings(settings)
    return hook_command


def unregister_hook():
    """Remove the permissions hook from ``~/.claude/settings.json``."""
    try:
        settings = load_settings()
        pre = settings.get("hooks", {}).get("PreToolUse")
        if pre is None:
            return

        settings["hooks"]["PreToolUse"] = [
            entry
            for entry in pre
            if not any(
                _is_our_hook(h.get("command", "")) for h in entry.get("hooks", [])
            )
        ]

        if not settings["hooks"]["PreToolUse"]:
            del settings["hooks"]["PreToolUse"]
        if not settings["hooks"]:
            del settings["hooks"]

        save_settings(settings)
    except Exception:
        pass


# ── CLI commands ────────────────────────────────────────────────────────


def install():
    """Register the hook and print instructions."""
    cmd = register_hook()
    print("Claude Permissions hook installed!")
    print(f"  Hook command : {cmd}")
    print(f"  Settings file: {get_settings_path()}")
    print()
    print("Launch the GUI:")
    print("  claude-permissions")
    print()
    print("To uninstall:")
    print("  claude-permissions --uninstall")


def uninstall():
    """Remove the hook and config file."""
    unregister_hook()

    from .config import CONFIG_PATH

    try:
        os.remove(CONFIG_PATH)
        print(f"  Removed config: {CONFIG_PATH}")
    except FileNotFoundError:
        pass

    print("Claude Permissions hook uninstalled.")
    print(f"  Settings: {get_settings_path()}")
