"""Show a running game: maze, gums, characters and the top bar."""

import math
from typing import Tuple

from game.maze import DIRECTIONS, Cell
from game.painter import HEIGHT, WIDTH, Painter
from game.world import DYING_TIME, Phase, World

HUD, FOOTER = 60, 44  # room kept above and below the maze


class Grid:
    """Where the maze cells are on the screen."""

    def __init__(self, world: World) -> None:
        """Choose the biggest cell size that fits, and center the maze."""
        maze = world.maze
        room = HEIGHT - HUD - FOOTER
        self.tile = min((WIDTH - 20) // maze.width, room // maze.height)
        self.left = (WIDTH - self.tile * maze.width) // 2
        self.top = HUD + (room - self.tile * maze.height) // 2

    def center(self, x: float, y: float) -> Tuple[float, float]:
        """Screen position of the middle of a cell."""
        return (self.left + (x + 0.5) * self.tile,
                self.top + (y + 0.5) * self.tile)


def draw_game(painter: Painter, world: World, clock: float) -> None:
    """Show everything, from the back to the front.

    Args:
        painter: Places the images.
        world: The game to show.
        clock: Seconds, used to animate.
    """
    grid = Grid(world)
    draw_walls(painter, grid, world, clock)
    draw_gums(painter, grid, world, clock)
    draw_ghosts(painter, grid, world, clock)
    draw_hero(painter, grid, world, clock)
    if world.popup:  # points of a ghost just eaten
        x, y, points = world.popup
        px, py = grid.center(x, y)
        painter.text(str(points), px, py - 7, 2, "cyan")
    draw_top_bar(painter, world)
    draw_help_line(painter, world)


def wall_picture(world: World, cell: Cell) -> int:
    """Column of walls.png: the sum of the bits of the closed sides."""
    return sum(side.bit for side in DIRECTIONS
               if not world.maze.can_move(cell, side))


def draw_walls(painter: Painter, grid: Grid, world: World,
               clock: float) -> None:
    """One wall image per cell; they flash when the maze is cleared."""
    flash = int(world.phase == Phase.CLEARED and int(clock * 6) % 2)
    for y in range(world.maze.height):
        for x in range(world.maze.width):
            painter.image("walls", grid.left + x * grid.tile,
                          grid.top + y * grid.tile, grid.tile, grid.tile,
                          wall_picture(world, (x, y)), flash)


def draw_gums(painter: Painter, grid: Grid, world: World,
              clock: float) -> None:
    """Small gums, and berries that grow and shrink."""
    for x, y in world.pacgums:
        painter.centered("gum", *grid.center(x, y), grid.tile * 0.22)
    size = grid.tile * (0.8 + 0.15 * math.sin(clock * 7))
    for x, y in world.super_pacgums:
        painter.centered("berry", *grid.center(x, y), size)


def draw_ghosts(painter: Painter, grid: Grid, world: World,
                clock: float) -> None:
    """Living ghosts, and sparkles where eaten ones will come back."""
    if world.phase == Phase.DYING and world.phase_left < 1.1:
        return
    for ghost in world.ghosts:
        if not ghost.alive:
            x, y = grid.center(*ghost.home)
            draw_circle_of_stars(painter, x, y, grid.tile / 7, clock * 4, 3,
                                 grid.tile / 8, 2 + ghost.kind)
            continue
        scared = 0
        if ghost.frightened:
            blinking = world.power_left < 2 and int(clock * 6) % 2
            scared = 2 if blinking else 1
        face = ghost.facing
        look = (face.dx, face.dy) if face else (0, 0)
        painter.ghost(*grid.center(*ghost.position), grid.tile * 0.95,
                      ghost.kind, int(clock * 8), look, scared)


def draw_hero(painter: Painter, grid: Grid, world: World,
              clock: float) -> None:
    """The frog, its death animation and its invincibility stars."""
    player = world.player
    x, y = grid.center(*player.position)
    face = player.facing
    look = (face.dx, face.dy) if face else (0, 0)
    mouth = (0, 1, 2, 1)[int(clock * 12) % 4] if player.direction else 0
    size = grid.tile * 0.98
    if world.phase == Phase.DYING:
        done = 1 - max(0.0, world.phase_left) / DYING_TIME  # 0 to 1
        size *= max(0.0, 1 - done * 1.3)  # shrinks away
        draw_circle_of_stars(painter, x, y, done * grid.tile * 1.4, done * 3,
                             8, grid.tile / 5, 0)
        mouth = 2
    if world.cheats.invincible:
        draw_circle_of_stars(painter, x, y, grid.tile * 0.6, clock * 5, 4,
                             grid.tile / 6, 1)
    if size >= 4:
        painter.hero(x, y, size, look, mouth)


def draw_circle_of_stars(painter: Painter, x: float, y: float,
                         radius: float, angle: float, count: int,
                         size: float, color: int) -> None:
    """Spread ``count`` stars around a point.

    ``color`` is a column of stars.png: 0 green, 1 gold, 2 to 5 ghosts.
    """
    for i in range(count):
        turn = angle + i * 2 * math.pi / count
        painter.centered("stars", x + math.cos(turn) * radius,
                         y + math.sin(turn) * radius, size, color)


def draw_top_bar(painter: Painter, world: World) -> None:
    """Score, level, time and lives."""
    painter.text("SCORE", 90, 8, 2, "grey")
    painter.text(str(world.score), 90, 30, 3)
    painter.text("LEVEL", 310, 8, 2, "grey")
    painter.text(f"{world.level + 1}/{len(world.config.levels)}", 310, 30, 3)
    painter.text("TIME", 510, 8, 2, "grey")
    painter.text(str(math.ceil(world.time_left)), 510, 30, 3,
                 "red" if world.time_left <= 10 else "white")
    painter.text("LIVES", 710, 8, 2, "grey")
    if world.lives <= 5:
        for i in range(world.lives):
            painter.hero(723 - world.lives * 14 + i * 28, 41, 26)
    else:
        painter.hero(683, 41, 26)
        painter.text(f"X{world.lives}", 726, 30, 3)


def draw_help_line(painter: Painter, world: World) -> None:
    """Keys reminder, or the cheat list when cheat mode is on."""
    if not world.cheats.enabled:
        painter.text("ESC: PAUSE    C: CHEAT MODE", WIDTH / 2, HEIGHT - 28,
                     2, "grey")
        return
    switches = (("GOD", world.cheats.invincible),
                ("FREEZE", world.cheats.freeze),
                ("BOOST", world.cheats.boost),
                ("NO TIMER", world.cheats.stop_time))
    active = " ".join(name for name, on in switches if on) or "NONE"
    painter.text("CHEATS: I=GOD N=SKIP F=FREEZE L=+LIFE B=BOOST T=TIMER "
                 "E=EDIBLE", WIDTH / 2, HEIGHT - 36, 1, "yellow")
    painter.text(f"ACTIVE: {active}   (C TO CLOSE)", WIDTH / 2,
                 HEIGHT - 20, 1, "yellow")
