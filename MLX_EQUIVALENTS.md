# Pygame calls and their MLX counterparts

Checked against `mlx.h` and the sources of `42paris/minilibx-linux`
(commit f07d00f). "Python MLX" means the `mlx_CLXV` wrapper; it was checked
only against a third-party description of it, not its source code.

Status: **OK** = in the Linux header. **Partial** = close, not identical.
**Not verified** = do not claim it to an evaluator without checking.

| Pygame | Used for | MLX counterpart | Status |
|---|---|---|---|
| `display.init` | start graphics | `mlx_init` | OK |
| `display.set_mode` | open the window | `mlx_new_window` | OK |
| `RESIZABLE` | maximise, drag edges | **none**: `mlx_new_window` locks the size | **No equivalent** |
| `display.get_surface` | window after a resize | none needed with a fixed window | **No equivalent** (resize only) |
| `Surface.get_size` | new window size | none for a changed size | **No equivalent** (resize only) |
| `display.Info` | screen size at start | `mlx_get_screen_size` | OK |
| `display.set_caption` | window title | title argument of `mlx_new_window` | OK |
| `display.flip` | show the frame | `mlx_do_sync` | **Partial**: MLX has no double buffer, so it may flicker |
| `image.load` (PNG) | read `assets/` | `mlx_png_file_to_image` | **Not verified**: not in the Linux header (XPM only); Python MLX has it, reported unreliable |
| `Surface(size)` | resized picture | `mlx_new_image` | OK |
| `Surface.get_at`, `set_at` | copy pixels | memory from `mlx_get_data_addr` | OK |
| `Surface.get_width`, `get_height` | picture size | width and height returned by the image loader | OK |
| `Surface.blit` (window only) | show a picture | `mlx_put_image_to_window` | OK for opaque pictures |
| `SRCALPHA` and alpha in `blit` | transparent sprites and letters | none in Linux C for a `mlx_new_image` image | **Not verified**: Linux C clips only XPM-loaded images |
| `event.get` | read events | `mlx_loop` with hooks | **Partial**: pygame is polled, MLX calls you back |
| `QUIT` | close button | `mlx_hook` event 17 (Python MLX: 33) | OK |
| `KEYDOWN`, `event.key` | key press | `mlx_hook` event 2, `keycode` | OK; the numbers of special keys differ |
| `K_*` constants | key codes | X11 key codes | **Partial**: same for letters, digits, space; others differ |
| `WINDOWFOCUSLOST` | auto pause | `mlx_hook` event 10 (FocusOut) | OK in Linux C; **not verified** in Python MLX |
| `quit` | close | `mlx_destroy_window`, `mlx_destroy_display` | OK (Python MLX: `mlx_release`) |

`pygame.error`, `pygame.Surface` and `pygame.event.Event` also appear, as an
exception and as type hints; they draw nothing.

Timing uses Python's `time` module; an MLX program would use
`mlx_loop_hook`.

Not used: `pygame.draw`, `pygame.font`, `pygame.transform`,
`Surface.fill`, `event.unicode`.
