# How the code works

One frame, 60 times a second (`App.run`):

1. **Keys**: `App.handle` calls one function per screen (`_menu_key`, ...).
2. **Rules**: `World.update` moves everyone and counts the score.
3. **Picture**: `App.draw` calls `menus.py` or `renderer.py`, which only ask
   the `Painter` to draw on its canvas. `Painter.show` then scales the
   canvas to the window.

The rules never draw, and the drawing never changes the rules.

## Reading order

| File | Question it answers |
|---|---|
| `pac-man.py` | How does the program start and report errors? |
| `game/app.py` | Which screen are we on, and what does a key do? |
| `game/world.py` | What happens during a game? Start at `_play`. |
| `game/entities.py` | How do the frog and the ghosts move? |
| `game/maze.py` | Where are the walls? |
| `game/painter.py` | How are pictures, text and boxes drawn? |
| `game/renderer.py`, `game/menus.py` | What is shown where? |
| `game/config.py`, `game/highscores.py` | How are files read and saved? |

## Three ideas to know

* **Walls are bits**: north 1, east 2, south 4, west 8. A cell closed on the
  north and west is 9, which is also the column of its picture in `walls.png`.
* **Sheets**: one PNG holds many pictures in a grid. A column and a row pick
  one; the lists are at the top of `painter.py`.
* **Ghost moves**: at each cell a ghost picks the open side with the shortest
  walking distance to its target (the longest when frightened). It does not
  turn back unless it has to.

## Practice for the defense

1. Make the frog faster (`PLAYER_SPEED` in `world.py`).
2. Change the menu title (`draw_menu` in `menus.py`).
3. Make the ambusher aim 2 cells ahead instead of 4 (`World._target`).
