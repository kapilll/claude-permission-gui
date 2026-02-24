# Claude Permission GUI - AI Agent Instructions

## What This Project Does

A cross-platform GUI + hook system for managing Claude Code tool permissions:
- **Allow categories** - Which tool types to auto-approve
- **Block patterns** - Destructive commands to always deny
- **Hot-loading** - Config changes apply immediately
- **Templates** - OFF / ALL* / ALL / CUSTOM presets
- **Minimal mode** - Compact toggle view

## Architecture

```
src/claude_permissions/
    cli.py           # CLI entry point (--install, --uninstall, --status)
    config.py        # Config loading/saving/defaults
    hook.py          # PreToolUse hook (reads stdin, writes JSON to stdout)
    installer.py     # Hook registration in ~/.claude/settings.json
    patterns.py      # Tool categories, block patterns, command detection
    permissions.py   # Core permission logic (allow/block/ask)
    gui/
        app.py       # Main Tkinter application
        theme.py     # Dark theme colors and helpers
```

## Hook Input/Output

Input (stdin from Claude Code):
```json
{"tool_name": "Bash", "tool_input": {"command": "npm run build"}}
```

Output (stdout to Claude Code):
```json
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow"}}
```

## Testing

```bash
pytest
```

## Key Conventions

- Use `tool_name` and `tool_input` (snake_case), not camelCase
- Hook must always output valid JSON (or nothing for fail-open)
- Block patterns are checked before allow categories
- Git and delete commands never fall through to bash_all
