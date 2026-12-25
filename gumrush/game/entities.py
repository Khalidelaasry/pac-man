"""Moving actors: the player and the ghosts."""

from typing import Optional, Tuple

from game.maze import Cell, Direction, Maze, opposite


class Actor:
    """Something that walks from cell to cell."""

    def __init__(self, home: Cell) -> None:
        """Place the actor on its home cell.

        Args:
            home: Cell used at start and after a respawn.
        """
        self.home = home
        self.cell = home
        self.direction: Optional[Direction] = None
        self.progress = 0.0
        self.facing: Optional[Direction] = None

    def reset(self) -> None:
        """Return to the home cell and stop."""
        self.cell = self.home
        self.direction = None
        self.progress = 0.0

    @property
    def position(self) -> Tuple[float, float]:
        """Exact position in cell units."""
        x, y = self.cell
        if self.direction is None:
            return float(x), float(y)
        return (x + self.direction.dx * self.progress,
                y + self.direction.dy * self.progress)

    def turn_back(self) -> None:
        """Reverse immediately, even between two cells."""
        if self.direction is None:
            return
        self.cell = (self.cell[0] + self.direction.dx,
                     self.cell[1] + self.direction.dy)
        self.progress = 1.0 - self.progress
        self.direction = opposite(self.direction)
        self.facing = self.direction

    def choose(self, maze: Maze) -> Optional[Direction]:
        """Pick the next direction from a cell centre."""
        raise NotImplementedError

    def advance(self, maze: Maze, distance: float) -> None:
        """Walk a distance, choosing a direction at each cell centre.

        Args:
            maze: Current level walls.
            distance: Length to travel, in cells.
        """
        while distance > 1e-9:
            if self.direction is None:
                self.direction = self.choose(maze)
                if self.direction is None:
                    return
                self.facing = self.direction
            step = min(distance, 1.0 - self.progress)
            self.progress += step
            distance -= step
            if self.progress >= 1.0 - 1e-9:
                self.cell = (self.cell[0] + self.direction.dx,
                             self.cell[1] + self.direction.dy)
                self.progress = 0.0
                self.direction = None


class Player(Actor):
    """The hero steered by the keyboard."""

    def __init__(self, home: Cell) -> None:
        """Create the player with no pending input."""
        super().__init__(home)
        self.wanted: Optional[Direction] = None
        self.last: Optional[Direction] = None

    def reset(self) -> None:
        """Respawn and forget buffered input."""
        super().reset()
        self.wanted = None
        self.last = None
        self.facing = None

    def steer(self, direction: Direction) -> None:
        """Buffer the requested direction.

        Args:
            direction: Latest arrow pressed.
        """
        self.wanted = direction
        if self.direction and direction == opposite(self.direction):
            self.turn_back()
            self.last = self.direction

    def choose(self, maze: Maze) -> Optional[Direction]:
        """Take the buffered turn if open, else keep going."""
        for option in (self.wanted, self.last):
            if option and maze.can_move(self.cell, option):
                self.last = option
                return option
        return None


class Ghost(Actor):
    """An enemy heading for a target chosen by the level."""

    def __init__(self, home: Cell, kind: int) -> None:
        """Create a ghost.

        Args:
            home: Corner where it spawns.
            kind: 0 to 3, selects behaviour and colour.
        """
        super().__init__(home)
        self.kind = kind
        self.target: Cell = home
        self.frightened = False
        self.respawn = 0.0
        self.release = 0.0
        self.wander = False

    def reset(self) -> None:
        """Go home, alive and calm."""
        super().reset()
        self.frightened = False
        self.respawn = 0.0
        self.facing = None
        self.wander = False

    @property
    def alive(self) -> bool:
        """False while waiting to respawn after being eaten."""
        return self.respawn <= 0

    def choose(self, maze: Maze) -> Optional[Direction]:
        """Approach (or flee) the target without turning back."""
        options = maze.moves(self.cell)
        if len(options) > 1 and self.facing is not None:
            back = opposite(self.facing)
            options = [d for d in options if d != back]
        if not options:
            return None
        if self.wander:
            # Deterministic pseudo-random pick keeps tests repeatable.
            seed = self.cell[0] * 7 + self.cell[1] * 13 + self.kind
            return options[seed % len(options)]
        distances = maze.distances(self.target)

        def score(direction: Direction) -> int:
            """Walking distance to the target after one move."""
            nxt = (self.cell[0] + direction.dx, self.cell[1] + direction.dy)
            return distances.get(nxt, 10**6)

        if self.frightened:
            return max(options, key=score)
        return min(options, key=score)
