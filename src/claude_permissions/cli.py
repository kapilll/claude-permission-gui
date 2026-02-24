"""Command-line interface for claude-permissions."""

import argparse
import sys


def main():
    parser = argparse.ArgumentParser(
        prog="claude-permissions",
        description="Claude Code permission manager with GUI",
    )
    parser.add_argument(
        "--install",
        action="store_true",
        help="Register the hook in Claude Code settings",
    )
    parser.add_argument(
        "--uninstall",
        action="store_true",
        help="Remove the hook and config file",
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Show current hook registration status",
    )
    args = parser.parse_args()

    if args.install:
        from .installer import install

        install()
    elif args.uninstall:
        from .installer import uninstall

        uninstall()
    elif args.status:
        from .installer import is_hook_registered, get_settings_path
        from .config import CONFIG_PATH, load_config
        import os

        registered = is_hook_registered()
        config_exists = os.path.exists(CONFIG_PATH)

        print(f"Hook registered : {'Yes' if registered else 'No'}")
        print(f"Settings file   : {get_settings_path()}")
        print(f"Config file     : {CONFIG_PATH} ({'exists' if config_exists else 'not found'})")

        if config_exists:
            config = load_config()
            enabled = config.get("enabled", True)
            tpl = config.get("last_active_template", "off")
            print(f"Enabled         : {'Yes' if enabled else 'No'}")
            print(f"Active template : {tpl}")
    else:
        from .gui.app import main as gui_main

        gui_main()


if __name__ == "__main__":
    main()
