"""PreToolUse hook for Claude Code.

Claude Code spawns this script before every tool call.  It reads tool
information from *stdin*, checks the config, and writes a JSON permission
decision to *stdout*.
"""

import json
import sys

from .config import load_config
from .permissions import check_permission


def main():
    try:
        config = load_config()

        # Disabled -> no output -> Claude Code uses its default behaviour
        if not config.get("enabled", True):
            return

        raw = sys.stdin.read()
        if not raw.strip():
            return

        data = json.loads(raw)
        tool_name = data.get("tool_name", "")
        tool_input = data.get("tool_input", {})

        result = check_permission(tool_name, tool_input, config)

        if result == "allow":
            output = {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "allow",
                    "permissionDecisionReason": "Auto-approved by Claude Permissions",
                }
            }
        elif isinstance(result, tuple) and result[0] == "block":
            output = {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": (
                        f"Blocked: {result[1]} pattern matched"
                    ),
                }
            }
        else:
            output = {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "ask",
                    "permissionDecisionReason": "Requires user approval",
                }
            }

        print(json.dumps(output))

    except Exception:
        # On any error fail-open (ask the user)
        pass


if __name__ == "__main__":
    main()
