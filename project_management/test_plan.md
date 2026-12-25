# Acceptance test plan

Automated tests: `make test` (config, highscores, maze, rules).

| Feature | Method | Result |
|---|---|---|
| Bad config files and values | unit tests | pass |
| Highscore limits and corrupt file | unit tests | pass |
| All maze sizes 7x7 to 40x36 load, all cells reachable | script | pass |
| All 10 levels completable | invincible bot | pass |
| Menu, play, frightened, help, name screens | screenshots, no display | pass |
| Keyboard play in a real window | manual | to do |
| Name entry with letters, digits and keypad | manual | to do |
| Maximise and resize the window | manual | to do |
| Pause, resume, return to menu | manual | to do |
| Every cheat key | manual | to do |
| Name entry and top 10 after restart | manual | to do |
| Packaged build on target system | manual | to do |
| itch.io download then launch | manual | to do |

## Bugs found and fixed
| Bug | Fix |
|---|---|
| Sprite drawing crashed (negative number to a fractional power) | clamp to 0 |
| Larger default mazes nearly exceeded the 90 s limit | smaller default sizes |
