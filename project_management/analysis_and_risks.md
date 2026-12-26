# Analysis and risks

## Choices
| Topic | Choice | Reason |
|---|---|---|
| Graphics | pygame on a fixed canvas, scaled to the window | short code; staff allow all pygame functions |
| Rules | `World` has no graphics | testable without a window |
| Config and scores | JSON | standard library, readable |
| Ghost paths | breadth-first distance | mazes are small and have loops |
| Packaging | PyInstaller folder + zip | player needs no Python |

## Risks
| Risk | Mitigation |
|---|---|
| Re-installed maze package behaves differently | one adapter, grid validation, error screen |
| Evaluator edits the config | clamping, tests with bad values |
| Highscore file damaged or read-only | tolerant load, atomic save, message |
| PyInstaller cannot cross-compile | build on each target system |
| Team member cannot explain generated code | review every module before defense |
