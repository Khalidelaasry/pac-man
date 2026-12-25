"""Characters and items, loaded from the PNG sheets in ``assets/``.

Each sheet is a grid of square cells. MLX cannot resize an image, so a cell
is scaled by reading and writing its pixels, and the result is cached.
"""

import os
from functools import lru_cache
from typing import Dict, Tuple

import pygame

from game.config import ConfigError
from game.gfx import Color, image

WHITE: Color = (250, 250, 250)
FROG: Color = (112, 214, 70)
SPIRIT_NAMES = ("EMBER", "DUSK", "FROST", "HONEY")
SPIRIT_ROLES = ("THE HUNTER", "THE AMBUSHER", "THE TRICKSTER", "THE SHY ONE")
SPIRIT_COLORS: Tuple[Color, ...] = (
    (255, 94, 66), (176, 108, 255), (92, 200, 255), (255, 190, 48))
# Columns of stars.png; the spirit colours follow these two.
GREEN_STAR, GOLD_STAR, SPIRIT_STAR = 0, 1, 2

ASSETS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
CELL = 96  # width and height of one cell in a sheet
SHEETS = {  # name: (columns, rows)
    "hero": (5, 3),      # gaze, mouth
    "spirits": (5, 12),  # gaze, then 3 flicker frames for each spirit
    "scared": (3, 2),    # flicker frame, pale or blinking
    "berry": (1, 1),
    "gum": (1, 1),
    "stars": (6, 1),     # colour
}
GAZES = ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))
FLICKER = (1, 2, 1, 0)  # sheet frame shown for each animation step
_sheets: Dict[str, pygame.Surface] = {}


def load(folder: str = ASSETS) -> None:
    """Read every sheet once.

    Args:
        folder: Directory holding the PNG files.

    Raises:
        ConfigError: If a file is missing, broken or the wrong size.
    """
    _cell.cache_clear()
    for name, (columns, rows) in SHEETS.items():
        path = os.path.join(folder, name + ".png")
        try:
            sheet = pygame.image.load(path)
        except (OSError, pygame.error) as error:
            raise ConfigError(f"cannot load image '{path}': {error}")
        if sheet.get_size() != (columns * CELL, rows * CELL):
            raise ConfigError(f"image '{path}' has the wrong size")
        _sheets[name] = sheet


@lru_cache(maxsize=512)
def _cell(name: str, column: int, row: int, size: int) -> pygame.Surface:
    """Copy one cell at the wanted size (nearest pixel)."""
    sheet = _sheets[name]
    picture = image(size, size)
    offsets = [(2 * i + 1) * CELL // (2 * size) for i in range(size)]
    for y, source_y in enumerate(offsets):
        for x, source_x in enumerate(offsets):
            color = sheet.get_at((column * CELL + source_x,
                                  row * CELL + source_y))
            if color.a >= 128:
                picture.set_at((x, y), color)
    return picture


def hero(size: int, dx: int, dy: int, mouth: int) -> pygame.Surface:
    """Pip the frog looking in direction ``(dx, dy)``, mouth 0 to 2."""
    return _cell("hero", GAZES.index((dx, dy)), mouth, size)


def spirit(size: int, kind: int, frame: int, dx: int, dy: int,
           scared: int = 0) -> pygame.Surface:
    """A ghost: ``scared`` is 0 normal, 1 frightened, 2 blinking."""
    if scared:
        return _cell("scared", FLICKER[frame], scared - 1, size)
    return _cell("spirits", GAZES.index((dx, dy)),
                 kind * 3 + FLICKER[frame], size)


def berry(size: int) -> pygame.Surface:
    """The super-pacgum."""
    return _cell("berry", 0, 0, size)


def gum(size: int) -> pygame.Surface:
    """The pacgum."""
    return _cell("gum", 0, 0, size)


def star(surface: pygame.Surface, x: int, y: int, radius: int,
         tint: int) -> None:
    """Draw a sparkle centred on ``(x, y)``."""
    surface.blit(_cell("stars", tint, 0, 2 * radius),
                 (x - radius, y - radius))
