"""Draw on an 800 x 720 canvas, then scale the canvas to the window.

The rest of the code only uses canvas positions, so resizing the window
needs no special care anywhere else.
"""

import os
from typing import Dict, List, Tuple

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
    "berry": (1, 1),
    "gum": (1, 1),
}
COLORS = {
    "white": (255, 255, 255), "yellow": (255, 214, 64),
    "green": (112, 214, 70), "grey": (150, 140, 170),
    "red": (255, 80, 80), "cyan": (120, 240, 255),
    "purple": (130, 60, 150), "ember": (255, 94, 66),
    "dusk": (176, 108, 255), "frost": (92, 200, 255),
    "honey": (255, 190, 48),
}
BACKGROUND = (18, 10, 30)
# Order of the columns in hero.png and spirits.png.
LOOKS = ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))
# Which of the 3 flame pictures to show at each of the 4 animation steps.
FLAME = (1, 2, 1, 0)


class Painter:
    """Load the pictures once, then draw them on the canvas."""

    def __init__(self, folder: str = ASSETS) -> None:
        """Load every picture and cut it into cells.

        Args:
            folder: Directory holding the PNG files.

        Raises:
            ConfigError: If an image is missing or has the wrong size.
        """
        pygame.font.init()
        self.canvas = pygame.Surface((WIDTH, HEIGHT))
        self.fonts: Dict[int, pygame.font.Font] = {}
        # sheets[name][row][column] is one picture.
        self.sheets: Dict[str, List[List[pygame.Surface]]] = {}
        for name, (columns, rows) in SHEETS.items():
            path = os.path.join(folder, name + ".png")
            try:
                sheet = pygame.image.load(path)
            except (OSError, pygame.error) as error:
                raise ConfigError(f"cannot load image '{path}': {error}")
            if sheet.get_width() % columns or sheet.get_height() % rows:
                raise ConfigError(f"image '{path}' has the wrong size")
            w, h = sheet.get_width() // columns, sheet.get_height() // rows
            self.sheets[name] = [
                [sheet.subsurface((x * w, y * h, w, h))
                 for x in range(columns)] for y in range(rows)]

    def clear(self) -> None:
        """Start a new frame."""
        self.canvas.fill(BACKGROUND)

    def show(self, window: pygame.Surface) -> None:
        """Copy the canvas to the window, as big as possible."""
        area = self.canvas.get_rect().fit(window.get_rect())
        # Smooth when shrinking, sharp pixels when enlarging.
        resize = (pygame.transform.smoothscale if area.width < WIDTH
                  else pygame.transform.scale)
        window.fill(BACKGROUND)
        window.blit(resize(self.canvas, area.size), area)

    def box(self, x: int, y: int, width: int, height: int) -> None:
        """A dark box with a green border."""
        pygame.draw.rect(self.canvas, BACKGROUND, (x, y, width, height))
        pygame.draw.rect(self.canvas, COLORS["green"],
                         (x, y, width, height), 4)

    def centered(self, name: str, x: float, y: float, size: float,
                 column: int = 0, row: int = 0) -> None:
        """Show a square picture whose middle is at ``(x, y)``."""
        picture = pygame.transform.scale(self.sheets[name][row][column],
                                         (round(size), round(size)))
        self.canvas.blit(picture, picture.get_rect(center=(x, y)))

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
        """Write one line in capitals.

        Args:
            text: What to write.
            x: Left edge, middle or right edge, depending on ``align``.
            y: Top of the line.
            size: 1 is small, 11 is the title.
            color: A name from ``COLORS``.
            align: ``left``, ``center`` or ``right``.
        """
        # Big titles are drawn small, then enlarged: chunky retro letters.
        zoom = max(1, size // 2)
        height = max(16, size * 12 // zoom)
        if height not in self.fonts:
            self.fonts[height] = pygame.font.Font(None, height)
        small = self.fonts[height].render(text.upper(), False, COLORS[color])
        picture = pygame.transform.scale_by(small, zoom)
        rect = picture.get_rect(centery=round(y + size * 3.5))
        if align == "left":
            rect.left = round(x)
        elif align == "right":
            rect.right = round(x)
        else:
            rect.centerx = round(x)
        self.canvas.blit(picture, rect)
