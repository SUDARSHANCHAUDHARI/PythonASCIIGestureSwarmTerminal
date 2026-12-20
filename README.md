# PythonASCIIGestureSwarmTerminal

**Web version:** https://gestureswarm.three.sudarshantechlabs.com

![License: MIT](https://img.shields.io/badge/license-MIT-green) ![Python 3](https://img.shields.io/badge/python-3-blue) ![Terminal](https://img.shields.io/badge/platform-terminal-lightgrey)

> A swarm of a thousand glowing darts, drawn in coloured ASCII letters right in your terminal. Lead it with the mouse and change its shape with a key: a flowing stream, a rain of swords under a golden ring, a burst, or a spinning ball.

PythonASCIIGestureSwarmTerminal is the terminal version of the ASCII gesture swarm. Green and gold darts fly over a night sky as one swarm, each with a bright head and a fading tail. Move the mouse and the swarm streams after it; press `2` and the darts turn into swords that rain down under a double golden ring; press `3` or click and the swarm bursts into a ring; press `4` and it pulls into a tight ball spinning around the pointer. Left alone, it changes shape by itself. It is a single Python file with no dependencies, for anyone who wants a swarm in a terminal window.

## Screenshots

![PythonASCIIGestureSwarmTerminal screenshot 1](screenshots/screenshot-1.jpg)
![PythonASCIIGestureSwarmTerminal screenshot 2](screenshots/screenshot-2.jpg)
![PythonASCIIGestureSwarmTerminal screenshot 3](screenshots/screenshot-3.jpg)
![PythonASCIIGestureSwarmTerminal screenshot 4](screenshots/screenshot-4.jpg)
![PythonASCIIGestureSwarmTerminal screenshot 5](screenshots/screenshot-5.jpg)

## Overview

`gesture_swarm.py` runs the same seeded simulation as the three.js twin, [ThreeJSASCIIGestureSwarm](https://github.com/SUDARSHANCHAUDHARI/ThreeJSASCIIGestureSwarm), ported line for line, so every dart and star comes out the same in both. The web version follows your hand through the camera; here the mouse is the hand and the number keys stand in for the gestures. The swarm is drawn one character per terminal cell, in 24-bit colour. The sky and stars never move, so they are worked out once per terminal size; each frame only draws the darts and their glow.

## Features

- **Swarm** (`1`): the darts stream along the path the pointer took over the last three seconds, rippling like a flock of starlings. Sweep the mouse and the swarm stretches out behind it.
- **Sword rain** (`2`): every dart becomes a small sword with a guard and a pommel. The swords fly up, then rain down in columns at different depths under a double golden ring.
- **Burst** (`3`, or a click): the swarm is thrown outward and settles into a hollow ring around the pointer, every dart pointing out.
- **Vortex ball** (`4`): the darts close into a tight ball around the pointer, each one circling on its own tilted orbit.
- **Tour** (`0` or `T`): with no input the swarm changes shape by itself every 9 seconds and the hand point drifts slowly across the sky. Picking a shape ends the tour.
- Darts have depth: far ones are smaller, dimmer and closer to the middle. Each has a white-hot head and a fading tail and points the way it flies.
- A status line such as `gesture swarm · sword rain · tour, next in 7 s · 1000 darts`.
- Follows the terminal size and starts the swarm again on resize, down to a 40 × 16 minimum.
- A snapshot mode (`--at`) that prints one plain-text frame and exits, with the size settable through `COLUMNS` and `LINES`.

## Usage

```sh
git clone https://github.com/SUDARSHANCHAUDHARI/PythonASCIIGestureSwarmTerminal.git
cd PythonASCIIGestureSwarmTerminal
python3 gesture_swarm.py
```

The swarm fills the terminal and follows it when you resize the window. Shrink the terminal font (`Cmd -`) for finer darts. Quit with `Q`, `Esc` or `Ctrl-C`; the terminal is restored on the way out.

## Keys

- Mouse move: lead the swarm (in terminals that report mouse movement; elsewhere a click moves the hand point)
- Mouse click: burst the swarm at that spot
- `1` swarm, `2` sword rain, `3` burst, `4` vortex ball
- `0` or `T` tour
- `Space` pause and resume
- `R` restart the swarm
- `Q` or `Esc` quit

## Options

- `--form {tour,swarm,rain,burst,ball}`: the starting shape (default `tour`).
- `--at T` prints one plain-text frame (no colour codes) at `T` seconds and exits. Handy for a quick look or a test:

  ```sh
  python3 gesture_swarm.py --at 12
  python3 gesture_swarm.py --form ball --at 5
  ```

- The frame size follows the terminal. Set `COLUMNS` and `LINES` to pick a size, for example `COLUMNS=100 LINES=34 python3 gesture_swarm.py --at 12`. The smallest size is 40 × 16.

## Requirements

- Python 3, standard library only. Nothing to install.
- A terminal with truecolor (24-bit) support, such as iTerm2, Kitty, WezTerm or Windows Terminal.
- The keys and the mouse need a POSIX terminal (macOS or Linux). Elsewhere the swarm plays its tour without controls.

## How It Works

- **Simulation.** `make_sim`, `step_sim`, `set_form`, `set_hand` and `poke` are a line-for-line port of the three.js page's simulation: the same mulberry32 generator, integer hash and value noise, the same constants, the same order of steps and random draws, and the same drawing code. The view is 60 units tall; a terminal cell is treated as twice as tall as it is wide.
- **Springs.** Each of the 1000 darts is pulled toward a target by a spring with damping. The shape decides the target: a point on the pointer's recent path plus the dart's own offset (swarm), its own column with a steady fall (sword rain), a point on a hollow ring (burst), or a point on its own tilted orbit (vortex ball). Long frames are split into steps of at most 1/30 s.
- **Depth.** Every dart has a depth z and is drawn at scale 80 / (80 + z) around the middle of the view.
- **Each frame.** `render()` starts from the sky and stars, worked out once per terminal size, draws the darts, swords and ring so the brightest colour wins in each cell, then adds a soft glow around one dart in eight, the ring and the flash of a burst. Each cell's letter is picked by its brightest channel from ` .,:-~=+*vxo%#&W@`. At 160 × 48 a frame takes about 10 to 15 ms.
- **Mouse.** The script turns on SGR mouse reporting with movement (modes 1000, 1003 and 1006), so the swarm follows the pointer without a click.

## Tech Stack

- **Language**: Python 3, standard library only — no `pip install`, no `requirements.txt`
- **Rendering**: 24-bit ANSI escape codes, one character per terminal cell, chosen by brightness from ` .,:-~=+*vxo%#&W@`
- **Input**: `termios` and `tty` for cbreak-mode keys and SGR mouse reports, both optional — without them (Windows) the swarm plays without controls
- **Maths**: hash, value noise, spring steering and drawing ported from the three.js twin's simulation
- **Build**: none

## License

MIT © 2026 Sudarshan Kishor Chaudhari (SudarshanTechLabs) — see [LICENSE](LICENSE).

---

## About

I'm Sudarshan Kishor Chaudhari, a Senior Quality Engineer, Test Automation specialist, and AI systems builder based in Bangkok, Thailand.

I have 13+ years of experience in software quality engineering, working across SaaS, fintech, gaming, web, mobile, cloud, and digital signage platforms. My background combines hands-on test automation with QA leadership, test strategy, CI/CD, release quality, production investigation, and cross-platform validation.

Alongside my professional QA career, I run [SudarshanTechLabs](https://sudarshantechlabs.com/), my independent engineering and product lab where I design, build, test, and ship software across Android, web, AI, cybersecurity, developer tooling, and cross-platform applications.

### What I work on

- ⚙️ **Quality Engineering & Test Automation** — Playwright, Selenium, Cypress, Appium, API testing, automation frameworks, end-to-end testing, CI/CD, release gates, GitHub Actions, risk-based testing, and production validation
- 🤖 **AI Systems & Automation** — AI agents, multi-agent orchestration, MCP servers, AI-assisted QA, prompt tooling, developer workflows, automation systems, and Claude Code plugins
- 📱 **Mobile & Cross-Platform Applications** — Android applications built with Kotlin and Jetpack Compose, Google Play releases, automated build and publishing pipelines, and cross-platform development spanning iOS, web, Windows, and macOS
- 🌐 **Web Applications & Platforms** — Full-stack applications using Next.js, TypeScript, Firebase, Cloudflare, REST APIs, and modern web infrastructure
- 🛠️ **Developer Tooling & CLI Engineering** — Rust, Python, TypeScript, CLI utilities, multi-repository tooling, build automation, release tooling, and engineering productivity systems
- 🛡️ **Cybersecurity & Observability** — Threat detection, log analysis, security auditing, vulnerability assessment, monitoring, and security-focused developer tools
- 📺 **Digital Signage & Device Platforms** — Content validation, playback testing, device compatibility, production investigation, monitoring, and QA across diverse hardware and operating-system environments

My work sits at the intersection of quality engineering, automation, AI, and software development. I approach products with a QA mindset from the beginning: understanding failure modes, designing for testability, automating repetitive work, and building release confidence into the engineering process.

Through SudarshanTechLabs, I also build products and tools from idea to production, covering architecture, development, testing, CI/CD, release automation, monitoring, and ongoing maintenance.

🌐 [sudarshantechlabs.com](https://sudarshantechlabs.com/) · 💼 [LinkedIn](https://linkedin.com/in/sudarshan-chaudhari) · 🐙 [GitHub](https://github.com/SUDARSHANCHAUDHARI) · ✉️ [sunny.sudarshan@gmail.com](mailto:sunny.sudarshan@gmail.com)
