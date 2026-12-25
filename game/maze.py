"""Adapter around the assigned A-Maze-ing package (``mazegenerator``)."""

from collections import deque
from typing import Dict, List, NamedTuple, Tuple

Cell = Tuple[int, int]


class Direction(NamedTuple):
    """A grid move and the wall bit that blocks it."""

    dx: int
    dy: int
    bit: int


UP = Direction(0, -1, 1)
RIGHT = Direction(1, 0, 2)
DOWN = Direction(0, 1, 4)
LEFT = Direction(-1, 0, 8)
DIRECTIONS = (UP, RIGHT, DOWN, LEFT)


def opposite(direction: Direction) -> Direction:
    """Return the reverse of a direction.

    Args:
        direction: Any of the four directions.

    Returns:
        The direction pointing the other way.
    """
    return DIRECTIONS[(DIRECTIONS.index(direction) + 2) % 4]


class MazeError(Exception):
    """The maze package failed or returned something unusable."""


def is_grid(grid: object) -> bool:
    """Tell whether this is a non-empty rectangle of integers."""
    if not isinstance(grid, list) or not grid:
        return False
    if not all(isinstance(row, list) and row for row in grid):
        return False
    same_length = all(len(row) == len(grid[0]) for row in grid)
    return same_length and all(isinstance(v, int) for row in grid for v in row)


class Maze:
    """Walls of one level plus path queries."""

    def __init__(self, grid: List[List[int]]) -> None:
        """Validate and store a grid of wall bit masks.

        Args:
            grid: Rows of integers; bits are N=1, E=2, S=4, W=8.

        Raises:
            MazeError: If the grid is not a rectangle of integers.
        """
        if not is_grid(grid):
            raise MazeError("maze generator returned an invalid grid")
        self.grid = [list(row) for row in grid]
        self.height = len(grid)
        self.width = len(grid[0])
        self._distances: Dict[Cell, Dict[Cell, int]] = {}
        self.start = self._find_start()
        self.cells: List[Cell] = sorted(self.distances(self.start))
        if len(self.cells) < 12:
            raise MazeError("maze generator returned a closed maze")
        self.corners = self._find_corners()

    def inside(self, x: int, y: int) -> bool:
        """Tell whether a cell lies within the grid."""
        return 0 <= x < self.width and 0 <= y < self.height

    def can_move(self, cell: Cell, direction: Direction) -> bool:
        """Tell whether no wall separates a cell from its neighbour.

        Args:
            cell: Starting cell.
            direction: Where to go.

        Returns:
            True if both sides of the edge are open.
        """
        x, y = cell
        nx, ny = x + direction.dx, y + direction.dy
        if not self.inside(nx, ny):
            return False
        back = opposite(direction).bit
        return not (self.grid[y][x] & direction.bit
                    or self.grid[ny][nx] & back)

    def moves(self, cell: Cell) -> List[Direction]:
        """List the open directions of a cell."""
        return [d for d in DIRECTIONS if self.can_move(cell, d)]

    def distances(self, origin: Cell) -> Dict[Cell, int]:
        """Breadth-first walking distance from a cell (cached).

        Args:
            origin: Source cell.

        Returns:
            Distance for every cell reachable from ``origin``.
        """
        if origin not in self._distances:
            found = {origin: 0}
            queue = deque([origin])
            while queue:
                cell = queue.popleft()
                for d in self.moves(cell):
                    nxt = (cell[0] + d.dx, cell[1] + d.dy)
                    if nxt not in found:
                        found[nxt] = found[cell] + 1
                        queue.append(nxt)
            self._distances[origin] = found
        return self._distances[origin]

    def nearest(self, x: float, y: float) -> Cell:
        """Return the playable cell closest to a point."""
        return min(self.cells,
                   key=lambda c: (c[0] - x) ** 2 + (c[1] - y) ** 2)

    def _find_start(self) -> Cell:
        """Pick the open cell closest to the centre (the '42' is solid)."""
        cx, cy = (self.width - 1) / 2, (self.height - 1) / 2
        ordered = sorted(
            ((x, y) for y in range(self.height) for x in range(self.width)),
            key=lambda c: (c[0] - cx) ** 2 + (c[1] - cy) ** 2)
        half = self.width * self.height // 2
        for cell in ordered:
            if len(self.distances(cell)) > half:
                return cell
        raise MazeError("maze generator returned a disconnected maze")

    def _find_corners(self) -> List[Cell]:
        """Reachable cells closest to the four corners."""
        right, bottom = self.width - 1, self.height - 1
        return [self.nearest(x, y) for x, y in
                ((0, 0), (right, 0), (0, bottom), (right, bottom))]


def build_maze(width: int, height: int, seed: int) -> Maze:
    """Generate a level with the external package.

    Args:
        width: Number of columns.
        height: Number of rows.
        seed: Positive for a reproducible maze, 0 for a random one.

    Returns:
        The validated maze.

    Raises:
        MazeError: If the package is missing or fails.
    """
    try:
        from mazegenerator import MazeGenerator
        generator = MazeGenerator(size=(width, height), perfect=False,
                                  seed=seed)
        return Maze(generator.maze)
    except MazeError:
        raise
    except (Exception, SystemExit) as error:
        raise MazeError(f"maze generator failed: {error}")
