"""Tests for configuration loading and saving."""

import json
import os
import tempfile

import pytest

from claude_permissions import config as config_mod


@pytest.fixture(autouse=True)
def tmp_config(monkeypatch, tmp_path):
    """Redirect CONFIG_PATH to a temp file for every test."""
    path = str(tmp_path / "test-config.json")
    monkeypatch.setattr(config_mod, "CONFIG_PATH", path)
    return path


class TestLoadConfig:
    def test_defaults_when_missing(self, tmp_config):
        cfg = config_mod.load_config()
        assert cfg["enabled"] is True
        assert cfg["allow"]["read"] is False
        assert cfg["block"]["rm_rf"] is True

    def test_merges_with_defaults(self, tmp_config):
        with open(tmp_config, "w") as f:
            json.dump({"allow": {"read": True}}, f)

        cfg = config_mod.load_config()
        assert cfg["allow"]["read"] is True
        assert cfg["allow"]["write"] is False  # default
        assert cfg["block"]["rm_rf"] is True  # default

    def test_extra_keys_preserved(self, tmp_config):
        with open(tmp_config, "w") as f:
            json.dump({"saved_custom": {"foo": "bar"}, "allow": {}}, f)

        cfg = config_mod.load_config()
        assert cfg["saved_custom"] == {"foo": "bar"}


class TestSaveConfig:
    def test_round_trip(self, tmp_config):
        cfg = config_mod.load_config()
        cfg["allow"]["read"] = True
        config_mod.save_config(cfg)

        cfg2 = config_mod.load_config()
        assert cfg2["allow"]["read"] is True


class TestClearActiveConfig:
    def test_preserves_preferences(self, tmp_config):
        cfg = config_mod.load_config()
        cfg["saved_custom"] = {"allow": {"read": True}}
        cfg["minimal_mode"] = True
        cfg["last_active_template"] = "all_safe"
        cfg["write_edit_on"] = False
        config_mod.save_config(cfg)

        config_mod.clear_active_config()

        with open(tmp_config) as f:
            data = json.load(f)

        assert data["saved_custom"] == {"allow": {"read": True}}
        assert data["minimal_mode"] is True
        assert data["last_active_template"] == "all_safe"
        assert data["write_edit_on"] is False
        assert "allow" not in data
        assert "block" not in data

    def test_removes_file_when_nothing_to_preserve(self, tmp_config):
        config_mod.save_config({"allow": {"read": True}})
        config_mod.clear_active_config()
        assert not os.path.exists(tmp_config)
