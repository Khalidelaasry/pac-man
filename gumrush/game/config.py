"""Configuration loading: JSON with comments, validated and clamped."""

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List

MIN_LEVELS = 10
MIN_SIZE, MAX_WIDTH, MAX_HEIGHT = 7, 40, 36
DEFAULT_SIZES = [(15, 11), (15, 11), (15, 13), (15, 13), (17, 13),
                 (17, 13), (17, 13), (17, 15), (17, 15), (17, 15)]


class ConfigError(Exception):
    """A problem that prevents the game from starting."""


@dataclass
class LevelConfig:
    """Size of one level, in maze cells."""

    width: int
    height: int
    max_time: int


@dataclass
class Config:
    """Validated game settings."""

    highscore_filename: str = "highscores.json"
    levels: List[LevelConfig] = field(default_factory=list)
    lives: int = 3
    pacgum: int = 0
    points_per_pacgum: int = 10
    points_per_super_pacgum: int = 50
    points_per_ghost: int = 200
    seed: int = 42
    level_max_time: int = 90
    power_time: int = 8
    ghost_respawn_time: int = 5
    ghost_combo: bool = False


def warn(message: str) -> None:
    """Log a configuration warning.

    Args:
        message: Text to print.
    """
    print(f"[config] {message}")


def strip_comments(text: str) -> str:
    """Remove ``#``, ``//`` and ``/* */`` comments outside of strings.

    A ``#`` starts a comment only as the first non-blank character of a
    line, as the subject describes.

    Args:
        text: Raw file content.

    Returns:
        Plain JSON text, with line numbers preserved.
    """
    out: List[str] = []
    i = 0
    in_string = False
    line_start = True
    while i < len(text):
        char = text[i]
        pair = text[i:i + 2]
        if in_string:
            out.append(char)
            if char == "\\" and i + 1 < len(text):
                out.append(text[i + 1])
                i += 1
            elif char == '"':
                in_string = False
        elif pair == "//" or (char == "#" and line_start):
            while i < len(text) and text[i] != "\n":
                i += 1
            continue
        elif pair == "/*":
            end = text.find("*/", i + 2)
            if end < 0:
                raise ConfigError("unterminated /* comment")
            out.append("\n" * text.count("\n", i, end))
            i = end + 2
            continue
        else:
            out.append(char)
            in_string = char == '"'
        if char == "\n":
            line_start = True
        elif not char.isspace():
            line_start = False
        i += 1
    return "".join(out)


def _number(data: Dict[str, Any], key: str, default: int,
            low: int, high: int, label: str = "") -> int:
    """Read an integer, falling back or clamping when needed."""
    name = label or key
    if key not in data:
        warn(f"'{name}' missing, using {default}")
        return default
    value = data[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        warn(f"'{name}' must be a number, using {default}")
        return default
    if value != value or value in (float("inf"), float("-inf")):
        warn(f"'{name}' is not finite, using {default}")
        return default
    clamped = max(low, min(high, int(value)))
    if clamped != value:
        warn(f"'{name}' = {value} is not allowed, using {clamped}")
    return clamped


def _levels(data: Dict[str, Any], max_time: int) -> List[LevelConfig]:
    """Read the ``level`` array and pad it to the minimum level count."""
    raw = data.get("level", [])
    if not isinstance(raw, list):
        warn("'level' must be a list, using default levels")
        raw = []
    levels: List[LevelConfig] = []
    for index, entry in enumerate(raw[:256]):
        width, height = DEFAULT_SIZES[min(index, len(DEFAULT_SIZES) - 1)]
        label = f"level[{index}]"
        if not isinstance(entry, dict):
            warn(f"'{label}' must be an object, using {width}x{height}")
            entry = {}
        time = max_time
        if "max_time" in entry:
            time = _number(entry, "max_time", max_time, 10, 3600,
                           f"{label}.max_time")
        levels.append(LevelConfig(
            _number(entry, "width", width, MIN_SIZE, MAX_WIDTH,
                    f"{label}.width"),
            _number(entry, "height", height, MIN_SIZE, MAX_HEIGHT,
                    f"{label}.height"),
            time))
    if len(levels) < MIN_LEVELS:
        warn(f"only {len(levels)} level(s) defined, padding to {MIN_LEVELS}")
        for width, height in DEFAULT_SIZES[len(levels):MIN_LEVELS]:
            levels.append(LevelConfig(width, height, max_time))
    return levels


def parse_config(data: Dict[str, Any], folder: str = ".") -> Config:
    """Build a :class:`Config` from decoded JSON.

    Args:
        data: Decoded top-level object. Unknown keys are ignored.
        folder: Directory used to resolve a relative highscore path.

    Returns:
        A configuration with every value inside safe bounds.
    """
    config = Config()
    name = data.get("highscore_filename", config.highscore_filename)
    if not isinstance(name, str) or not name.strip() or "\0" in name:
        warn(f"invalid 'highscore_filename', using "
             f"{config.highscore_filename}")
        name = config.highscore_filename
    config.highscore_filename = os.path.join(folder, name)
    config.lives = _number(data, "lives", 3, 1, 99)
    config.pacgum = _number(data, "pacgum", 0, 0, 5000)
    config.points_per_pacgum = _number(
        data, "points_per_pacgum", 10, 0, 100000)
    config.points_per_super_pacgum = _number(
        data, "points_per_super_pacgum", 50, 0, 100000)
    config.points_per_ghost = _number(
        data, "points_per_ghost", 200, 0, 100000)
    config.seed = _number(data, "seed", 42, 0, 2**31 - 1)
    config.level_max_time = _number(data, "level_max_time", 90, 10, 3600)
    config.power_time = _number(data, "power_time", 8, 2, 30)
    config.ghost_respawn_time = _number(data, "ghost_respawn_time", 5, 1, 60)
    combo = data.get("ghost_combo", False)
    if not isinstance(combo, bool):
        warn("'ghost_combo' must be true or false, using false")
        combo = False
    config.ghost_combo = combo
    config.levels = _levels(data, config.level_max_time)
    return config


def load_config(path: str) -> Config:
    """Read and validate a configuration file.

    Args:
        path: Location of a ``.json`` file.

    Returns:
        The validated configuration.

    Raises:
        ConfigError: If the file cannot be read or is not a JSON object.
    """
    if not path.lower().endswith(".json"):
        raise ConfigError(f"'{path}' is not a .json file")
    try:
        with open(path, "r", encoding="utf-8-sig") as handle:
            text = handle.read(1_000_000)
        data = json.loads(strip_comments(text))
    except FileNotFoundError:
        raise ConfigError(f"config file '{path}' not found")
    except UnicodeDecodeError:
        raise ConfigError(f"'{path}' is not a UTF-8 text file")
    except OSError as error:
        raise ConfigError(f"cannot read '{path}': {error.strerror}")
    except json.JSONDecodeError as error:
        raise ConfigError(f"invalid JSON in '{path}', line {error.lineno}: "
                          f"{error.msg}")
    except (ValueError, RecursionError) as error:
        raise ConfigError(f"invalid JSON in '{path}': {error}")
    if not isinstance(data, dict):
        raise ConfigError(f"'{path}' must contain a JSON object")
    return parse_config(data, os.path.dirname(os.path.abspath(path)))
