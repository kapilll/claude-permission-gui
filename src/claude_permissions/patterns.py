"""Permission patterns, tool categorization, and command detection."""

import re

# ---------------------------------------------------------------------------
# Tool name -> permission category mapping
# ---------------------------------------------------------------------------

TOOL_CATEGORIES = {
    # File read
    "Read": "read",
    # File write
    "Write": "write",
    # File edit
    "Edit": "edit",
    "MultiEdit": "edit",
    # Search
    "Glob": "search",
    "Grep": "search",
    "LS": "search",
    "ToolSearch": "search",
    # Web
    "WebFetch": "web",
    "WebSearch": "web",
    # Notebook
    "NotebookEdit": "notebook",
    # Task / agent
    "Task": "task",
    "TodoRead": "task",
    "TodoWrite": "task",
    "TaskCreate": "task",
    "TaskUpdate": "task",
    "TaskList": "task",
    "TaskGet": "task",
    "TaskOutput": "task",
    "TaskStop": "task",
    # Bash
    "Bash": "bash",
    "BashCommand": "bash",
    "Terminal": "bash",
}

# ---------------------------------------------------------------------------
# Display labels for the GUI
# ---------------------------------------------------------------------------

ALLOW_CATEGORIES = {
    "read": "Read files",
    "write": "Write files",
    "edit": "Edit files",
    "search": "Search (Grep / Glob)",
    "web": "Web access",
    "notebook": "Notebook editing",
    "task": "Task / Agent tools",
    "bash_safe": "Bash (safe commands)",
    "bash_delete": "Bash (file deletion)",
    "bash_all": "Bash (all commands)",
    "git": "Git commands",
}

BLOCK_PATTERN_LABELS = {
    "rm_rf": "rm -rf (recursive force delete)",
    "rm_rf_root": "rm -rf / (root deletion)",
    "git_reset_hard": "git reset --hard",
    "git_checkout_discard": "git checkout -- (discard changes)",
    "git_clean": "git clean -f (remove untracked)",
    "git_push_force": "git push --force",
    "git_branch_delete": "git branch -D (force delete)",
    "git_stash_drop": "git stash drop / clear",
    "find_delete": "find -delete",
    "xargs_rm": "xargs / parallel rm",
    "dd_if": "dd (disk destroyer)",
    "mkfs": "mkfs (format filesystem)",
    "chmod_777": "chmod 777 recursive",
}

# ---------------------------------------------------------------------------
# Safe command prefixes (auto-approvable when bash_safe is ON)
# ---------------------------------------------------------------------------

SAFE_PREFIXES = [
    "npm ", "npx ", "node ", "yarn ", "pnpm ",
    "python ", "python3 ", "pip ", "pip3 ", "uv ",
    "ls", "cat ", "echo ", "head ", "tail ",
    "mkdir ", "touch ", "pwd", "whoami", "which ",
    "curl ", "wget ",
    "cargo ", "rustc ", "go ", "make ",
    "docker ", "docker-compose ",
    "brew ", "apt ", "apt-get ",
    "cd ", "cp ", "mv ",
    "env ", "printenv", "export ",
    "date", "cal", "uptime",
    "wc ", "sort ", "uniq ", "diff ", "cut ",
    "jq ", "yq ",
    "gh ",
    "code ", "open ", "start ",
    "test ", "[ ",
    "true", "false",
    "set ", "type ", "where ",
]

# ---------------------------------------------------------------------------
# Delete command prefixes
# ---------------------------------------------------------------------------

DELETE_COMMANDS = [
    "rm ", "rm\t",
    "del ", "del\t",
    "rmdir ", "rmdir\t",
    "rd ", "rd\t",
    "erase ", "erase\t",
    "unlink ", "unlink\t",
    "shred ", "shred\t",
]

DELETE_BARE = ["rm", "del", "rd", "rmdir"]

# ---------------------------------------------------------------------------
# Block-pattern detectors  (each returns True when the command matches)
# ---------------------------------------------------------------------------

