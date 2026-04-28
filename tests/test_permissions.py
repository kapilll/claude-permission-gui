"""Tests for the permission-checking logic."""

import pytest

from claude_permissions.permissions import check_permission


def _make_config(allow_overrides=None, block_overrides=None, enabled=True):
    """Build a config dict with sensible defaults."""
    allow = {
        "read": False, "write": False, "edit": False,
        "search": False, "web": False, "notebook": False,
        "task": False, "bash_safe": False, "bash_delete": False,
        "bash_all": False, "git": False,
    }
    block = {
        "rm_rf": True, "rm_rf_root": True, "git_reset_hard": True,
        "git_checkout_discard": True, "git_clean": True,
        "git_push_force": True, "git_branch_delete": True,
        "git_stash_drop": True, "find_delete": True,
        "xargs_rm": True, "dd_if": True, "mkfs": True, "chmod_777": True,
    }
    if allow_overrides:
        allow.update(allow_overrides)
    if block_overrides:
        block.update(block_overrides)
    return {"enabled": enabled, "allow": allow, "block": block}


class TestNonBashTools:
    def test_read_allowed(self):
        cfg = _make_config(allow_overrides={"read": True})
        assert check_permission("Read", {"file_path": "/foo"}, cfg) == "allow"

    def test_read_not_allowed(self):
        cfg = _make_config()
        assert check_permission("Read", {"file_path": "/foo"}, cfg) is None

    def test_write_allowed(self):
        cfg = _make_config(allow_overrides={"write": True})
        assert check_permission("Write", {"file_path": "/foo", "content": "x"}, cfg) == "allow"

    def test_edit_allowed(self):
        cfg = _make_config(allow_overrides={"edit": True})
        assert check_permission("Edit", {}, cfg) == "allow"

    def test_search_allowed(self):
        cfg = _make_config(allow_overrides={"search": True})
        assert check_permission("Grep", {"pattern": "foo"}, cfg) == "allow"
        assert check_permission("Glob", {"pattern": "*.py"}, cfg) == "allow"

    def test_unknown_tool_asks(self):
        cfg = _make_config(allow_overrides={"read": True, "write": True})
        assert check_permission("SomeNewTool", {}, cfg) is None

    def test_disabled_returns_none(self):
        cfg = _make_config(allow_overrides={"read": True}, enabled=False)
        assert check_permission("Read", {"file_path": "/foo"}, cfg) is None


class TestBashBlockPatterns:
    def test_rm_rf_blocked(self):
        cfg = _make_config(allow_overrides={"bash_all": True})
        result = check_permission("Bash", {"command": "rm -rf /"}, cfg)
        assert isinstance(result, tuple)
        assert result[0] == "block"

    def test_git_push_force_blocked(self):
        cfg = _make_config(allow_overrides={"git": True, "bash_all": True})
        result = check_permission("Bash", {"command": "git push --force"}, cfg)
        assert isinstance(result, tuple)
        assert result[0] == "block"

    def test_disabled_block_allows(self):
        # bash_delete must also be on because rm -rf is a delete command,
        # and deletes never fall through to bash_all by design.
        cfg = _make_config(
            allow_overrides={"bash_all": True, "bash_delete": True},
            block_overrides={"rm_rf": False, "rm_rf_root": False},
        )
        result = check_permission("Bash", {"command": "rm -rf ./build"}, cfg)
        assert result == "allow"


class TestBashGitOverride:
    def test_git_on_allows(self):
        cfg = _make_config(allow_overrides={"git": True})
        assert check_permission("Bash", {"command": "git status"}, cfg) == "allow"

    def test_git_off_asks_even_with_bash_all(self):
        cfg = _make_config(allow_overrides={"bash_all": True, "git": False})
        assert check_permission("Bash", {"command": "git push origin main"}, cfg) is None


class TestBashSafe:
    def test_safe_allowed(self):
        cfg = _make_config(allow_overrides={"bash_safe": True})
        assert check_permission("Bash", {"command": "npm run build"}, cfg) == "allow"

    def test_safe_not_allowed_falls_through(self):
        cfg = _make_config(allow_overrides={"bash_all": True})
        # bash_safe is off, but bash_all is on -> should allow
        assert check_permission("Bash", {"command": "npm run build"}, cfg) == "allow"


class TestBashDelete:
    def test_delete_allowed(self):
        cfg = _make_config(allow_overrides={"bash_delete": True})
        assert check_permission("Bash", {"command": "rm file.txt"}, cfg) == "allow"

    def test_delete_asks_even_with_bash_all(self):
        cfg = _make_config(allow_overrides={"bash_all": True, "bash_delete": False})
        assert check_permission("Bash", {"command": "rm file.txt"}, cfg) is None

    def test_chained_delete_asks(self):
        cfg = _make_config(allow_overrides={"bash_all": True, "bash_delete": False})
        assert check_permission("Bash", {"command": "npm build && rm -r dist"}, cfg) is None


class TestBashAll:
    def test_allows_unknown_commands(self):
        cfg = _make_config(allow_overrides={"bash_all": True})
        assert check_permission("Bash", {"command": "some-tool --flag"}, cfg) == "allow"

    def test_off_asks(self):
        cfg = _make_config()
        assert check_permission("Bash", {"command": "some-tool --flag"}, cfg) is None


class TestCustomPatterns:
    def test_custom_block_pattern_denies(self):
        cfg = _make_config(allow_overrides={"bash_all": True})
        cfg["custom_block_patterns"] = [{"label": "drop-db", "regex": r"DROP\s+TABLE"}]
        result = check_permission("Bash", {"command": "DROP TABLE users"}, cfg)
        assert isinstance(result, tuple)
        assert result[0] == "block"
        assert result[1] == "custom:drop-db"

    def test_custom_safe_prefix_allows(self):
        cfg = _make_config(allow_overrides={"bash_safe": True})
        cfg["custom_safe_prefixes"] = ["mytool"]
        assert check_permission("Bash", {"command": "mytool run"}, cfg) == "allow"

    def test_custom_safe_prefix_without_bash_safe_asks(self):
        cfg = _make_config()
        cfg["custom_safe_prefixes"] = ["mytool"]
        assert check_permission("Bash", {"command": "mytool run"}, cfg) is None
