"""Window, main loop and keyboard. Drawing is in menus and renderer."""

from enum import Enum, auto
from typing import Optional

import pygame

from game import highscores, menus
from game.config import Config, ConfigError
from game.highscores import Highscores
from game.maze import DOWN, LEFT, RIGHT, UP, Direction, MazeError
from game.painter import HEIGHT, WIDTH, Painter
from game.renderer import draw_game
from game.world import Phase, World

FPS = 60
# Arrows, WASD and ZQSD (AZERTY keyboards).
STEERING = {
    pygame.K_UP: UP, pygame.K_w: UP, pygame.K_z: UP,
    pygame.K_DOWN: DOWN, pygame.K_s: DOWN,
    pygame.K_LEFT: LEFT, pygame.K_a: LEFT, pygame.K_q: LEFT,
    pygame.K_RIGHT: RIGHT, pygame.K_d: RIGHT,
}
ENTER = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)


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
            # Start smaller on screens too short for the canvas.
            width, height = pygame.display.get_desktop_sizes()[0]
            room = pygame.Rect(0, 0, min(WIDTH, width - 40),
                               min(HEIGHT, height - 90))
            size = pygame.Rect(0, 0, WIDTH, HEIGHT).fit(room).size
            pygame.display.set_mode(size, pygame.RESIZABLE)
        except pygame.error as error:
            raise ConfigError(f"cannot open a window: {error}")
        pygame.display.set_caption("Gum Rush")
        self.painter = Painter()
        self.world: Optional[World] = None
        self.screen = Screen.MENU
        self.choice = 0
        self.name = ""
        self.message = ""
        self.clock = 0.0
        self.running = True

    def run(self) -> None:
        """Main loop until the window is closed."""
        timer = pygame.time.Clock()
        try:
            while self.running:
                # Wait to keep 60 frames per second; get seconds elapsed.
                elapsed = min(timer.tick(FPS) / 1000, 0.1)
                for event in pygame.event.get():
                    self.handle(event)
                self.update(elapsed)
                self.draw()
                self.painter.show(pygame.display.get_surface())
                pygame.display.flip()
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
        elif self._navigate(event, len(menus.MENU)):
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
        elif self._navigate(event, len(menus.PAUSE)):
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
        elif len(self.name) < highscores.MAX_NAME:
            char = event.unicode.upper()
            if highscores.is_name_char(char):
                self.name += char

    def _finish(self, save: bool) -> None:
        """Save the score if asked and go back to the menu."""
        if save and self.world is not None:
            self.scores.add(self.name, self.world.score)
        self.world = None
        self._open(Screen.MENU)

    def draw(self) -> None:
        """Paint the current screen on the canvas."""
        painter = self.painter
        painter.clear()
        world = self.world
        if world and self.screen in (Screen.GAME, Screen.PAUSE):
            draw_game(painter, world, self.clock)
            if self.screen == Screen.PAUSE:
                menus.draw_pause(painter, self.choice)
            else:
                menus.draw_banner(painter, world)
            return
        menus.draw_dots(painter)
        if self.screen == Screen.MENU:
            best = self.scores.entries[0][1] if self.scores.entries else 0
            menus.draw_menu(painter, self.choice, best, self.clock)
        elif self.screen == Screen.SCORES:
            menus.draw_scores(painter, self.scores.entries)
        elif self.screen == Screen.HELP:
            menus.draw_help(painter)
        elif self.screen == Screen.NAME and world:
            menus.draw_end(painter, world, self.name, self.clock)
        else:
            menus.draw_error(painter, self.message)
