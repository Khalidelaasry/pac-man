"""Rules of one game session, independent from any graphics."""

import random
from enum import Enum, auto
from typing import List, Optional, Set, Tuple

from game.config import Config
from game.entities import Ghost, Player
from game.maze import Cell, Direction, Maze, build_maze

PLAYER_SPEED = 5.0
READY_TIME = 2.0
DYING_TIME = 1.6
CLEAR_TIME = 2.0
EAT_PAUSE = 0.45
TOUCH = 0.6
STEP = 1.0 / 120.0
# Alternating scatter / chase periods, then chase for ever.
WAVES = (6.0, 20.0, 6.0, 20.0, 4.0, 20.0, 4.0)


class Phase(Enum):
    """Stages of a session."""

    READY = auto()
    PLAYING = auto()
    DYING = auto()
    CLEARED = auto()
    OVER = auto()
    WON = auto()


class Cheats:
    """Switches available to a peer reviewer."""

    def __init__(self) -> None:
        """Start with every cheat off."""
        self.enabled = False
        self.invincible = False
        self.freeze = False
        self.boost = False
        self.stop_time = False

    def clear(self) -> None:
        """Turn all effects off."""
        self.invincible = self.freeze = False
        self.boost = self.stop_time = False


class World:
    """Score, lives, levels, collisions and ghost behaviour."""

    def __init__(self, config: Config) -> None:
        """Start a new game on level 1.

        Args:
            config: Validated settings.

        Raises:
            MazeError: If the first maze cannot be generated.
        """
        self.config = config
        self.cheats = Cheats()
        self.random = random.Random()
        self.score = 0
        self.lives = config.lives
        self.level = 0
        self.popup: Optional[Tuple[float, float, int]] = None
        self.load_level(0)

    def load_level(self, index: int) -> None:
        """Generate a level and put everything in place.

        Args:
            index: Zero-based level number.
        """
        settings = self.config.levels[index]
        # Only level 1 uses the fixed seed; 0 asks for a random maze.
        seed = self.config.seed if index == 0 else 0
        maze: Maze = build_maze(settings.width, settings.height, seed)
        self.maze = maze
        self.level = index
        self.time_left = float(settings.max_time)
        self.player = Player(maze.start)
        self.ghosts: List[Ghost] = [
            Ghost(corner, kind) for kind, corner in enumerate(maze.corners)]
        self.super_pacgums: Set[Cell] = set(maze.corners) - {maze.start}
        free = [c for c in maze.cells
                if c != maze.start and c not in self.super_pacgums]
        wanted = self.config.pacgum
        if wanted > len(free):
            print(f"[game] level {index + 1} only fits {len(free)} pacgums")
        if 0 < wanted < len(free):
            picker = random.Random(seed or None)
            free = picker.sample(free, wanted)
        self.pacgums: Set[Cell] = set(free)
        self.reset_positions()

    def reset_positions(self) -> None:
        """Send every actor home and show the 'ready' pause."""
        self.player.reset()
        for ghost in self.ghosts:
            ghost.reset()
            ghost.release = ghost.kind * 1.5
        self.power_left = 0.0
        self.combo = 0
        self.pause_left = 0.0
        self.popup = None
        self.wave = 0
        self.wave_left = WAVES[0]
        self.phase = Phase.READY
        self.phase_left = READY_TIME

    def steer(self, direction: Direction) -> None:
        """Forward an arrow key to the player."""
        if self.phase in (Phase.READY, Phase.PLAYING):
            self.player.steer(direction)

    def update(self, elapsed: float) -> None:
        """Advance the game.

        Args:
            elapsed: Seconds since the last call.
        """
        remaining = min(max(elapsed, 0.0), 0.1)
        while remaining > 1e-9:
            step = min(STEP, remaining)
            remaining -= step
            self._tick(step)

    def _tick(self, dt: float) -> None:
        """Advance by one small fixed step."""
        if self.phase in (Phase.OVER, Phase.WON):
            return
        if self.phase != Phase.PLAYING:
            self._wait(dt)  # ready, dying or cleared animation
        elif self.pause_left > 0:
            self._freeze_after_eating(dt)
        else:
            self._play(dt)

    def _wait(self, dt: float) -> None:
        """Count down an animation, then move to what follows it."""
        self.phase_left -= dt
        if self.phase_left <= 0:
            self._end_phase()

    def _freeze_after_eating(self, dt: float) -> None:
        """Short stop that lets the player read the ghost points."""
        self.pause_left -= dt
        if self.pause_left <= 0:
            self.popup = None

    def _play(self, dt: float) -> None:
        """Move everyone once. The phase can change at any step."""
        if not self.cheats.stop_time:
            self.time_left -= dt
            if self.time_left <= 0:
                self.time_left = 0.0
                self._lose_life()
                return
        self._update_timers(dt)
        speed = PLAYER_SPEED * (1.7 if self.cheats.boost else 1.0)
        self.player.advance(self.maze, speed * dt)
        self._eat()
        if self.phase != Phase.PLAYING:  # that was the last gum
            return
        self._collide()
        if self.phase == Phase.PLAYING and not self.cheats.freeze:
            for ghost in self.ghosts:
                self._move_ghost(ghost, dt)
            self._collide()

    def _end_phase(self) -> None:
        """Leave a timed phase."""
        if self.phase == Phase.READY:
            self.phase = Phase.PLAYING
        elif self.phase == Phase.DYING:
            if self.lives <= 0:
                self.phase = Phase.OVER
                return
            if self.time_left <= 0:
                self.time_left = float(
                    self.config.levels[self.level].max_time)
            self.reset_positions()
        elif self.phase == Phase.CLEARED:
            if self.level + 1 >= len(self.config.levels):
                self.phase = Phase.WON
            else:
                self.load_level(self.level + 1)

    def _update_timers(self, dt: float) -> None:
        """Count down the power pellet and the scatter/chase waves."""
        if self.power_left > 0:
            self.power_left -= dt
            if self.power_left <= 0:
                for ghost in self.ghosts:
                    ghost.frightened = False
        elif self.wave < len(WAVES):
            self.wave_left -= dt
            if self.wave_left <= 0:
                self.wave += 1
                if self.wave < len(WAVES):
                    self.wave_left = WAVES[self.wave]
                for ghost in self.ghosts:
                    ghost.turn_back()

    @property
    def scattering(self) -> bool:
        """True while ghosts head back to their corners."""
        return self.wave < len(WAVES) and self.wave % 2 == 0

    def _eat(self) -> None:
        """Eat whatever is under the player."""
        x, y = self.player.position
        cell = (round(x), round(y))
        if cell in self.pacgums:
            self.pacgums.remove(cell)
            self.score += self.config.points_per_pacgum
        elif cell in self.super_pacgums:
            self.super_pacgums.remove(cell)
            self.score += self.config.points_per_super_pacgum
            self.frighten()
        if not self.pacgums and not self.super_pacgums:
            self.clear_level()

    def frighten(self) -> None:
        """Make the living ghosts edible for a while."""
        self.power_left = max(3.0, self.config.power_time - self.level * 0.4)
        self.combo = 0
        for ghost in self.ghosts:
            if ghost.alive:
                ghost.frightened = True
                ghost.turn_back()

    def _target(self, ghost: Ghost) -> Cell:
        """Choose the cell a ghost is heading for."""
        px, py = self.player.position
        player = self.maze.nearest(px, py)
        if ghost.frightened:
            return player
        if self.scattering:
            return ghost.home
        facing = self.player.facing
        dx, dy = (facing.dx, facing.dy) if facing else (0, 0)
        if ghost.kind == 1:  # ambusher: aim ahead of the player
            return self.maze.nearest(player[0] + 4 * dx, player[1] + 4 * dy)
        if ghost.kind == 2:  # flanker: mirror the first ghost
            gx, gy = self.ghosts[0].position
            return self.maze.nearest(2 * (player[0] + 2 * dx) - gx,
                                     2 * (player[1] + 2 * dy) - gy)
        if ghost.kind == 3:  # shy: retreats when it gets close
            here = self.maze.distances(player).get(ghost.cell, 0)
            return player if here > 6 else ghost.home
        return player  # hunter

    def _ghost_speed(self, ghost: Ghost) -> float:
        """Ghosts get faster with levels and slower when frightened."""
        if ghost.frightened:
            return 2.6
        return min(4.8, 3.8 + 0.12 * self.level)

    def _move_ghost(self, ghost: Ghost, dt: float) -> None:
        """Respawn, release or move one ghost."""
        if not ghost.alive:
            ghost.respawn -= dt
            return
        if ghost.release > 0:
            ghost.release -= dt
            return
        if ghost.direction is None:
            ghost.target = self._target(ghost)
            # A ghost already sitting on its target would circle tightly.
            ghost.wander = (not ghost.frightened
                            and ghost.cell == ghost.target)
            if not ghost.frightened and self.random.random() < 0.08:
                ghost.wander = True
        ghost.advance(self.maze, self._ghost_speed(ghost) * dt)

    def _collide(self) -> None:
        """Resolve contacts between the player and ghosts."""
        px, py = self.player.position
        for ghost in self.ghosts:
            gx, gy = ghost.position
            if not ghost.alive or abs(px - gx) + abs(py - gy) >= TOUCH:
                continue
            if ghost.frightened:
                self._eat_ghost(ghost)
            elif not self.cheats.invincible:
                self._lose_life()
                return

    def _eat_ghost(self, ghost: Ghost) -> None:
        """Score a frightened ghost and schedule its return."""
        points = self.config.points_per_ghost
        if self.config.ghost_combo:
            points *= 2 ** min(self.combo, 3)
        self.combo += 1
        self.score += points
        x, y = ghost.position
        self.popup = (x, y, points)
        self.pause_left = EAT_PAUSE
        ghost.reset()
        ghost.respawn = float(self.config.ghost_respawn_time)

    def _lose_life(self) -> None:
        """Start the death animation."""
        self.lives -= 1
        self.phase = Phase.DYING
        self.phase_left = DYING_TIME

    def clear_level(self) -> None:
        """Finish the current level."""
        self.pacgums.clear()
        self.super_pacgums.clear()
        self.phase = Phase.CLEARED
        self.phase_left = CLEAR_TIME
