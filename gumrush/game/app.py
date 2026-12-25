"""Window, main loop and the screens around the game."""

import math
import time
from enum import Enum, auto
from typing import List, Optional

import pygame

from game import highscores, sprites
from game.config import Config, ConfigError
from game.gfx import Canvas, Text
from game.highscores import Highscores
from game.maze import DOWN, LEFT, RIGHT, UP, Direction, MazeError
from game.renderer import (BACKGROUND, GREY, HEIGHT, WIDTH, YELLOW,
                           Board)
from game.world import Phase, World

FPS = 60
GREEN = sprites.FROG
WHITE = sprites.WHITE
# Arrows, WASD and ZQSD (AZERTY keyboards).
STEERING = {
    pygame.K_UP: UP, pygame.K_w: UP, pygame.K_z: UP,
    pygame.K_DOWN: DOWN, pygame.K_s: DOWN,
    pygame.K_LEFT: LEFT, pygame.K_a: LEFT, pygame.K_q: LEFT,
    pygame.K_RIGHT: RIGHT, pygame.K_d: RIGHT,
}
ENTER = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
MENU = ("START GAME", "HIGHSCORES", "INSTRUCTIONS", "EXIT")
PAUSE = ("RESUME", "MAIN MENU")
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


class Screen(Enum):
    """What the window is showing."""

    MENU = auto()
    SCORES = auto()
    HELP = auto()
    GAME = auto()
    PAUSE = auto()
    NAME = auto()
    ERROR = auto()


