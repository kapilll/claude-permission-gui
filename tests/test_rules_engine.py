"""Tests for the CLAUDE.md rules engine."""

import os

import pytest

from claude_permissions.rules.engine import (
    disable_rule,
    enable_rule,
    get_active_rule_ids,
    parse_managed_sections,
    read_claude_md,
)


@pytest.fixture
def md_path(tmp_path):
    return str(tmp_path / "CLAUDE.md")


class TestReadClaudeMd:
    def test_missing_file(self, md_path):
        assert read_claude_md(md_path) == ""

    def test_existing_file(self, md_path):
        with open(md_path, "w") as f:
            f.write("# Hello\n")
        assert read_claude_md(md_path) == "# Hello\n"


class TestParseManagedSections:
    def test_empty(self):
        assert parse_managed_sections("") == {}

    def test_no_sections(self):
        assert parse_managed_sections("# Some manual content\n") == {}

    def test_single_section(self):
        content = (
            "# Header\n\n"
            "<!-- claude-gui:test-rule -->\n"
            "## Test Rule\nSome content\n"
            "<!-- /claude-gui:test-rule -->\n"
        )
        sections = parse_managed_sections(content)
        assert "test-rule" in sections
        assert "## Test Rule" in sections["test-rule"]

    def test_multiple_sections(self):
        content = (
            "<!-- claude-gui:rule-a -->\nContent A\n<!-- /claude-gui:rule-a -->\n"
            "<!-- claude-gui:rule-b -->\nContent B\n<!-- /claude-gui:rule-b -->\n"
        )
        sections = parse_managed_sections(content)
        assert len(sections) == 2
        assert "Content A" in sections["rule-a"]
        assert "Content B" in sections["rule-b"]


class TestEnableRule:
    def test_create_new_file(self, md_path):
        enable_rule(md_path, "my-rule", "## My Rule\nHello")
        content = read_claude_md(md_path)
        assert "<!-- claude-gui:my-rule -->" in content
        assert "## My Rule\nHello" in content
        assert "<!-- /claude-gui:my-rule -->" in content

    def test_append_to_existing(self, md_path):
        with open(md_path, "w") as f:
            f.write("# Existing Content\n")

        enable_rule(md_path, "new-rule", "## New Rule\nContent")
        content = read_claude_md(md_path)
        assert content.startswith("# Existing Content\n")
        assert "<!-- claude-gui:new-rule -->" in content

    def test_replace_existing_section(self, md_path):
        enable_rule(md_path, "my-rule", "Version 1")
        enable_rule(md_path, "my-rule", "Version 2")

        content = read_claude_md(md_path)
        assert "Version 2" in content
        assert "Version 1" not in content
        assert content.count("claude-gui:my-rule") == 2  # start + end marker

    def test_preserves_other_sections(self, md_path):
        enable_rule(md_path, "rule-a", "Content A")
        enable_rule(md_path, "rule-b", "Content B")

        # Update rule-a
        enable_rule(md_path, "rule-a", "Updated A")

        content = read_claude_md(md_path)
        assert "Updated A" in content
        assert "Content B" in content

    def test_preserves_manual_content(self, md_path):
        with open(md_path, "w") as f:
            f.write("# Manual Section\n\nHand-written notes.\n")

        enable_rule(md_path, "auto-rule", "Auto content")

        content = read_claude_md(md_path)
        assert "# Manual Section" in content
        assert "Hand-written notes." in content
        assert "Auto content" in content


class TestDisableRule:
    def test_remove_section(self, md_path):
        enable_rule(md_path, "my-rule", "Content")
        disable_rule(md_path, "my-rule")

        content = read_claude_md(md_path)
        assert "claude-gui:my-rule" not in content
        assert "Content" not in content

    def test_preserves_other_sections(self, md_path):
        enable_rule(md_path, "rule-a", "A")
        enable_rule(md_path, "rule-b", "B")

        disable_rule(md_path, "rule-a")

        content = read_claude_md(md_path)
        assert "claude-gui:rule-a" not in content
        assert "B" in content

    def test_preserves_manual_content(self, md_path):
        with open(md_path, "w") as f:
            f.write("# Manual\n\n")

        enable_rule(md_path, "auto", "Content")
        disable_rule(md_path, "auto")

        content = read_claude_md(md_path)
        assert "# Manual" in content

    def test_noop_on_missing_file(self, md_path):
        disable_rule(md_path, "nonexistent")  # should not raise

    def test_noop_on_missing_section(self, md_path):
        enable_rule(md_path, "rule-a", "A")
        disable_rule(md_path, "nonexistent")

        content = read_claude_md(md_path)
        assert "A" in content


class TestGetActiveRuleIds:
    def test_empty_file(self, md_path):
        assert get_active_rule_ids(md_path) == set()

    def test_with_rules(self, md_path):
        enable_rule(md_path, "rule-a", "A")
        enable_rule(md_path, "rule-b", "B")

        ids = get_active_rule_ids(md_path)
        assert ids == {"rule-a", "rule-b"}

    def test_after_disable(self, md_path):
        enable_rule(md_path, "rule-a", "A")
        enable_rule(md_path, "rule-b", "B")
        disable_rule(md_path, "rule-a")

        ids = get_active_rule_ids(md_path)
        assert ids == {"rule-b"}


class TestRoundTrip:
    """End-to-end tests simulating GUI toggle sequences."""

    def test_toggle_on_off_on(self, md_path):
        enable_rule(md_path, "test", "V1")
        assert "test" in get_active_rule_ids(md_path)

        disable_rule(md_path, "test")
        assert "test" not in get_active_rule_ids(md_path)

        enable_rule(md_path, "test", "V2")
        sections = parse_managed_sections(read_claude_md(md_path))
        assert sections["test"] == "V2"

    def test_many_rules(self, md_path):
        for i in range(10):
            enable_rule(md_path, f"rule-{i}", f"Content {i}")

        assert len(get_active_rule_ids(md_path)) == 10

        # Disable evens
        for i in range(0, 10, 2):
            disable_rule(md_path, f"rule-{i}")

        ids = get_active_rule_ids(md_path)
        assert len(ids) == 5
        assert all(f"rule-{i}" in ids for i in range(1, 10, 2))
