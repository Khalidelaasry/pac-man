"""Tiny drawing layer limited to what MLX offers.

pygame is used only for a window, images, writing pixels, copying an image
to another and reading events. Rectangles and text are built here.
"""

from typing import Dict, Tuple

import pygame

Color = Tuple[int, int, int]
KEY: Color = (255, 0, 255)  # transparent colour of sprites

# 5x7 bitmap font, one hexadecimal byte per row.
_GLYPHS = {
    "A": "0E11111F111111", "B": "1E11111E11111E", "C": "0E11101010110E",
    "D": "1E11111111111E", "E": "1F10101E10101F", "F": "1F10101E101010",
    "G": "0E11101713110F", "H": "1111111F111111", "I": "0E04040404040E",
    "J": "0702020202120C", "K": "11121418141211", "L": "1010101010101F",
    "M": "111B1515111111", "N": "11191513111111", "O": "0E11111111110E",
    "P": "1E11111E101010", "Q": "0E11111115120D", "R": "1E11111E141211",
    "S": "0F10100E01011E", "T": "1F040404040404", "U": "1111111111110E",
    "V": "11111111110A04", "W": "1111111515150A", "X": "11110A040A1111",
    "Y": "11110A04040404", "Z": "1F01020408101F", "0": "0E11131519110E",
    "1": "040C040404040E", "2": "0E11010204081F", "3": "1F02040201110E",
    "4": "02060A121F0202", "5": "1F101E0101110E", "6": "0608101E11110E",
    "7": "1F010204080808", "8": "0E11110E11110E", "9": "0E11110F01020C",
    " ": "00000000000000", "!": "04040404040004", "?": "0E110102040004",
    ".": "00000000000C0C", ",": "000000000C0408", ":": "000C0C000C0C00",
    "-": "0000001F000000", "+": "0004041F040400", "/": "00010204081000",
    "'": "0C040800000000", "(": "02040808080402", ")": "08040202020408",
    ">": "08040201020408", "<": "02040810080402", "=": "00001F001F0000",
    "_": "0000000000001F",
}


def image(width: int, height: int, color: Color = KEY) -> pygame.Surface:
    """Create an image; pixels left in ``KEY`` stay transparent."""
    surface = pygame.Surface((width, height))
    surface.fill(color)
    surface.set_colorkey(KEY)
    return surface


def rect(surface: pygame.Surface, color: Color, x: int, y: int,
         width: int, height: int) -> None:
    """Fill a rectangle of pixels."""
    if width > 0 and height > 0:
        surface.fill(color, (x, y, width, height))


class Text:
    """Render strings with the bitmap font, caching the images."""

    def __init__(self) -> None:
        """Start with an empty cache."""
        self._cache: Dict[Tuple[str, int, Color], pygame.Surface] = {}

    def render(self, text: str, scale: int, color: Color) -> pygame.Surface:
        """Return an image of the text.

        Args:
            text: Characters to draw; unknown ones show as '?'.
            scale: Size of one font pixel.
            color: Ink colour.
        """
        key = (text, scale, color)
        if key not in self._cache:
            if len(self._cache) > 500:
                self._cache.clear()
            result = image(max(1, len(text) * 6 * scale), 7 * scale)
            for index, char in enumerate(text.upper()):
                data = bytes.fromhex(_GLYPHS.get(char, _GLYPHS["?"]))
                for row, bits in enumerate(data):
                    for col in range(5):
                        if bits & (16 >> col):
                            rect(result, color, (index * 6 + col) * scale,
                                 row * scale, scale, scale)
            self._cache[key] = result
        return self._cache[key]

    def draw(self, target: pygame.Surface, text: str, x: int, y: int,
             scale: int = 2, color: Color = (255, 255, 255),
             align: str = "center") -> None:
        """Draw text anchored at ``x`` (left, center or right)."""
        picture = self.render(text, scale, color)
        width = picture.get_width() - scale
        if align == "center":
            x -= width // 2
        elif align == "right":
            x -= width
        target.blit(picture, (x, y))


class Canvas:
    """A fixed design size scaled and centred inside any window.

    Screens are laid out on ``WIDTH`` x ``HEIGHT``; every shape is drawn
    directly at the real resolution, so a large window stays sharp.
    """

    WIDTH, HEIGHT = 800, 720

    def __init__(self, target: pygame.Surface, text: Text) -> None:
        """Fit the design area into the window image."""
        self.target = target
        self.fonts = text
        width, height = target.get_size()
        self.k = max(0.1, min(width / self.WIDTH, height / self.HEIGHT))
        self.ox = round((width - self.WIDTH * self.k) / 2)
        self.oy = round((height - self.HEIGHT * self.k) / 2)

    def size(self, value: float) -> int:
        """Scale a length, never below one pixel."""
        return max(1, round(value * self.k))

    def point(self, x: float, y: float) -> Tuple[int, int]:
        """Window position of a design position."""
        return self.ox + round(x * self.k), self.oy + round(y * self.k)

    def fill(self, color: Color) -> None:
        """Paint the whole window."""
        self.target.fill(color)

    def rect(self, color: Color, x: float, y: float, width: float,
             height: float) -> None:
        """Fill a rectangle."""
        left, top = self.point(x, y)
        rect(self.target, color, left, top, self.size(width),
             self.size(height))

    def blit(self, picture: pygame.Surface, x: float, y: float) -> None:
        """Copy an already scaled image, top-left at a design position."""
        self.target.blit(picture, self.point(x, y))

    def text(self, text: str, x: float, y: float, scale: int = 2,
             color: Color = (255, 255, 255), align: str = "center") -> None:
        """Write text with the bitmap font."""
        left, top = self.point(x, y)
        self.fonts.draw(self.target, text, left, top, self.size(scale),
                        color, align)
