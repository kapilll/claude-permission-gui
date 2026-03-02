"""Rule management for CLAUDE.md files."""

from dataclasses import dataclass


@dataclass
class Rule:
    """A toggleable instruction block for CLAUDE.md."""

    id: str  # e.g. "secret-security"
    title: str  # short display name
    description: str  # one-line summary for the GUI
    content: str  # full markdown (without markers)
    scope: str  # "global" | "project" | "both"
    category: str  # "security" | "workflow" | "code-style" | "quality"
