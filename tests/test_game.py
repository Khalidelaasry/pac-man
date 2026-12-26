"""Unit tests for configuration, highscores, mazes and rules."""

import json
from pathlib import Path

import pygame
import pytest

from game.app import App, Screen
from game.config import ConfigError, load_config, parse_config, strip_comments
from game.highscores import Highscores
from game.maze import build_maze
from game.painter import BACKGROUND, Painter
from game.world import DYING_TIME, READY_TIME, Phase, World


def make_world(**values: object) -> World:
    """A world that has finished its 'ready' pause."""
    world = World(parse_config(dict(values)))
    run(world, READY_TIME + 0.05)
    return world


def run(world: World, seconds: float) -> None:
    """Advance the game by small frames."""
    for _ in range(int(seconds / 0.02) + 1):
        world.update(0.02)


def test_comments_are_removed_but_not_inside_strings() -> None:
    """Check that comments are removed but not inside strings."""
    text = '# top\n{"a": "x # // /* y", // end\n /* b\n */ "c": 1}'
    assert json.loads(strip_comments(text)) == {"a": "x # // /* y", "c": 1}


def test_bad_values_are_clamped() -> None:
    """Check that bad values are clamped."""
    config = parse_config({"lives": -4, "seed": "abc", "unknown": 1,
                           "level": [{"width": 9999, "height": None}]})
    assert config.lives == 1
    assert config.seed == 42
    assert config.levels[0].width == 40
    assert len(config.levels) == 10


@pytest.mark.parametrize("content", ["", "{", "[1]", "/* open", "\x00"])
def test_broken_file_raises_clean_error(tmp_path: Path,
                                        content: str) -> None:
    """Check that broken file raises clean error."""
    path = tmp_path / "c.json"
    path.write_text(content)
    with pytest.raises(ConfigError):
        load_config(str(path))


def test_missing_file_and_wrong_extension() -> None:
    """Check that missing file and wrong extension."""
    for name in ("nope.json", "nope.txt"):
        with pytest.raises(ConfigError):
            load_config(name)


def test_highscores_keep_ten_and_clean_names(tmp_path: Path) -> None:
    """Check that highscores keep ten and clean names."""
    path = str(tmp_path / "h.json")
    table = Highscores(path)
    for score in range(15):
        table.add("bad_name!-too-long", score)
    loaded = Highscores(path).entries
    assert len(loaded) == 10
    assert loaded[0] == ("badnametoo", 14)


@pytest.mark.parametrize("content", ["junk", "{}", '[{"name": 1}]',
                                     '[{"name": "a", "score": -1}]'])
def test_corrupt_highscores(tmp_path: Path, content: str) -> None:
    """Check that corrupt highscores."""
    path = tmp_path / "h.json"
    path.write_text(content)
    assert Highscores(str(path)).entries == []


def test_seeded_maze_is_reproducible() -> None:
    """Check that seeded maze is reproducible."""
    assert build_maze(15, 11, 42).grid == build_maze(15, 11, 42).grid


def test_level_layout() -> None:
    """Check that level layout."""
    world = make_world()
    assert len(world.ghosts) == 4
    assert len(world.super_pacgums) == 4
    assert world.player.cell not in world.pacgums


def test_pacgum_count_setting() -> None:
    """Check that pacgum count setting."""
    assert len(World(parse_config({"pacgum": 42})).pacgums) == 42


def test_eating_scores() -> None:
    """Check that eating scores."""
    world = make_world()
    world.cheats.freeze = True
    move = world.maze.moves(world.player.cell)[0]
    world.steer(move)
    run(world, 0.25)
    assert world.score == 10


def test_touching_a_ghost_costs_a_life() -> None:
    """Check that touching a ghost costs a life."""
    world = make_world()
    world.ghosts[0].cell = world.player.cell
    world.update(0.02)
    assert world.lives == 2 and world.phase == Phase.DYING
    run(world, DYING_TIME + 0.05)
    assert world.phase.name == "READY"
    assert world.player.cell == world.maze.start


def test_eating_a_frightened_ghost() -> None:
    """Check that eating a frightened ghost."""
    world = make_world(points_per_ghost=300)
    world.frighten()
    world.ghosts[0].cell = world.player.cell
    world.ghosts[0].direction = None
    world.update(0.02)
    assert world.score == 300 and not world.ghosts[0].alive
    run(world, 6)
    assert world.ghosts[0].alive


def test_time_out_costs_a_life_and_resets_clock() -> None:
    """Check that time out costs a life and resets clock."""
    world = make_world(level_max_time=10)
    world.cheats.invincible = True
    run(world, 10.1)
    assert world.lives == 2
    run(world, DYING_TIME + 0.05)
    assert world.time_left == world.config.levels[0].max_time


def test_all_levels_can_be_won() -> None:
    """Check that all levels can be won."""
    world = make_world()
    for _ in range(len(world.config.levels)):
        world.clear_level()
        run(world, 2.1)
        run(world, READY_TIME + 0.05)
    assert world.phase == Phase.WON


def test_every_picture_has_visible_pixels() -> None:
    """Each animation frame can be shown."""
    painter = Painter()
    for name, rows in painter.sheets.items():
        for row in rows:
            for picture in row:
                assert picture.get_bounding_rect().width > 0, name


def test_missing_asset_is_a_clean_error(tmp_path: Path) -> None:
    """A missing image stops with a readable message."""
    with pytest.raises(ConfigError, match="cannot load image"):
        Painter(str(tmp_path))


def test_typing_a_player_name(tmp_path: Path,
                              monkeypatch: pytest.MonkeyPatch) -> None:
    """Typed characters build the name; other keys are ignored."""
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    app = App(parse_config(
        {"highscore_filename": str(tmp_path / "h.json")}))
    app.screen = Screen.NAME
    for char in ("a", "7", " ", "!", "\u00e9", ""):
        app.handle(pygame.event.Event(pygame.KEYDOWN, key=0, unicode=char))
    assert app.name == "A7 "
    pygame.quit()


@pytest.mark.parametrize("size", [(400, 360), (800, 720), (1920, 1009)])
def test_screen_scales_and_stays_centered(size: "tuple[int, int]") -> None:
    """The canvas fits any window, keeps its shape and stays centered."""
    painter = Painter()
    painter.canvas.fill((255, 255, 255))
    window = pygame.Surface(size)
    painter.show(window)
    window.set_colorkey(BACKGROUND)  # ignore the empty borders
    shown = window.get_bounding_rect()
    zoom = min(size[0] / 800, size[1] / 720)
    assert abs(shown.width - 800 * zoom) <= 1
    assert abs(shown.height - 720 * zoom) <= 1
    assert abs(shown.centerx - size[0] / 2) <= 1
    assert abs(shown.centery - size[1] / 2) <= 1
