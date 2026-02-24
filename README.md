# Claude Permission GUI

Cross-platform GUI for managing Claude Code tool permissions. Auto-approve safe operations, block destructive commands, and stop babysitting the CLI.

## How It Works

```
GUI (Tkinter)  -->  ~/.claude-permissions.json  <--  Hook (PreToolUse)
                                                          ^
                                                          |
                                                   ~/.claude/settings.json
                                                   (registered by installer)
```

1. The **hook** is registered as a `PreToolUse` hook in Claude Code
2. Before every tool call, Claude Code runs the hook
3. The hook reads your permission config and returns `allow`, `deny`, or `ask`
4. The **GUI** lets you edit the config in real time (hot-loaded)

## Installation

```bash
# Clone the repo
git clone https://github.com/YOUR_ORG/claude-permission-gui.git
cd claude-permission-gui

# Install as a Python package
pip install .

# Register the hook in Claude Code
claude-permissions --install
```

## Usage

### Launch the GUI

```bash
claude-permissions
```

### Templates

| Template | What it does |
|----------|-------------|
| **OFF** | All tools require manual approval |
| **ALL*** | Everything auto-approved, 13 destructive patterns blocked |
| **ALL** | Everything auto-approved, no safety net |
| **CUSTOM** | Your saved configuration |

### Minimal Mode

Click `_` to collapse into a compact split-button:

```
[...] [W] | [  ALL*  ]
```

- `...` - expand back to full UI
- `W` - toggle Write/Edit permissions (blue = ON, gray = OFF)
- `ALL*` - toggle all permissions ON/OFF

### CLI Commands

```bash
claude-permissions              # Launch GUI
claude-permissions --install    # Register hook
claude-permissions --uninstall  # Remove hook and config
claude-permissions --status     # Show current state
```

## Permission Layers

Bash commands go through a layered check:

1. **Block patterns** - Always deny (e.g., `rm -rf /`, `git push --force`)
2. **Git override** - Git commands never fall through to "bash all"
3. **Safe bash** - Known-safe commands (npm, python, ls, etc.)
4. **Delete override** - File deletion never falls through to "bash all"
5. **Bash all** - Everything else

This means you can allow all bash but still require approval for git and deletes.

## Config File

`~/.claude-permissions.json`:

```json
{
  "enabled": true,
  "allow": {
    "read": true,
    "write": true,
    "edit": true,
    "search": true,
    "bash_safe": true,
    "bash_all": false,
    "git": false
  },
  "block": {
    "rm_rf": true,
    "git_push_force": true,
    "git_reset_hard": true
  }
}
```

## Platform Support

| Platform | Status |
|----------|--------|
| macOS | Supported |
| Windows | Supported |
| Linux | Supported (requires Tk) |

## Key Design Decisions

- **Hook stays registered** when GUI closes (unlike the original project). The GUI is a settings panel, not a gatekeeper.
- **Zero dependencies** beyond Python's stdlib (Tkinter ships with Python).
- **Hot-loading** - config changes take effect on the next tool call, no restart needed.
- **pip-installable** - `pip install .` sets up everything.

## Running Tests

```bash
pip install pytest
pytest
```

## Uninstall

```bash
claude-permissions --uninstall
pip uninstall claude-permission-gui
```

## License

MIT