BLOCK_PATTERNS = {
    "rm_rf": lambda cmd: bool(
        re.search(
            r"\brm\s+(-[a-zA-Z]*[rR][a-zA-Z]*\s+-[a-zA-Z]*[fF]"
            r"|-[a-zA-Z]*[fF][a-zA-Z]*\s+-[a-zA-Z]*[rR]"
            r"|-[a-zA-Z]*[rR][fF]|-[a-zA-Z]*[fF][rR])",
            cmd,
        )
    ),
    "rm_rf_root": lambda cmd: bool(
        re.search(r"\brm\s+.*-[a-zA-Z]*r[a-zA-Z]*f.*\s+[/~]", cmd)
        or re.search(r"\brm\s+.*-[a-zA-Z]*f[a-zA-Z]*r.*\s+[/~]", cmd)
    ),
    "git_reset_hard": lambda cmd: (
        "git" in cmd and ("--hard" in cmd or "--merge" in cmd)
    ),
    "git_checkout_discard": lambda cmd: bool(
        re.search(r"git\s+checkout\s+--\s+", cmd)
    ),
    "git_clean": lambda cmd: bool(
        re.search(r"git\s+clean\s+.*-[a-zA-Z]*f", cmd)
    ),
    "git_push_force": lambda cmd: (
        "git" in cmd
        and "push" in cmd
        and bool(re.search(r"(--force\b|-[a-zA-Z]*f)", cmd))
    ),
    "git_branch_delete": lambda cmd: bool(
        re.search(r"git\s+branch\s+.*-D", cmd)
    ),
    "git_stash_drop": lambda cmd: (
        "git" in cmd and "stash" in cmd and ("drop" in cmd or "clear" in cmd)
    ),
    "find_delete": lambda cmd: bool(re.search(r"find\s+.*-delete", cmd)),
    "xargs_rm": lambda cmd: bool(re.search(r"(xargs|parallel)\s+rm", cmd)),
    "dd_if": lambda cmd: cmd.strip().startswith("dd ") and "if=" in cmd,
    "mkfs": lambda cmd: cmd.strip().startswith("mkfs"),
    "chmod_777": lambda cmd: bool(
        re.search(r"chmod\s+(-[a-zA-Z]*R[a-zA-Z]*\s+)?777\s+[/~]", cmd)
    ),
}

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------


def split_command(cmd):
    """Split a chained shell command on &&, ||, ;, and |."""
    return re.split(r"\s*(?:&&|\|\||[;|])\s*", cmd)


def is_safe_bash(cmd, extra_prefixes=None):
    """Return True only if *every* part of the command is safe."""
    all_prefixes = SAFE_PREFIXES
    if extra_prefixes:
        all_prefixes = list(SAFE_PREFIXES) + [
            p if p.endswith(" ") else p + " " for p in extra_prefixes
        ]
    parts = split_command(cmd)
    for part in parts:
        stripped = part.strip()
        if not stripped:
            continue
        if not any(
            stripped.startswith(p) or stripped == p.strip()
            for p in all_prefixes
        ):
            return False
    return True


def is_git_command(cmd):
    """Return True if *any* part of the command invokes git."""
    for part in split_command(cmd):
        stripped = part.strip()
        if stripped.startswith("git ") or stripped == "git":
            return True
        # Handle  VAR=value git ...
        tokens = stripped.split()
        for token in tokens:
            if "=" not in token:
                if token == "git":
                    return True
                break  # first non-env-var token is the command
    return False


def is_delete_command(cmd):
    """Return True if *any* part of the command is a file-deletion command."""
    for part in split_command(cmd):
        stripped = part.strip()
        if any(stripped.startswith(p) for p in DELETE_COMMANDS):
            return True
        if stripped in DELETE_BARE:
            return True
    return False


def check_blocks(cmd, block_config, custom_patterns=None):
    """Return the first matching block-pattern id, or None."""
    for pattern_id, detector in BLOCK_PATTERNS.items():
        if block_config.get(pattern_id, True) and detector(cmd):
            return pattern_id
    # Check user-defined custom block patterns
    if custom_patterns:
        for entry in custom_patterns:
            try:
                if re.search(entry["regex"], cmd):
                    return f"custom:{entry['label']}"
            except re.error:
                continue
    return None
