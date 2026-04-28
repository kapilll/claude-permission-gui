"""Configuration loading, saving, and defaults."""

import json
import os

from .patterns import ALLOW_CATEGORIES, BLOCK_PATTERN_LABELS

CONFIG_PATH = os.path.join(os.path.expanduser("~"), ".claude-permissions.json")

DEFAULT_ALLOW = {k: False for k in ALLOW_CATEGORIES}
DEFAULT_BLOCK = {k: True for k in BLOCK_PATTERN_LABELS}

DEFAULT_CONFIG = {
    "enabled": True,
    "minimal_mode": False,
    "last_active_template": "off",
    "write_edit_on": True,
    "allow": dict(DEFAULT_ALLOW),
    "block": dict(DEFAULT_BLOCK),
    "saved_custom": {},
    "custom_safe_prefixes": [],
    "custom_block_patterns": [],
}


def load_config():
    """Load config from disk, merging with defaults for missing keys."""
    config = {
        **DEFAULT_CONFIG,
        "allow": dict(DEFAULT_ALLOW),
        "block": dict(DEFAULT_BLOCK),
    }
    try:
        with open(CONFIG_PATH, "r") as f:
            saved = json.load(f)
        for key in saved:
            if key not in ("allow", "block"):
                config[key] = saved[key]
        if "allow" in saved:
            for k, v in saved["allow"].items():
                config["allow"][k] = v
        if "block" in saved:
            for k, v in saved["block"].items():
                config["block"][k] = v
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    return config


def save_config(config):
    """Write config to disk."""
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=2)


def clear_active_config():
    """Remove allow/block but keep user preferences (saved_custom, UI state)."""
    preserved = {}
    try:
        with open(CONFIG_PATH, "r") as f:
            saved = json.load(f)
        for key in (
            "saved_custom",
            "minimal_mode",
            "last_active_template",
            "write_edit_on",
        ):
            if key in saved:
                preserved[key] = saved[key]
    except (FileNotFoundError, json.JSONDecodeError):
        pass

    if preserved:
        with open(CONFIG_PATH, "w") as f:
            json.dump(preserved, f, indent=2)
    else:
        try:
            os.remove(CONFIG_PATH)
        except FileNotFoundError:
            pass
