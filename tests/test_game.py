"""Unit tests for configuration, highscores, mazes and rules."""

import json
from pathlib import Path

import pygame
import pytest

from game.app import key_to_char
from game.config import ConfigError, load_config, parse_config, strip_comments
from game.highscores import Highscores
from game.maze import build_maze
from game.painter import CHARACTERS, LOOKS, Painter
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
    """Each animation frame and character can be shown."""
    painter = Painter(pygame.Surface((800, 720)))
    for look in LOOKS:
        for step in range(4):
            painter.hero(50, 50, 40, look, step % 3)
            painter.ghost(90, 90, 40, step, step, look)
            painter.ghost(90, 90, 40, step, step, look, 1 + step % 2)
    painter.text(CHARACTERS, 400, 300, 1)
    for key, picture in painter.cache.items():
        if key[0] != "font":  # the space letter is blank on purpose
            assert any(picture.get_at((x, y)).a
                       for x in range(picture.get_width())
                       for y in range(picture.get_height())), key


def test_missing_asset_is_a_clean_error(tmp_path: Path) -> None:
    """A missing image stops with a readable message."""
    with pytest.raises(ConfigError, match="cannot load image"):
        Painter(pygame.Surface((800, 720)), str(tmp_path))


def test_no_forbidden_pygame_calls() -> None:
    """The game avoids calls that have no MLX counterpart."""
    banned = ("pygame.draw", "pygame.font", "pygame.transform",
              ".fill(", ".unicode")
    for source in Path(__file__).parent.parent.glob("game/*.py"):
        text = source.read_text(encoding="utf-8")
        assert not [word for word in banned if word in text], source.name


def test_key_codes_become_name_characters() -> None:
    """Names are built from key codes only."""
    keys = (pygame.K_a, pygame.K_7, pygame.K_KP3, pygame.K_SPACE)
    assert "".join(key_to_char(key) for key in keys) == "A73 "
    assert key_to_char(pygame.K_F1) == ""


@pytest.mark.parametrize("size", [(400, 360), (800, 720), (1920, 1009)])
def test_screen_scales_and_stays_centered(size: "tuple[int, int]") -> None:
    """The design screen fits any window and keeps its shape."""
    painter = Painter(pygame.Surface(size))
    zoom = min(size[0] / 800, size[1] / 720)
    assert painter.zoom == pytest.approx(zoom)
    assert abs(2 * painter.left + 800 * zoom - size[0]) <= 1
    assert abs(2 * painter.top + 720 * zoom - size[1]) <= 1
