"""Draw the maze, the actors and the HUD of a running game."""

import math
from typing import Optional

import pygame

from game import sprites
from game.gfx import Canvas, image, rect
from game.maze import DOWN, RIGHT, Maze
from game.world import DYING_TIME, Phase, World

WIDTH, HEIGHT = Canvas.WIDTH, Canvas.HEIGHT
HUD, FOOTER = 60, 44
BACKGROUND = (18, 10, 30)
FLOOR = (28, 17, 44)
WALL = (40, 196, 170)
WALL_FLASH = (250, 250, 250)
BLOCK = (112, 64, 150)
YELLOW = (255, 214, 64)
GREY = (150, 140, 170)


class Board:
    """Screen geometry and drawing of one world."""

    def __init__(self) -> None:
        """Create a renderer with nothing cached."""
        self.maze: Optional[Maze] = None
        self.walls = image(1, 1)
        self.flash = image(1, 1)
        self.tile = 16
        self.left = self.top = 0

    def _prepare(self, maze: Maze, canvas: Canvas) -> None:
        """Fit the maze to the window; redraw walls only when needed."""
        width, height = canvas.target.get_size()
        head, foot = canvas.size(HUD), canvas.size(FOOTER)
        tile = max(8, min((width - canvas.size(20)) // maze.width,
                          (height - head - foot - canvas.size(10))
                          // maze.height))
        self.left = (width - tile * maze.width) // 2
        self.top = head + (height - head - foot - tile * maze.height) // 2
        if maze is not self.maze or tile != self.tile:
            self.maze, self.tile = maze, tile
            self.walls = self._draw_walls(maze, WALL)
            self.flash = self._draw_walls(maze, WALL_FLASH)

    def _draw_walls(self, maze: Maze,
                    color: "tuple[int, int, int]") -> pygame.Surface:
        """Return an image of the maze."""
        t = self.tile
        thick = max(2, t // 7)
        half = thick // 2
        picture = image(t * maze.width + thick, t * maze.height + thick,
                        FLOOR)
        for y in range(maze.height):
            for x in range(maze.width):
                px, py = x * t, y * t
                if maze.grid[y][x] & 15 == 15:
                    rect(picture, BLOCK, px + thick, py + thick,
                         t - thick, t - thick)
        for y in range(maze.height):
            for x in range(maze.width):
                px, py = x * t, y * t
                if y == 0:
                    rect(picture, color, px, 0, t + thick, thick)
                if x == 0:
                    rect(picture, color, 0, py, thick, t + thick)
                if not maze.can_move((x, y), DOWN):
                    rect(picture, color, px, py + t, thick, thick)
                    rect(picture, color, px + t, py + t, thick, thick)
                    rect(picture, color, px + half, py + t, t, thick)
                if not maze.can_move((x, y), RIGHT):
                    rect(picture, color, px + t, py + half, thick, t)
        return picture

    def center(self, x: float, y: float) -> "tuple[int, int]":
        """Screen position of the centre of a cell."""
        half = self.tile / 2.0
        return (round(self.left + x * self.tile + half),
                round(self.top + y * self.tile + half))

    def _sprite(self, screen: pygame.Surface, picture: pygame.Surface,
                x: float, y: float) -> None:
        """Blit a sprite centred on a cell position."""
        cx, cy = self.center(x, y)
        screen.blit(picture, (cx - picture.get_width() // 2,
                              cy - picture.get_height() // 2))

    def draw(self, canvas: Canvas, world: World, clock: float) -> None:
        """Draw the whole game view.

        Args:
            canvas: Scaled window.
            world: Game to show.
            clock: Seconds of animation time.
        """
        self._prepare(world.maze, canvas)
        screen = canvas.target
        screen.fill(BACKGROUND)
        flash = world.phase == Phase.CLEARED and int(clock * 6) % 2
        screen.blit(self.flash if flash else self.walls,
                    (self.left, self.top))
        dot = sprites.gum(max(3, round(self.tile * 0.22)))
        for x, y in world.pacgums:
            self._sprite(screen, dot, x, y)
        pulse = 0.8 + 0.15 * math.sin(clock * 7)
        for x, y in world.super_pacgums:
            self._sprite(screen, sprites.berry(int(self.tile * pulse)), x, y)
        self._draw_ghosts(screen, world, clock)
        self._draw_player(screen, world, clock)
        if world.popup:
            px, py, points = world.popup
            cx, cy = self.center(px, py)
            canvas.fonts.draw(screen, str(points), cx, cy - canvas.size(7),
                              canvas.size(2), (120, 240, 255))
        self._draw_hud(canvas, world)

    def _draw_ghosts(self, screen: pygame.Surface, world: World,
                     clock: float) -> None:
        """Draw living ghosts and mark where eaten ones return."""
        if world.phase == Phase.DYING and world.phase_left < 1.1:
            return
        size = int(self.tile * 0.95)
        frame = int(clock * 8) % 4
        for ghost in world.ghosts:
            if not ghost.alive:
                # Small embers show where and when it will come back.
                cx, cy = self.center(*ghost.home)
                for i in range(3):
                    angle = clock * 4 + i * 2.1
                    sprites.star(screen,
                                 cx + round(math.cos(angle) * self.tile / 7),
                                 cy + round(math.sin(angle) * self.tile / 7),
                                 max(2, self.tile // 18),
                                 sprites.SPIRIT_STAR + ghost.kind)
                continue
            scared = 0
            if ghost.frightened:
                blink = world.power_left < 2 and int(clock * 6) % 2
                scared = 2 if blink else 1
            face = ghost.facing
            picture = sprites.spirit(
                size, ghost.kind, frame, face.dx if face else 0,
                face.dy if face else 0, scared)
            self._sprite(screen, picture, *ghost.position)

    def _draw_player(self, screen: pygame.Surface, world: World,
                     clock: float) -> None:
        """Draw the hero, with death and invincibility effects."""
        player = world.player
        x, y = player.position
        face = player.facing
        dx, dy = (face.dx, face.dy) if face else (0, 0)
        size = int(self.tile * 0.98)
        mouth = (0, 1, 2, 1)[int(clock * 12) % 4] if player.direction else 0
        if world.phase == Phase.DYING:
            progress = 1 - max(0.0, world.phase_left) / DYING_TIME
            size = int(size * max(0.0, 1 - progress * 1.3))
            cx, cy = self.center(x, y)
            for i in range(8):
                angle = i * math.pi / 4 + progress * 3
                reach = progress * self.tile * 1.4
                sprites.star(screen, cx + round(math.cos(angle) * reach),
                             cy + round(math.sin(angle) * reach),
                             max(4, self.tile // 10),
                             sprites.GREEN_STAR)
            mouth = 2
        if world.cheats.invincible:
            cx, cy = self.center(x, y)
            for i in range(4):
                angle = clock * 5 + i * math.pi / 2
                sprites.star(
                    screen, cx + round(math.cos(angle) * self.tile * 0.6),
                    cy + round(math.sin(angle) * self.tile * 0.6),
                    max(3, self.tile // 14), sprites.GOLD_STAR)
        if size >= 4:
            self._sprite(screen, sprites.hero(size, dx, dy, mouth), x, y)

    def _draw_hud(self, canvas: Canvas, world: World) -> None:
        """Draw score, level, time, lives and the key help."""
        for label, value, x in (
                ("SCORE", str(world.score), 90),
                ("LEVEL", f"{world.level + 1}/{len(world.config.levels)}",
                 310),
                ("TIME", str(math.ceil(world.time_left)), 510)):
            canvas.text(label, x, 8, 2, GREY)
            urgent = label == "TIME" and world.time_left <= 10
            canvas.text(value, x, 30, 3,
                        (255, 80, 80) if urgent else (255, 255, 255))
        canvas.text("LIVES", 710, 8, 2, GREY)
        icon = sprites.hero(canvas.size(26), 0, 0, 0)
        if world.lives <= 5:
            for i in range(world.lives):
                canvas.blit(icon, 710 - world.lives * 14 + i * 28, 28)
        else:
            canvas.blit(icon, 670, 28)
            canvas.text(f"X{world.lives}", 726, 30, 3)
        if world.cheats.enabled:
            flags = [name for name, on in (
                ("GOD", world.cheats.invincible),
                ("FREEZE", world.cheats.freeze),
                ("BOOST", world.cheats.boost),
                ("NO TIMER", world.cheats.stop_time)) if on]
            canvas.text("CHEATS: I=GOD N=SKIP F=FREEZE L=+LIFE B=BOOST "
                        "T=TIMER E=EDIBLE", WIDTH // 2, HEIGHT - 36, 1,
                        YELLOW)
            canvas.text("ACTIVE: " + (" ".join(flags) or "NONE")
                        + "   (C TO CLOSE)", WIDTH // 2, HEIGHT - 20, 1,
                        YELLOW)
        else:
            canvas.text("ESC: PAUSE    C: CHEAT MODE", WIDTH // 2,
                        HEIGHT - 28, 2, GREY)
