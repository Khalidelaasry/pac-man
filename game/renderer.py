"""Show a running game: maze, gums, characters and the top bar."""

import math
from typing import List, Tuple

import pygame

from game.maze import DIRECTIONS, Cell
from game.painter import HEIGHT, WIDTH, Painter
from game.world import DYING_TIME, Phase, World


HUD = 60
FOOTER = 44


class Grid:
    """Calculate the size and position of the maze."""

    def __init__(self, world: World) -> None:
        maze = world.maze
        room = HEIGHT - HUD - FOOTER

        tile_width = (WIDTH - 20) // maze.width
        tile_height = room // maze.height

        self.tile = min(tile_width, tile_height)

        self.left = (WIDTH - self.tile * maze.width) // 2
        self.top = HUD + (room - self.tile * maze.height) // 2

    def center(self, x: float, y: float) -> Tuple[float, float]:
        px = self.left + (x + 0.5) * self.tile
        py = self.top + (y + 0.5) * self.tile

        return px, py


def draw_game(painter: Painter, world: World, clock: float) -> None:
    """Draw all the elements of the game."""

    grid = Grid(world)

    draw_walls(painter, grid, world, clock)
    draw_gums(painter, grid, world, clock)
    draw_ghosts(painter, grid, world, clock)
    draw_hero(painter, grid, world, clock)

    if world.popup:
        x, y, points = world.popup
        px, py = grid.center(x, y)

        painter.text(str(points), px, py - 7, 2, "cyan")

    draw_top_bar(painter, world)
    draw_help_line(painter, world)


def wall_picture(world: World, cell: Cell) -> int:
    """Find the correct wall sprite."""

    result = 0

    for side in DIRECTIONS:
        if not world.maze.can_move(cell, side):
            result += side.bit

    return result


def draw_walls(painter: Painter, grid: Grid, world: World,
               clock: float) -> None:
    """Draw the walls of the maze."""

    flash = 0

    if world.phase == Phase.CLEARED:
        flash = int(clock * 6) % 2

    for y in range(world.maze.height):
        for x in range(world.maze.width):

            px, py = grid.center(x, y)
            column = wall_picture(world, (x, y))

            painter.centered(
                "walls", px, py, grid.tile, column, flash
            )


def draw_gums(painter: Painter, grid: Grid, world: World,
              clock: float) -> None:
    """Draw normal gums and animated berries."""

    gum_size = grid.tile * 0.22

    for x, y in world.pacgums:

        px, py = grid.center(x, y)

        painter.centered("gum", px, py, gum_size)

    berry_size = grid.tile * (0.8 + 0.15 * math.sin(clock * 7))

    for x, y in world.super_pacgums:

        px, py = grid.center(x, y)

        painter.centered("berry", px, py, berry_size)


def draw_ghosts(painter: Painter, grid: Grid, world: World,
                clock: float) -> None:
    """Draw the ghosts and their animations."""

    if world.phase == Phase.DYING and world.phase_left < 1.1:
        return

    for ghost in world.ghosts:

        # Draw stars when the ghost is dead.
        if not ghost.alive:

            home_x, home_y = ghost.home
            px, py = grid.center(home_x, home_y)

            radius = grid.tile / 7
            angle = clock * 4
            star_size = grid.tile / 8
            color = 2 + ghost.kind

            draw_circle_of_stars(
                painter, px, py, radius, angle,
                3, star_size, color
            )

            continue

        # Choose the ghost state.
        scared = 0

        if ghost.frightened:
            scared = 1

            if world.power_left < 2:
                if int(clock * 6) % 2:
                    scared = 2

        # Choose where the ghost is looking.
        face = ghost.facing

        if face:
            look = (face.dx, face.dy)
        else:
            look = (0, 0)

        # Calculate the ghost position and size.
        x, y = ghost.position
        px, py = grid.center(x, y)

        size = grid.tile * 0.95
        step = int(clock * 8)

        painter.ghost(
            px, py, size, ghost.kind, step, look, scared
        )


