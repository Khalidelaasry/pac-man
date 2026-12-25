"""Entry point: ``python3 pac-man.py config.json``."""

import os
import sys
from typing import List

from game.config import ConfigError, load_config


def resolve_config_path(argv: List[str]) -> str:
    """Return the configuration path given on the command line.

    Args:
        argv: Full argument vector, program name included.

    Returns:
        The path of the configuration file.

    Raises:
        ConfigError: If the arguments do not match the expected usage.
    """
    if len(argv) == 2:
        return argv[1]
    if len(argv) == 1 and getattr(sys, "frozen", False):
        # A packaged build is double-clicked: use the file shipped with it.
        folder = os.path.dirname(os.path.abspath(sys.executable))
        return os.path.join(folder, "config.json")
    raise ConfigError("usage: python3 pac-man.py <config.json>")


def main() -> int:
    """Load the configuration and run the game.

    Returns:
        The process exit status.
    """
    try:
        config = load_config(resolve_config_path(sys.argv))
        from game.app import App
        App(config).run()
    except ConfigError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except ImportError as error:
        print(f"Error: missing dependency ({error}). Run 'make install'.",
              file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    except Exception as error:  # last resort: never show a traceback
        print(f"Error: unexpected failure: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
