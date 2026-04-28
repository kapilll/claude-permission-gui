"""Tests for block-pattern detection and command classification."""

import pytest

from claude_permissions.patterns import (
    BLOCK_PATTERNS,
    check_blocks,
    is_delete_command,
    is_git_command,
    is_safe_bash,
)


# ── Block-pattern tests ────────────────────────────────────────────────


class TestBlockPatterns:
    """Each tuple: (pattern_id, command, should_match)."""

    CASES = [
        # rm -rf
        ("rm_rf", "rm -rf ./build", True),
        ("rm_rf", "rm -rf /", True),
        ("rm_rf", "rm -Rf node_modules", True),
        ("rm_rf", "rm -fr dist", True),
        ("rm_rf", "rm file.txt", False),
        ("rm_rf", "rm -r dir", False),
        # rm -rf root
        ("rm_rf_root", "rm -rf /", True),
        ("rm_rf_root", "rm -rf ~", True),
        ("rm_rf_root", "rm -rf ./build", False),
        # git reset --hard
        ("git_reset_hard", "git reset --hard", True),
        ("git_reset_hard", "git reset --hard HEAD~1", True),
        ("git_reset_hard", "git reset --merge", True),
        ("git_reset_hard", "git reset --soft HEAD~1", False),
        ("git_reset_hard", "git reset", False),
        # git checkout --
        ("git_checkout_discard", "git checkout -- .", True),
        ("git_checkout_discard", "git checkout -- file.txt", True),
        ("git_checkout_discard", "git checkout main", False),
        ("git_checkout_discard", "git checkout -b new-branch", False),
        # git clean
        ("git_clean", "git clean -fd", True),
        ("git_clean", "git clean -f", True),
        ("git_clean", "git clean -n", False),
        # git push --force
        ("git_push_force", "git push --force", True),
        ("git_push_force", "git push -f origin main", True),
        ("git_push_force", "git push origin main", False),
        # git branch -D
        ("git_branch_delete", "git branch -D feature", True),
        ("git_branch_delete", "git branch -d feature", False),
        ("git_branch_delete", "git branch feature", False),
        # git stash drop
        ("git_stash_drop", "git stash drop", True),
        ("git_stash_drop", "git stash clear", True),
        ("git_stash_drop", "git stash pop", False),
        ("git_stash_drop", "git stash", False),
        # find -delete
        ("find_delete", "find . -name '*.tmp' -delete", True),
        ("find_delete", "find . -name '*.tmp'", False),
        # xargs rm
        ("xargs_rm", "find . | xargs rm", True),
        ("xargs_rm", "find . | parallel rm", True),
        ("xargs_rm", "xargs echo", False),
        # dd
        ("dd_if", "dd if=/dev/zero of=/dev/sda", True),
        ("dd_if", "echo dd is dangerous", False),
        # mkfs
        ("mkfs", "mkfs.ext4 /dev/sda1", True),
        ("mkfs", "echo mkfs", False),
        # chmod 777
        ("chmod_777", "chmod -R 777 /", True),
        ("chmod_777", "chmod 755 file.txt", False),
        ("chmod_777", "chmod 777 file.txt", False),
    ]

    @pytest.mark.parametrize("pattern_id,command,should_match", CASES)
    def test_block_pattern(self, pattern_id, command, should_match):
        detector = BLOCK_PATTERNS[pattern_id]
        result = detector(command)
        assert result == should_match, (
            f"Pattern {pattern_id!r} on {command!r}: "
            f"expected {should_match}, got {result}"
        )


class TestCheckBlocks:
    def test_enabled_pattern_blocks(self):
        block_config = {"rm_rf": True}
        assert check_blocks("rm -rf ./build", block_config) == "rm_rf"

    def test_disabled_pattern_allows(self):
        block_config = {"rm_rf": False}
        assert check_blocks("rm -rf ./build", block_config) is None

    def test_custom_pattern_blocks(self):
        block_config = {}
        custom = [{"label": "drop-db", "regex": r"DROP\s+TABLE"}]
        assert check_blocks("DROP TABLE users", block_config, custom) == "custom:drop-db"

    def test_custom_pattern_no_match(self):
        block_config = {}
        custom = [{"label": "drop-db", "regex": r"DROP\s+TABLE"}]
        assert check_blocks("SELECT * FROM users", block_config, custom) is None

    def test_custom_pattern_invalid_regex_skipped(self):
        block_config = {}
        custom = [{"label": "bad", "regex": r"[invalid"}]
        assert check_blocks("anything", block_config, custom) is None


# ── Safe-bash tests ────────────────────────────────────────────────────


class TestIsSafeBash:
    SAFE = [
        "npm run build",
        "python script.py",
        "ls -la",
        "cat file.txt",
        "mkdir -p foo/bar",
        "npm test && echo done",
        "curl https://example.com",
        "gh pr list",
    ]
    UNSAFE = [
        "rm file.txt",
        "some-unknown-command",
        "npm build && rm -rf dist",
        "wget foo ; evil-binary",
    ]

    @pytest.mark.parametrize("cmd", SAFE)
    def test_safe(self, cmd):
        assert is_safe_bash(cmd) is True

    @pytest.mark.parametrize("cmd", UNSAFE)
    def test_unsafe(self, cmd):
        assert is_safe_bash(cmd) is False

    def test_custom_safe_prefix(self):
        assert is_safe_bash("mytool --flag") is False
        assert is_safe_bash("mytool --flag", extra_prefixes=["mytool"]) is True

    def test_custom_safe_chained(self):
        assert is_safe_bash("mytool run && npm test", extra_prefixes=["mytool"]) is True
        assert is_safe_bash("mytool run && evil-cmd", extra_prefixes=["mytool"]) is False


# ── Git-command tests ───────────────────────────────────────────────────


class TestIsGitCommand:
    GIT = [
        "git status",
        "git push origin main",
        "VAR=x git push",
        "echo ok && git status",
    ]
    NOT_GIT = [
        "npm run build",
        "echo git is cool",
        "ls -la",
    ]

    @pytest.mark.parametrize("cmd", GIT)
    def test_is_git(self, cmd):
        assert is_git_command(cmd) is True

    @pytest.mark.parametrize("cmd", NOT_GIT)
    def test_not_git(self, cmd):
        assert is_git_command(cmd) is False


# ── Delete-command tests ────────────────────────────────────────────────


class TestIsDeleteCommand:
    DELETE = [
        "rm file.txt",
        "rm -r dir",
        "rmdir empty",
        "del file.txt",
        "npm build && rm -r dist",
        "shred secret.txt",
        "unlink file.txt",
    ]
    NOT_DELETE = [
        "npm install",
        "echo rm is scary",
        "git rm --cached file.txt",
        "ls -la",
        "mkdir foo",
    ]

    @pytest.mark.parametrize("cmd", DELETE)
    def test_is_delete(self, cmd):
        assert is_delete_command(cmd) is True

    @pytest.mark.parametrize("cmd", NOT_DELETE)
    def test_not_delete(self, cmd):
        assert is_delete_command(cmd) is False
