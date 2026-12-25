"""Show the screens around the game: menu, scores, help and so on."""

import math
from typing import List

from game.highscores import MAX_NAME, Entry
from game.painter import WIDTH, Painter
from game.world import Phase, World

MIDDLE = WIDTH / 2
MENU = ("START GAME", "HIGHSCORES", "INSTRUCTIONS", "EXIT")
PAUSE = ("RESUME", "MAIN MENU")
GHOSTS = (("EMBER", "THE HUNTER", "ember"), ("DUSK", "THE AMBUSHER", "dusk"),
          ("FROST", "THE TRICKSTER", "frost"),
          ("HONEY", "THE SHY ONE", "honey"))
HELP = (
    ("GOAL", "EAT EVERY GUM TO CLEAR THE MAZE."),
    ("", "CLEAR ALL LEVELS TO WIN THE GAME."),
    ("MOVE", "ARROWS, WASD OR ZQSD"),
    ("PAUSE", "ESC OR P"),
    ("BERRY", "SPIRITS TURN PALE: EAT THEM!"),
    ("DANGER", "TOUCHING A BRIGHT SPIRIT COSTS A LIFE."),
    ("CLOCK", "TIME OUT ALSO COSTS A LIFE."),
    ("CHEATS", "PRESS C IN GAME, THEN:"),
    ("", "I INVINCIBLE    N SKIP LEVEL"),
    ("", "F FREEZE        L EXTRA LIFE"),
    ("", "B SPEED BOOST   T STOP TIMER"),
    ("", "E MAKE SPIRITS EDIBLE"),
)


def draw_dots(painter: Painter) -> None:
    """A row of gums at the top and at the bottom."""
    for x in range(16, WIDTH, 32):
        painter.centered("gum", x, 16, 6)
        painter.centered("gum", x, 704, 6)


def draw_title(painter: Painter, title: str, y: float, size: int) -> None:
    """A big yellow heading with a purple shadow."""
    painter.text(title, MIDDLE + size, y + size, size, "purple")
    painter.text(title, MIDDLE, y, size, "yellow")


def draw_choices(painter: Painter, choices: "tuple[str, ...]",
                 selected: int, top: int, gap: int) -> None:
    """A list of buttons; the selected one is green."""
    for i, label in enumerate(choices):
        if i == selected:
            painter.text(f"> {label} <", MIDDLE, top + i * gap, 3, "green")
        else:
            painter.text(label, MIDDLE, top + i * gap, 3)


def draw_menu(painter: Painter, selected: int, best: int,
              clock: float) -> None:
    """Main menu with its little chase."""
    draw_title(painter, "GUM RUSH", 66, 11)
    draw_chase(painter, clock)
    draw_choices(painter, MENU, selected, 278, 48)
    for kind, (name, role, color) in enumerate(GHOSTS):
        x = 130 + kind * 180
        painter.ghost(x, 528, 56, kind, int(clock * 8))
        painter.text(name, x, 568, 3, color)
        painter.text(role, x, 598, 1, "grey")
    painter.text(f"HIGH SCORE  {best}", MIDDLE, 640)
    painter.text("UP/DOWN AND ENTER", MIDDLE, 670, 2, "grey")


def draw_chase(painter: Painter, clock: float) -> None:
    """Ghosts chase the frog to the right, then the frog chases back."""
    part = (clock % 9) / 9  # 0 to 1, repeats every 9 seconds
    step = int(clock * 8)
    fleeing = part < 0.5
    if fleeing:
        x = -174 + part * 2400
        look, gap, scared = (1, 0), -90, 0
    else:
        x = 1026 - (part - 0.5) * 2400
        look, gap, scared = (-1, 0), -90, 1
    painter.hero(x, 206, 52, look, (0, 1, 2, 1)[step % 4])
    for kind in range(4):
        painter.ghost(x + gap - kind * 56, 205, 50, kind, step, look, scared)


def draw_scores(painter: Painter, entries: List[Entry]) -> None:
    """The top ten."""
    draw_title(painter, "TOP 10", 60, 5)
    if not entries:
        painter.text("NO SCORES YET", MIDDLE, 300, 3, "grey")
    for rank, (name, score) in enumerate(entries, 1):
        y = 110 + rank * 46
        color = "yellow" if rank == 1 else "white"
        painter.text(f"{rank}.", 230, y, 3, color, "right")
        painter.text(name, 260, y, 3, color, "left")
        painter.text(str(score), 610, y, 3, color, "right")
    painter.text("ENTER: BACK", MIDDLE, 660, 2, "grey")


def draw_help(painter: Painter) -> None:
    """The instructions."""
    draw_title(painter, "HOW TO PLAY", 60, 5)
    for i, (label, line) in enumerate(HELP):
        painter.text(label, 190, 140 + i * 38, 2, "green", "right")
        painter.text(line, 220, 140 + i * 38, 2, "white", "left")
    painter.text("ENTER: BACK", MIDDLE, 660, 2, "grey")


def draw_error(painter: Painter, message: str) -> None:
    """Shown when a maze cannot be generated."""
    painter.text("SOMETHING WENT WRONG", MIDDLE, 250, 4, "red")
    painter.text(message[:64], MIDDLE, 340)
    painter.text("ENTER: MAIN MENU", MIDDLE, 420, 2, "grey")


def draw_pause(painter: Painter, selected: int) -> None:
    """Box shown over the paused game."""
    painter.image("pause_box", 276, 266, 248, 178)
    painter.text("PAUSED", MIDDLE, 292, 4, "yellow")
    draw_choices(painter, PAUSE, selected, 350, 40)


def draw_banner(painter: Painter, world: World) -> None:
    """'Ready', 'Maze cleared' or 'Time up' in the middle of the game."""
    if world.phase == Phase.READY:
        label = f"LEVEL {world.level + 1} - READY!"
    elif world.phase == Phase.CLEARED:
        label = "MAZE CLEARED!"
    elif world.phase == Phase.DYING and world.time_left <= 0:
        label = "TIME UP!"
    else:
        return
    painter.image("banner", 220, 338, 360, 53)
    painter.text(label, MIDDLE, 354, 3, "yellow")


def draw_end(painter: Painter, world: World, name: str,
             clock: float) -> None:
    """Victory or game over, where the player types a name."""
    won = world.phase == Phase.WON
    draw_title(painter, "YOU WIN!" if won else "GAME OVER", 100, 8)
    if won:
        painter.text("CONGRATULATIONS, YOU CLEARED EVERY MAZE!", MIDDLE, 200,
                     2, "green")
        bounce = abs(math.sin(clock * 4)) * 14
        painter.hero(MIDDLE, 285 - bounce, 70, mouth=2)
    else:
        painter.hero(MIDDLE, 285, 70)
        for kind, x in ((0, 300), (1, 500)):
            painter.ghost(x, 290, 60, kind, int(clock * 6), scared=1)
    painter.text(f"FINAL SCORE  {world.score}", MIDDLE, 360, 4)
    painter.text("ENTER YOUR NAME", MIDDLE, 440, 3, "grey")
    painter.image("name_box", 266, 486, 268, 58)
    blink = int(clock * 3) % 2 and len(name) < MAX_NAME
    painter.text(name + ("_" if blink else " "), 292, 505, 3, "yellow",
                 "left")
    painter.text("ENTER: SAVE    ESC: SKIP", MIDDLE, 590, 2, "grey")
