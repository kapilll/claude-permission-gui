"""Core permission-checking logic for Claude Code tool calls."""

from .patterns import (
    TOOL_CATEGORIES,
    check_blocks,
    is_delete_command,
    is_git_command,
    is_safe_bash,
)


def check_permission(tool_name, tool_input, config):
    """Decide whether a tool call should be allowed, denied, or asked about.

    Returns
    -------
    "allow"
        Auto-approve the tool call.
    ("block", pattern_id)
        Auto-deny with the matched pattern name.
    None
        Fall back to the default Claude Code behaviour (prompt the user).
    """
    if not config.get("enabled", True):
        return None

    allow = config.get("allow", {})
    block = config.get("block", {})
    category = TOOL_CATEGORIES.get(tool_name)

    # Unknown tool -> ask user
    if category is None:
        return None

    # ── Non-bash tools: simple category lookup ──────────────────────────
    if category != "bash":
        return "allow" if allow.get(category, False) else None

    # ── Bash tools: layered checks ──────────────────────────────────────
    cmd = tool_input.get("command", "")
    if not cmd:
        return None

    custom_blocks = config.get("custom_block_patterns", [])
    custom_safe = config.get("custom_safe_prefixes", [])

    # Layer 1 – block patterns always win
    blocked = check_blocks(cmd, block, custom_blocks)
    if blocked:
        return ("block", blocked)

    # Layer 2 – git override (never falls through to bash_all)
    if is_git_command(cmd):
        return "allow" if allow.get("git", False) else None

    # Layer 3 – safe bash commands
    if is_safe_bash(cmd, custom_safe):
        if allow.get("bash_safe", False):
            return "allow"
        # safe commands *can* fall through to bash_all

    # Layer 4 – delete override (never falls through to bash_all)
    if is_delete_command(cmd):
        return "allow" if allow.get("bash_delete", False) else None

    # Layer 5 – allow all bash
    if allow.get("bash_all", False):
        return "allow"

    return None
