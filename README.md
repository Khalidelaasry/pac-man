*This project has been created as part of the 42 curriculum by <login1>.*

# Gum Rush

## Description

Gum Rush is a maze-chase arcade game written in Python, built for the 42
*Pac-Man* subject. You steer Pip the frog through ten or more mazes, eat
every gum and avoid four flame spirits. Eating a berry turns the tables.
The characters and art are original.

## Instructions

Requirements: Python 3.10+ and `make`.

```sh
make install          # creates .venv, installs pygame and the maze wheel
make run              # same as: python3 pac-man.py config.json
make run CONFIG=x.json
make debug            # pdb
make lint             # flake8 + mypy
make test             # pytest
make package          # dist/GumRush-<system>.zip
```

Controls: arrows / WASD / ZQSD to move, Esc or P to pause.
The window can be resized or maximised; the game redraws to fit it. This
is an extra that MLX does not offer (see MLX_EQUIVALENTS.md).

### Cheat mode

Press **C** during a game, then: **I** invincible, **N** skip level,
**F** freeze ghosts, **L** extra life, **B** speed boost, **T** stop the
timer, **E** make ghosts edible. Press C again to switch everything off.

## Configuration

A JSON file. Lines starting with `#` are comments; `//` and `/* */` work
too. Unknown keys are ignored. A missing or invalid value is replaced or
clamped with a `[config]` message. An unreadable file or invalid JSON stops
the program with a one-line error.

| Key | Default | Range |
|---|---|---|
| `highscore_filename` | `highscores.json` | relative to the config folder |
| `lives` | 3 | 1-99 |
| `pacgum` | 0 (every corridor cell) | 0-5000 gums per level |
| `points_per_pacgum` | 10 | 0-100000 |
| `points_per_super_pacgum` | 50 | 0-100000 |
| `points_per_ghost` | 200 | 0-100000 |
| `ghost_combo` | false | true doubles each ghost in a row |
| `seed` | 42 | 0 = random; used by level 1 only |
| `level_max_time` | 90 | 10-3600 seconds |
| `power_time` | 8 | 2-30 seconds |
| `ghost_respawn_time` | 5 | 1-60 seconds |
| `level` | 10 levels | list of `{width, height, max_time}` |

`width` is 7-40, `height` 7-36. Fewer than 10 levels are padded to 10.
The maze package only draws its "42" block from 14x10 upwards.

## Highscore

The ten best scores are stored as a JSON list of `{"name", "score"}`.
JSON is readable, needs no dependency and is easy to check during review.
The table is loaded at start and saved when a name is entered after a game.
Writing goes to a temporary file that then replaces the old one, so a crash
cannot leave half a file. A missing or corrupt file gives an empty table.
Names are limited to 10 ASCII letters, digits and spaces.

## Maze Generation

The assigned `mazegenerator` 2.1.0 wheel (in `vendor/`) is used unmodified:
`MazeGenerator(size=(w, h), perfect=False, seed=s)`. Level 1 uses the
configured seed, later levels pass `0` for a random maze. Its grid stores
walls as bits (N=1, E=2, S=4, W=8). `game/maze.py` is the only file that
knows the package: it validates the grid, finds the open cell nearest the
centre (the centre holds the solid "42"), the four corners and the
reachable cells. Generator failures show an error screen.

To re-install another copy: `make install MAZE_WHEEL=path/to.whl`.

## Implementation

* Movement goes cell to cell with a progress value; turns are buffered and
  reversing is immediate.
* The simulation uses fixed 1/120 s steps, so collisions are not skipped.
* Ghosts use breadth-first walking distance. Ember hunts, Dusk aims ahead,
  Frost mirrors Ember, Honey backs off when close. Scatter and chase periods
  alternate; frightened ghosts flee.
* When the timer reaches zero the player loses a life, the clock restarts
  and eaten gums stay eaten.
* Everything on screen is a PNG from `assets/` (characters, walls, letters,
  boxes). `game/painter.py` loads them like `mlx_png_file_to_image`. MLX has
  no scaling, so resizing copies pixels. Every pygame call and its MLX
  counterpart is listed in [MLX_EQUIVALENTS.md](MLX_EQUIVALENTS.md).

## General Software Architecture

| Module | Role |
|---|---|
| `pac-man.py` | arguments, top-level error handling |
| `game/config.py` | `Config`, `LevelConfig`, comment-aware loading |
| `game/highscores.py` | `Highscores` |
| `game/maze.py` | `Maze`, adapter for the external package |
| `game/entities.py` | `Actor` with subclasses `Player` and `Ghost` |
| `game/world.py` | `World`: rules, levels, scoring, cheats (no graphics) |
| `game/painter.py` | `Painter`: loads, resizes and places images |
| `game/renderer.py` | shows a running game |
| `game/menus.py` | shows the other screens |
| `game/app.py` | `App`: window, loop, keyboard |

`App` owns `Highscores`, `Painter` and `World`. See [CODE_GUIDE.md](CODE_GUIDE.md). `World` owns a `Maze`, a
`Player` and four `Ghost`s.

## Project Management

See [project_management/](project_management/).

## Resources

* [Python documentation](https://docs.python.org/3/)
* [pygame documentation](https://www.pygame.org/docs/)
* [The Pac-Man Dossier](https://pacman.holenet.info/) (arcade ghost logic)
* [PyInstaller manual](https://pyinstaller.org/en/stable/)
* [itch.io creator docs](https://itch.io/docs/creators/)

### Use of AI

Claude (Anthropic) wrote the first version of the source code, tests,
packaging files, this README and the draft project documents from the
subject and the assigned maze package. <Describe here what you reviewed,
tested, changed and learned.>