class App:
    """Own the window and route events to the current screen."""

    def __init__(self, config: Config) -> None:
        """Open the window.

        Args:
            config: Validated settings.

        Raises:
            ConfigError: If no window can be opened.
        """
        self.config = config
        self.scores = Highscores(config.highscore_filename)
        try:
            pygame.display.init()
            # Start smaller on screens too short for the design size.
            info = pygame.display.Info()
            fit = min(1.0, (info.current_w - 40) / WIDTH,
                      (info.current_h - 90) / HEIGHT)
            if fit <= 0:
                fit = 1.0
            self.window = pygame.display.set_mode(
                (round(WIDTH * fit), round(HEIGHT * fit)), pygame.RESIZABLE)
        except pygame.error as error:
            raise ConfigError(f"cannot open a window: {error}")
        pygame.display.set_caption("Gum Rush")
        sprites.load()
        self.text = Text()
        self.canvas = Canvas(self.window, self.text)
        self.board = Board()
        self.world: Optional[World] = None
        self.screen = Screen.MENU
        self.choice = 0
        self.name = ""
        self.message = ""
        self.clock = 0.0
        self.running = True

    def run(self) -> None:
        """Main loop until the window is closed."""
        previous = time.monotonic()
        try:
            while self.running:
                now = time.monotonic()
                elapsed, previous = min(now - previous, 0.1), now
                for event in pygame.event.get():
                    self.handle(event)
                self.update(elapsed)
                self.draw()
                pygame.display.flip()
                time.sleep(max(0.0, 1 / FPS - (time.monotonic() - now)))
        finally:
            pygame.quit()

    def handle(self, event: pygame.event.Event) -> None:
        """React to one window event."""
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.WINDOWFOCUSLOST:
            if self.screen == Screen.GAME:
                self._open(Screen.PAUSE)
        elif event.type == pygame.KEYDOWN:
            handler = {
                Screen.MENU: self._menu_key,
                Screen.SCORES: self._back_key,
                Screen.HELP: self._back_key,
                Screen.ERROR: self._back_key,
                Screen.GAME: self._game_key,
                Screen.PAUSE: self._pause_key,
                Screen.NAME: self._name_key,
            }[self.screen]
            handler(event)

    def update(self, elapsed: float) -> None:
        """Advance animations and the game."""
        self.clock += elapsed
        if self.screen != Screen.GAME or self.world is None:
            return
        try:
            self.world.update(elapsed)
        except MazeError as error:
            self._fail(str(error))
            return
        if self.world.phase in (Phase.OVER, Phase.WON):
            self.name = ""
            self._open(Screen.NAME)

    def _open(self, screen: Screen) -> None:
        """Switch screen and reset the menu cursor."""
        self.screen = screen
        self.choice = 0

    def _fail(self, message: str) -> None:
        """Log an error and show the error screen."""
        print(f"[game] {message}")
        self.message = message
        self.world = None
        self._open(Screen.ERROR)

    def start_game(self) -> None:
        """Create a fresh world."""
        try:
            self.world = World(self.config)
        except MazeError as error:
            self._fail(str(error))
            return
        self._open(Screen.GAME)

    def _navigate(self, event: pygame.event.Event, count: int) -> bool:
        """Move the menu cursor; tell whether an item was picked."""
        direction = STEERING.get(event.key)
        if direction == UP:
            self.choice = (self.choice - 1) % count
        elif direction == DOWN:
            self.choice = (self.choice + 1) % count
        return event.key in ENTER

    def _menu_key(self, event: pygame.event.Event) -> None:
        """Handle a key on the main menu."""
        if event.key == pygame.K_ESCAPE:
            self.running = False
        elif self._navigate(event, len(MENU)):
            if self.choice == 0:
                self.start_game()
            elif self.choice == 1:
                self._open(Screen.SCORES)
            elif self.choice == 2:
                self._open(Screen.HELP)
            else:
                self.running = False

    def _back_key(self, event: pygame.event.Event) -> None:
        """Return to the menu from an information screen."""
        if event.key in ENTER or event.key in (pygame.K_ESCAPE,
                                               pygame.K_BACKSPACE):
            self._open(Screen.MENU)

    def _game_key(self, event: pygame.event.Event) -> None:
        """Handle steering, pause and cheat activation."""
        world = self.world
        if world is None:
            return
        direction: Optional[Direction] = STEERING.get(event.key)
        if event.key in (pygame.K_ESCAPE, pygame.K_p):
            self._open(Screen.PAUSE)
        elif direction:
            world.steer(direction)
        elif event.key == pygame.K_c:
            world.cheats.enabled = not world.cheats.enabled
            if not world.cheats.enabled:
                world.cheats.clear()
        elif world.cheats.enabled:
            self._cheat_key(world, event.key)

    def _cheat_key(self, world: World, key: int) -> None:
        """Apply the cheat bound to a key."""
        cheats = world.cheats
        if key == pygame.K_i:
            cheats.invincible = not cheats.invincible
        elif key == pygame.K_f:
            cheats.freeze = not cheats.freeze
        elif key == pygame.K_b:
            cheats.boost = not cheats.boost
        elif key == pygame.K_t:
            cheats.stop_time = not cheats.stop_time
        elif key == pygame.K_l:
            world.lives = min(99, world.lives + 1)
        elif key == pygame.K_e and world.phase == Phase.PLAYING:
            world.frighten()
        elif key == pygame.K_n and world.phase in (Phase.READY,
                                                   Phase.PLAYING):
            world.clear_level()

    def _pause_key(self, event: pygame.event.Event) -> None:
        """Handle a key on the pause menu."""
        if event.key in (pygame.K_ESCAPE, pygame.K_p):
            self._open(Screen.GAME)
        elif self._navigate(event, len(PAUSE)):
            if self.choice == 0:
                self._open(Screen.GAME)
            else:
                self.world = None
                self._open(Screen.MENU)

    def _name_key(self, event: pygame.event.Event) -> None:
        """Edit, save or skip the player name."""
        if event.key == pygame.K_ESCAPE:
            self._finish(save=False)
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if self.name.strip():
                self._finish(save=True)
        elif event.key == pygame.K_BACKSPACE:
            self.name = self.name[:-1]
        elif (len(self.name) < highscores.MAX_NAME
              and highscores.is_name_char(event.unicode)):
            self.name += event.unicode

    def _finish(self, save: bool) -> None:
        """Save the score if asked and go back to the menu."""
        if save and self.world is not None:
            self.scores.add(self.name, self.world.score)
        self.world = None
        self._open(Screen.MENU)

    def draw(self) -> None:
        """Paint the current screen at the window's current size."""
        self.window = pygame.display.get_surface()
        window = self.canvas = Canvas(self.window, self.text)
        if self.screen in (Screen.GAME, Screen.PAUSE) and self.world:
            self.board.draw(window, self.world, self.clock)
            if self.screen == Screen.PAUSE:
                self._panel(280, 270, 240, 170)
                window.text("PAUSED", WIDTH // 2, 292, 4, YELLOW)
                self._items(PAUSE, 350, 40)
            else:
                self._banner(self.world)
            return
        window.fill(BACKGROUND)
        width, height = self.window.get_size()
        step, margin = window.size(32), window.size(16)
        radius = window.size(3)
        dot = sprites.gum(2 * radius)
        for x in range(margin, width, step):
            for y in (margin, height - margin):
                self.window.blit(dot, (x - radius, y - radius))
        if self.screen == Screen.MENU:
            self._draw_menu()
        elif self.screen == Screen.SCORES:
            self._draw_scores()
        elif self.screen == Screen.HELP:
            self._draw_help()
        elif self.screen == Screen.NAME and self.world:
            self._draw_name(self.world)
        else:
            window.text("SOMETHING WENT WRONG", WIDTH // 2, 250,
                        4, (255, 90, 90))
            window.text(self.message[:64], WIDTH // 2, 340, 2)
            window.text("ENTER: MAIN MENU", WIDTH // 2, 420, 2,
                        GREY)

    def _panel(self, x: int, y: int, width: int, height: int) -> None:
        """Draw a framed box."""
        self.canvas.rect(GREEN, x - 4, y - 4, width + 8, height + 8)
        self.canvas.rect(BACKGROUND, x, y, width, height)

    def _banner(self, world: World) -> None:
        """Announce a ready, cleared or time-up state."""
        label = ""
        if world.phase == Phase.READY:
            label = f"LEVEL {world.level + 1} - READY!"
        elif world.phase == Phase.CLEARED:
            label = "MAZE CLEARED!"
        elif world.phase == Phase.DYING and world.time_left <= 0:
            label = "TIME UP!"
        if label:
            width = len(label) * 18 + 30
            self._panel((WIDTH - width) // 2, 342, width, 45)
            self.canvas.text(label, WIDTH // 2, 354, 3, YELLOW)

    def _items(self, items: "tuple[str, ...]", top: int,
               spacing: int) -> None:
        """Draw menu entries and highlight the selected one."""
        for i, label in enumerate(items):
            selected = i == self.choice
            self.canvas.text(f"> {label} <" if selected else label,
                             WIDTH // 2, top + i * spacing, 3,
                             GREEN if selected else WHITE)

    def _title(self, title: str, y: int = 60, scale: int = 5) -> None:
        """Draw a heading with a drop shadow."""
        self.canvas.text(title, WIDTH // 2 + scale, y + scale,
                         scale, (130, 60, 150))
        self.canvas.text(title, WIDTH // 2, y, scale, YELLOW)

    def _draw_menu(self) -> None:
        """Draw the main menu and its animation."""
        window = self.canvas
        self._title("GUM RUSH", 66, 11)
        # Attract animation: the frog flees, then turns the tables.
        phase = (self.clock % 9) / 9
        chase = phase < 0.5
        x = int(-200 + phase * 2 * 1200) if chase else int(
            1000 - (phase - 0.5) * 2 * 1200)
        frame = int(self.clock * 8)
        way = 1 if chase else -1
        window.blit(sprites.hero(window.size(52), way, 0,
                                 (0, 1, 2, 1)[frame % 4]), x, 180)
        for kind in range(4):
            gx = x - way * (90 + kind * 56) if chase else x - 90 - kind * 56
            window.blit(sprites.spirit(window.size(50), kind, frame % 4,
                                       way, 0, 0 if chase else 1), gx, 180)
        self._items(MENU, 278, 48)
        for kind in range(4):
            cx = 130 + kind * 180
            window.blit(sprites.spirit(window.size(56), kind, frame % 4,
                                       0, 0), cx - 28, 500)
            color = sprites.SPIRIT_COLORS[kind]
            window.text(sprites.SPIRIT_NAMES[kind], cx, 568, 3,
                        color)
            window.text(sprites.SPIRIT_ROLES[kind], cx, 598, 1,
                        GREY)
        best = self.scores.entries[0][1] if self.scores.entries else 0
        window.text(f"HIGH SCORE  {best}", WIDTH // 2, 640, 2)
        window.text("UP/DOWN AND ENTER", WIDTH // 2, 670, 2, GREY)

    def _draw_scores(self) -> None:
        """Draw the top ten table."""
        self._title("TOP 10")
        if not self.scores.entries:
            self.canvas.text("NO SCORES YET", WIDTH // 2, 300, 3,
                             GREY)
        rows: List[highscores.Entry] = self.scores.entries
        for rank, (name, score) in enumerate(rows, 1):
            y = 110 + rank * 46
            color = YELLOW if rank == 1 else WHITE
            self.canvas.text(f"{rank}.", 230, y, 3, color, "right")
            self.canvas.text(name, 260, y, 3, color, "left")
            self.canvas.text(str(score), 610, y, 3, color, "right")
        self.canvas.text("ENTER: BACK", WIDTH // 2, 660, 2, GREY)

    def _draw_help(self) -> None:
        """Draw the instructions."""
        self._title("HOW TO PLAY")
        for i, (label, line) in enumerate(HELP):
            y = 140 + i * 38
            self.canvas.text(label, 190, y, 2, GREEN, "right")
            self.canvas.text(line, 220, y, 2, WHITE, "left")
        self.canvas.text("ENTER: BACK", WIDTH // 2, 660, 2, GREY)

    def _draw_name(self, world: World) -> None:
        """Draw the end screen with the name field."""
        won = world.phase == Phase.WON
        self._title("YOU WIN!" if won else "GAME OVER", 100, 8)
        if won:
            self.canvas.text("CONGRATULATIONS, YOU CLEARED "
                             "EVERY MAZE!", WIDTH // 2, 200, 2, GREEN)
        frame = int(self.clock * 6)
        bounce = int(abs(math.sin(self.clock * 4)) * 14)
        canvas = self.canvas
        canvas.blit(sprites.hero(canvas.size(70), 0, 0, 2 if won else 0),
                    365, 250 - (bounce if won else 0))
        if not won:
            for kind, x in ((0, 270), (1, 460)):
                canvas.blit(sprites.spirit(canvas.size(60), kind, frame % 4,
                                           0, 1), x, 260)
        self.canvas.text(f"FINAL SCORE  {world.score}",
                         WIDTH // 2, 360, 4)
        self.canvas.text("ENTER YOUR NAME", WIDTH // 2, 440, 3,
                         GREY)
        self._panel(270, 490, 260, 50)
        cursor = "_" if int(self.clock * 3) % 2 else " "
        if len(self.name) >= highscores.MAX_NAME:
            cursor = ""
        self.canvas.text(self.name + cursor, 292, 505, 3, YELLOW,
                         "left")
        self.canvas.text("ENTER: SAVE    ESC: SKIP", WIDTH // 2,
                         590, 2, GREY)
