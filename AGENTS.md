# PythonASCIIGestureSwarmTerminal Repository Instructions

## Scope

PythonASCIIGestureSwarmTerminal is a single Python 3 script, `gesture_swarm.py`, that draws a swarm of glowing darts over a night sky in the terminal with 24-bit ANSI colour. It uses the standard library only and has no build step. Do not add third-party packages, a framework, a backend, a camera library or analytics unless the project owner explicitly asks.

## Behavior contracts

- Standard library only. `termios` and `tty` are optional: without them (non-POSIX) the swarm plays its tour without keyboard or mouse controls.
- The simulation (from `TAU` down to `emit_dynamic`) is a line-for-line port of the `SIM-START` ... `SIM-END` block in the three.js page (`ThreeJSASCIIGestureSwarm/index.html`): same constants, same mulberry32 `Rng`, same `hash2` and `vnoise`, same step order, the same order of random draws and the same emitters, so the same seed gives the same darts, stars and shapes in both. Keep the two in step.
- The view is `WORLD_H` = 60 units tall with y up from the bottom edge, and as wide as the terminal's shape allows; a terminal cell counts as twice as tall as it is wide. Every dart has a depth z and is drawn at scale `FOCAL / (FOCAL + z)` around the middle of the view. A resize starts the swarm again.
- `N_DARTS` = 1000 darts on damped springs, in four shapes (`FORMS`): `swarm` (follows the hand's recent path), `rain` (sword rain in columns under a double gold ring), `burst` (a hollow ring around the hand, darts pointing out) and `ball` (a vortex ball of tilted orbits). The tour changes shape every `TOUR_EVERY` = 9 s; picking a shape ends it, `0` or `T` starts it again. After `HAND_IDLE` = 3 s without mouse movement the hand drifts along `idle_path`.
- Mouse: with SGR motion reporting (modes 1000, 1003 and 1006) a move is `set_hand`; a left click is `poke` (move the hand there and burst). Terminals without motion reports still send clicks.
- Rendering: the sky gradient, stars stamped once per terminal size in `Canvas`, then darts, swords and the ring with a max blend per channel (the brightest colour wins), then the additive glow. The glyph comes from the brightest channel over the 17-glyph ramp ` .,:-~=+*vxo%#&W@`, the same rule as the three.js page.
- `--at T` runs the swarm from 0 to T seconds in 1/30 s steps and prints one plain-text frame (no escape codes) plus the status line, sized to the terminal (`COLUMNS` and `LINES` win), and exits 0. `--form` sets the start (`tour`, `swarm`, `rain`, `burst`, `ball`).
- The live view needs at least 40 × 16; below that it shows "Make the terminal at least 40x16." instead of drawing.
- On every exit (`Q`, `Esc`, Ctrl+C or an error) the terminal is restored: input mode, mouse reporting off, cursor shown, alternate screen left.
- Change the look only when the project owner asks, one part at a time.

## Verification

Byte-compile the script and print snapshots before committing:

```sh
python3 -m py_compile gesture_swarm.py
COLUMNS=100 LINES=34 python3 gesture_swarm.py --at 12                # exit 0: 33 rows up to 100 characters wide, then "gesture swarm · sword rain · tour, next in 7 s · 1000 darts ..."
COLUMNS=100 LINES=34 python3 gesture_swarm.py --form burst --at 3    # exit 0: the burst, "gesture swarm · burst · hand control · 1000 darts ..."
COLUMNS=30 LINES=10 python3 gesture_swarm.py --at 1                  # exit 0: "Make the terminal at least 40x16."
```

`py_compile` writes `__pycache__/`, which Git ignores. If the simulation changes, make the same change in the three.js page and compare the two: build `make_sim(aspect, seed, form)` here and `makeSim(aspect, seed, form)` there for each start form and a few aspects and seeds, step both at 1/30 s with hand moves, clicks and shape changes on the way, and compare the darts (position, velocity, heading), the trail, the halo, the timers, the emitted points (static and moving) and the status text: the numbers must agree to about 1e-12 and the strings exactly.

A frame must render well under 100 ms at 160 × 48. The live view, colours, keys and mouse only show in a real terminal, so ask the owner to run `python3 gesture_swarm.py` and confirm. Do not use screenshots or recordings unless the project owner explicitly authorizes that exact action in the current request.

## Repository safety

- Use `SUDARSHANCHAUDHARI <sunny.sudarshan@gmail.com>` for Git operations.
- Stage files explicitly; do not use `git add .`.
- Never commit `.env*`, credentials, private keys, host-local state, or generated caches.
- This repository is **public**: the project owner approved public visibility on 2026-12-05. Everything committed here is world-readable, so never add anything that should not be.
- Do not add GitHub Actions workflows.
