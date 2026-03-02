"""CLAUDE.md parser and sync engine.

Managed sections are delimited by HTML comment markers:

    <!-- claude-gui:rule-id -->
    ## Rule Title
    Content here ...
    <!-- /claude-gui:rule-id -->

Everything outside these markers is left untouched.
"""

import os
import re

# ---------------------------------------------------------------------------
# Marker helpers
# ---------------------------------------------------------------------------

_SECTION_RE = re.compile(
    r"<!-- claude-gui:([a-z0-9_-]+) -->\n(.*?)<!-- /claude-gui:\1 -->\n?",
    re.DOTALL,
)


def _marker_start(rule_id: str) -> str:
    return f"<!-- claude-gui:{rule_id} -->"


def _marker_end(rule_id: str) -> str:
    return f"<!-- /claude-gui:{rule_id} -->"


def _section_pattern(rule_id: str) -> re.Pattern:
    return re.compile(
        rf"\n?<!-- claude-gui:{re.escape(rule_id)} -->\n"
        rf".*?"
        rf"<!-- /claude-gui:{re.escape(rule_id)} -->\n?",
        re.DOTALL,
    )


# ---------------------------------------------------------------------------
# Path resolution
# ---------------------------------------------------------------------------


def find_git_root(start: str | None = None) -> str | None:
    """Walk up from *start* (default cwd) looking for a ``.git`` directory."""
    path = os.path.abspath(start or os.getcwd())
    while True:
        if os.path.isdir(os.path.join(path, ".git")):
            return path
        parent = os.path.dirname(path)
        if parent == path:
            return None
        path = parent


def get_claude_md_path(scope: str, project_dir: str | None = None) -> str:
    """Return the CLAUDE.md path for the given scope.

    scope
        ``"global"``  -> ``~/.claude/CLAUDE.md``
        ``"project"`` -> ``<git-root>/CLAUDE.md``  (falls back to cwd)
    """
    if scope == "global":
        return os.path.join(os.path.expanduser("~"), ".claude", "CLAUDE.md")
    root = project_dir or find_git_root() or os.getcwd()
    return os.path.join(root, "CLAUDE.md")


# ---------------------------------------------------------------------------
# Read / parse
# ---------------------------------------------------------------------------


def read_claude_md(path: str) -> str:
    """Read a CLAUDE.md file; returns ``""`` when missing."""
    try:
        with open(path, "r") as fh:
            return fh.read()
    except FileNotFoundError:
        return ""


def parse_managed_sections(content: str) -> dict[str, str]:
    """Return ``{rule_id: section_body}`` for every managed block."""
    return {m.group(1): m.group(2).strip() for m in _SECTION_RE.finditer(content)}


def get_active_rule_ids(path: str) -> set[str]:
    """Return the set of rule IDs currently present in *path*."""
    return set(parse_managed_sections(read_claude_md(path)).keys())


# ---------------------------------------------------------------------------
# Write helpers
# ---------------------------------------------------------------------------


def _ensure_parent(path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)


def enable_rule(path: str, rule_id: str, rule_content: str) -> None:
    """Insert or replace a managed section in *path*."""
    content = read_claude_md(path)

    new_block = (
        f"{_marker_start(rule_id)}\n"
        f"{rule_content}\n"
        f"{_marker_end(rule_id)}\n"
    )

    pat = _section_pattern(rule_id)
    if pat.search(content):
        content = pat.sub("\n" + new_block, content)
    else:
        if content and not content.endswith("\n"):
            content += "\n"
        if content:
            content += "\n"
        content += new_block

    _ensure_parent(path)
    with open(path, "w") as fh:
        fh.write(content)


def disable_rule(path: str, rule_id: str) -> None:
    """Remove a managed section from *path*."""
    content = read_claude_md(path)
    if not content:
        return

    content = _section_pattern(rule_id).sub("", content)

    # Collapse runs of 3+ blank lines
    content = re.sub(r"\n{3,}", "\n\n", content)
    content = content.strip() + "\n" if content.strip() else ""

    _ensure_parent(path)
    with open(path, "w") as fh:
        fh.write(content)