def draw_hero(painter: Painter, grid: Grid, world: World,
              clock: float) -> None:
    """Draw the hero and its animations."""

    player = world.player

    cell_x, cell_y = player.position
    x, y = grid.center(cell_x, cell_y)

    # Choose where the hero is looking.
    face = player.facing

    if face:
        look = (face.dx, face.dy)
    else:
        look = (0, 0)

    # Choose the mouth animation.
    mouth = 0

    if player.direction:

        frames = (0, 1, 2, 1)
        step = int(clock * 12) % 4

        mouth = frames[step]

    size = grid.tile * 0.98

    # Death animation.
    if world.phase == Phase.DYING:

        done = 1 - max(0.0, world.phase_left) / DYING_TIME

        size = size * max(0.0, 1 - done * 1.3)

        radius = done * grid.tile * 1.4
        angle = done * 3
        star_size = grid.tile / 5

        draw_circle_of_stars(
            painter, x, y, radius, angle,
            8, star_size, 0
        )

        mouth = 2

    # Invincibility animation.
    if world.cheats.invincible:

        radius = grid.tile * 0.6
        angle = clock * 5
        star_size = grid.tile / 6

        draw_circle_of_stars(
            painter, x, y, radius, angle,
            4, star_size, 1
        )

    # Draw the hero.
    if size >= 4:
        painter.hero(x, y, size, look, mouth)


def draw_circle_of_stars(painter: Painter, x: float, y: float,
                         radius: float, angle: float, count: int,
                         size: float, color: int) -> None:
    """Draw stars around a center point."""

    for i in range(count):

        star_angle = angle + i * math.tau / count

        offset = pygame.math.Vector2(radius, 0)

        offset.rotate_ip_rad(star_angle)

        px = x + offset.x
        py = y + offset.y

        painter.centered("stars", px, py, size, color)


def draw_top_bar(painter: Painter, world: World) -> None:
    """Display score, level, time and lives."""

    # Score.
    painter.text("SCORE", 90, 8, 2, "grey")
    painter.text(str(world.score), 90, 30, 3)

    # Level.
    current_level = world.level + 1
    total_levels = len(world.config.levels)

    level = f"{current_level}/{total_levels}"

    painter.text("LEVEL", 310, 8, 2, "grey")
    painter.text(level, 310, 30, 3)

    # Timer.
    painter.text("TIME", 510, 8, 2, "grey")

    time_left = math.ceil(world.time_left)

    color = "white"

    if world.time_left <= 10:
        color = "red"

    painter.text(str(time_left), 510, 30, 3, color)

    # Lives.
    painter.text("LIVES", 710, 8, 2, "grey")

    if world.lives <= 5:

        for i in range(world.lives):

            x = 723 - world.lives * 14 + i * 28

            painter.hero(x, 41, 26)

    else:

        painter.hero(683, 41, 26)

        lives = f"X{world.lives}"

        painter.text(lives, 726, 30, 3)


def draw_help_line(painter: Painter, world: World) -> None:
    """Show controls and active cheats."""

    # Normal mode.
    if not world.cheats.enabled:

        painter.text(
            "ESC: PAUSE    C: CHEAT MODE",
            WIDTH / 2, HEIGHT - 28, 2, "grey"
        )

        return

    # Cheat mode.
    switches = (
        ("GOD", world.cheats.invincible),
        ("FREEZE", world.cheats.freeze),
        ("BOOST", world.cheats.boost),
        ("NO TIMER", world.cheats.stop_time)
    )

    active_names: List[str] = []

    for name, on in switches:

        if on:
            active_names.append(name)

    active = " ".join(active_names)

    if not active:
        active = "NONE"

    painter.text(
        "CHEATS: I=GOD N=SKIP F=FREEZE L=+LIFE B=BOOST T=TIMER "
        "E=EDIBLE",
        WIDTH / 2, HEIGHT - 36, 1, "yellow"
    )

    painter.text(
        f"ACTIVE: {active}   (C TO CLOSE)",
        WIDTH / 2, HEIGHT - 20, 1, "yellow"
    )
