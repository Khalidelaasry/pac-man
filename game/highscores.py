"""Persistent top-10 highscore table stored as JSON."""

import json
import os
from typing import List, Tuple

MAX_ENTRIES = 10
MAX_NAME = 10
Entry = Tuple[str, int]


def is_name_char(char: str) -> bool:
    """Tell whether a character may appear in a player name.

    Args:
        char: A single character.

    Returns:
        True for ASCII letters, digits and the space.
    """
    return len(char) == 1 and char.isascii() and (char.isalnum()
                                                  or char == " ")


def clean_name(name: str) -> str:
    """Drop forbidden characters and limit the length.

    Args:
        name: Text typed by the player or read from disk.

    Returns:
        A valid name, ``PLAYER`` if nothing is left.
    """
    kept = "".join(c for c in name if is_name_char(c)).strip()
    return kept[:MAX_NAME].strip() or "PLAYER"


class Highscores:
    """Load, rank and save the best scores."""

    def __init__(self, path: str) -> None:
        """Load the table from disk.

        Args:
            path: JSON file holding the scores.
        """
        self.path = path
        self.entries: List[Entry] = []
        self.load()

    def load(self) -> None:
        """Read the file, ignoring anything missing or malformed."""
        self.entries = []
        try:
            with open(self.path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except FileNotFoundError:
            return
        except (OSError, ValueError, RecursionError) as error:
            print(f"[highscores] cannot read '{self.path}': {error}")
            return
        if not isinstance(data, list):
            print("[highscores] unexpected format, starting empty")
            return
        for item in data:
            if not isinstance(item, dict):
                continue
            name, score = item.get("name"), item.get("score")
            if isinstance(name, str) and type(score) is int and score >= 0:
                self.entries.append((clean_name(name), score))
        self._trim()

    def _trim(self) -> None:
        """Sort by score and keep the best ten."""
        self.entries.sort(key=lambda entry: entry[1], reverse=True)
        del self.entries[MAX_ENTRIES:]

    def add(self, name: str, score: int) -> None:
        """Insert a score and save the table.

        Args:
            name: Player name.
            score: Final score.
        """
        self.entries.append((clean_name(name), max(0, int(score))))
        self._trim()
        self.save()

    def save(self) -> None:
        """Write the table atomically; report but survive disk errors."""
        data = [{"name": n, "score": s} for n, s in self.entries]
        temporary = self.path + ".tmp"
        try:
            with open(temporary, "w", encoding="utf-8") as handle:
                json.dump(data, handle, indent=2)
            os.replace(temporary, self.path)
        except OSError as error:
            print(f"[highscores] cannot save '{self.path}': {error}")
