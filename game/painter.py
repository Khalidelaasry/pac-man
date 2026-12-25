"""Put the images of ``assets/`` on the window. Nothing else draws.

All positions are given on a fixed 800 x 720 screen. The painter scales
them to the real window size, so the rest of the code never thinks about it.

MLX cannot resize an image, so :meth:`Painter._resized` copies the pixels
one by one and remembers the result. The only picture operation on the
window is ``blit``, the twin of ``mlx_put_image_to_window``.
"""

import os
from typing import Dict, Tuple

import pygame

from game.config import ConfigError

WIDTH, HEIGHT = 800, 720
ASSETS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")

# Every image is a grid of equal cells: name -> (columns, rows).
SHEETS = {
    "hero": (5, 3),      # column: where it looks, row: mouth opening
    "spirits": (5, 12),  # column: where it looks, row: ghost and flame
    "scared": (3, 2),    # column: flame, row: pale or blinking
    "walls": (16, 2),    # column: which sides are closed, row: flashing
    "stars": (6, 1),     # column: colour
    "font": (52, 11),    # column: character, row: colour
    "berry": (1, 1),
    "gum": (1, 1),
    "banner": (1, 1),
    "pause_box": (1, 1),
    "name_box": (1, 1),
    "background": (1, 1),
}
# Order of the characters and colours inside font.png.
CHARACTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 !?.,:-+/'()><=_"
COLORS = ("white", "yellow", "green", "grey", "red", "cyan", "purple",
          "ember", "dusk", "frost", "honey")
# Order of the columns in hero.png and spirits.png.
LOOKS = ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))
# Which of the 3 flame pictures to show at each of the 4 animation steps.
FLAME = (1, 2, 1, 0)


class Painter:
    """Load the images once, then place them on the window."""

    def __init__(self, window: pygame.Surface,
                 folder: str = ASSETS) -> None:
        """Load every image.

        Args:
            window: Where the images are shown.
            folder: Directory holding the PNG files.

        Raises:
            ConfigError: If an image is missing or has the wrong size.
        """
        self.sheets: Dict[str, pygame.Surface] = {}
        self.cache: Dict[Tuple[str, int, int, int, int], pygame.Surface] = {}
        for name, (columns, rows) in SHEETS.items():
            path = os.path.join(folder, name + ".png")
            try:
                sheet = pygame.image.load(path)
            except (OSError, pygame.error) as error:
                raise ConfigError(f"cannot load image '{path}': {error}")
            if sheet.get_width() % columns or sheet.get_height() % rows:
                raise ConfigError(f"image '{path}' has the wrong size")
            self.sheets[name] = sheet
        self.fit(window)

    def fit(self, window: pygame.Surface) -> None:
        """Use this window: compute the zoom that keeps the shape."""
        width, height = window.get_size()
        self.window = window
        self.zoom = max(0.1, min(width / WIDTH, height / HEIGHT))
        self.left = round((width - WIDTH * self.zoom) / 2)
        self.top = round((height - HEIGHT * self.zoom) / 2)

    def clear(self) -> None:
        """Cover the whole window with copies of the background picture."""
        width, height = self.window.get_size()
        tile = self.sheets["background"]
        for x in range(0, width, tile.get_width()):
            for y in range(0, height, tile.get_height()):
                self.window.blit(tile, (x, y))

    def image(self, name: str, x: float, y: float, width: float,
              height: float, column: int = 0, row: int = 0) -> None:
        """Show one cell of an image in a rectangle of the screen."""
        x1 = self.left + round(x * self.zoom)
        y1 = self.top + round(y * self.zoom)
        x2 = self.left + round((x + width) * self.zoom)
        y2 = self.top + round((y + height) * self.zoom)
        picture = self._resized(name, column, row, max(1, x2 - x1),
                                max(1, y2 - y1))
        self.window.blit(picture, (x1, y1))

    def centered(self, name: str, x: float, y: float, size: float,
                 column: int = 0, row: int = 0) -> None:
        """Show a square image whose middle is at ``(x, y)``."""
        self.image(name, x - size / 2, y - size / 2, size, size, column, row)

    def hero(self, x: float, y: float, size: float,
             look: Tuple[int, int] = (0, 0), mouth: int = 0) -> None:
        """Show the frog. ``mouth`` goes from 0 (closed) to 2."""
        self.centered("hero", x, y, size, LOOKS.index(look), mouth)

    def ghost(self, x: float, y: float, size: float, kind: int, step: int,
              look: Tuple[int, int] = (0, 0), scared: int = 0) -> None:
        """Show a ghost.

        Args:
            x: Middle of the picture.
            y: Middle of the picture.
            size: Width and height.
            kind: Which of the four ghosts, 0 to 3.
            step: Animation counter.
            look: Where the eyes point.
            scared: 0 normal, 1 frightened, 2 blinking.
        """
        flame = FLAME[step % 4]
        if scared:
            self.centered("scared", x, y, size, flame, scared - 1)
        else:
            self.centered("spirits", x, y, size, LOOKS.index(look),
                          kind * 3 + flame)

    def text(self, text: str, x: float, y: float, size: int = 2,
             color: str = "white", align: str = "center") -> None:
        """Write with the letters of font.png.

        Args:
            text: What to write; unknown characters show as '?'.
            x: Left edge, middle or right edge, depending on ``align``.
            y: Top of the letters.
            size: How many screen pixels one font pixel takes.
            color: A name from ``COLORS``.
            align: ``left``, ``center`` or ``right``.
        """
        dot = max(1, round(size * self.zoom))
        width = len(text) * 6 * dot - dot
        left = self.left + round(x * self.zoom)
        top = self.top + round(y * self.zoom)
        if align == "center":
            left -= width // 2
        elif align == "right":
            left -= width
        for index, char in enumerate(text.upper()):
            column = CHARACTERS.find(char if char in CHARACTERS else "?")
            letter = self._resized("font", column, COLORS.index(color),
                                   6 * dot, 7 * dot)
            self.window.blit(letter, (left + index * 6 * dot, top))

    def _resized(self, name: str, column: int, row: int, width: int,
                 height: int) -> pygame.Surface:
        """One cell of a sheet at the wanted size (nearest pixel)."""
        key = (name, column, row, width, height)
        if key in self.cache:
            return self.cache[key]
        if len(self.cache) > 3000:  # many sizes after resizing a lot
            self.cache.clear()
        sheet = self.sheets[name]
        columns, rows = SHEETS[name]
        cell_width = sheet.get_width() // columns
        cell_height = sheet.get_height() // rows
        picture = pygame.Surface((width, height), pygame.SRCALPHA)
        for y in range(height):
            source_y = row * cell_height + y * cell_height // height
            for x in range(width):
                source_x = column * cell_width + x * cell_width // width
                picture.set_at((x, y), sheet.get_at((source_x, source_y)))
        self.cache[key] = picture
        return picture
