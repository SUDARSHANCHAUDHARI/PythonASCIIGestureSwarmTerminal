#!/usr/bin/env python3
"""ASCII gesture swarm for the terminal (truecolor, no dependencies).

Run:       python3 gesture_swarm.py [--form tour|swarm|rain|burst|ball]
Snapshot:  python3 gesture_swarm.py --at 12 [--form FORM]   (one plain-text frame)

Keys:  1 swarm · 2 sword rain · 3 burst · 4 vortex ball · 0 or T tour · Space pause · R restart · Q/Esc quit
Mouse: move it to lead the swarm (in terminals that report mouse motion); click to burst the swarm at that spot.
Tip:   shrink the terminal font (Cmd -) for more detail; the swarm scales to fit.

The simulation is a line-for-line port of the SIM-START ... SIM-END block in the three.js page
(ThreeJSASCIIGestureSwarm/index.html). Keep the two in step. The view is WORLD_H units tall with y up from the
bottom edge; x runs across. Every dart also has a depth z: it is drawn at scale FOCAL / (FOCAL + z) around the
middle of the view, so far darts are smaller, dimmer and closer to the middle.
"""
import argparse
import math
import os
import re
import select
import shutil
import sys
import time

try:
    import termios
    import tty
except ImportError:  # non-POSIX: run without keyboard or mouse controls
    termios = tty = None

# ---------- simulation (port of the page's SIM block) ----------
TAU = math.tau
FORMS = ["swarm", "rain", "burst", "ball"]
FORM_NAMES = {"swarm": "swarm", "rain": "sword rain", "burst": "burst", "ball": "vortex ball"}
WORLD_H = 60
N_DARTS, N_STARS = 1000, 260
FOCAL, Z_NEAR, Z_FAR = 80, -20, 25
DART_L, SWORD_L, STEP = 2.2, 4.4, 0.3
TRAIL_N, TRAIL_DT = 80, 0.04          # the hand's path, sampled every TRAIL_DT s, that the swarm streams along
HAND_IDLE, TOUR_EVERY = 3, 9          # with no hand for HAND_IDLE s it drifts on its own; the tour changes shape every TOUR_EVERY s
BURST_R, BURST_KICK, BALL_R, VMAX = 16, 42, 8, 60
HALO_Y = 0.84                         # the sword rain's ring floats at this fraction of the view's height
GOLD, GREENS = (1.0, 0.74, 0.18), ((0.22, 1.0, 0.42), (0.5, 1.0, 0.26), (0.2, 0.92, 0.62))
M32 = 0xFFFFFFFF


def imul(a, b):
    return (a * b) & M32


class Rng:
    """mulberry32, bit for bit the same as the page's rng()."""

    def __init__(self, seed):
        self.a = seed & M32

    def __call__(self):
        self.a = (self.a + 0x6D2B79F5) & M32
        t = self.a
        t = imul(t ^ (t >> 15), t | 1)
        t ^= (t + imul(t ^ (t >> 7), t | 61)) & M32
        return ((t ^ (t >> 14)) & M32) / 4294967296

    def uniform(self, lo, hi):
        return lo + (hi - lo) * self()


def hash2(x, y):
    h = (imul(x & M32, 374761393) + imul(y & M32, 668265263)) & M32
    h = imul(h ^ (h >> 13), 1274126177)
    return ((h ^ (h >> 16)) & M32) / 4294967296


def vnoise(x, y):
    xi, yi = math.floor(x), math.floor(y)
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    a, b, c, d = hash2(xi, yi), hash2(xi + 1, yi), hash2(xi, yi + 1), hash2(xi + 1, yi + 1)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v


def clamp(x, lo, hi):
    return min(hi, max(lo, x))


class Obj:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def make_sim(aspect, seed=1, form="tour"):
    Wu, H = WORLD_H * aspect, WORLD_H
    sim = Obj(seed=seed, Wu=Wu, Hu=H, t=0.0, r=Rng(seed * 977 + 13), form="swarm", tour=True, tourTimer=TOUR_EVERY,
              hand=[Wu / 2, H / 2], handT=-1e9, trail=[], trailAcc=0.0, halo=0.0, flash=0.0, darts=[], stars=[])
    r = sim.r
    for _ in range(N_STARS):
        x = r() * Wu
        y = r() * H
        b = 0.06 + 0.3 * r() * r()
        sim.stars.append((x, y, b))
    for i in range(N_DARTS):
        cz, ph = 1 - 2 * (i + 0.5) / N_DARTS, i * 2.399963229728653    # the burst: all the way round, a little depth
        dl = math.sqrt(1 + 0.1225 * cz * cz)
        dr = [math.cos(ph) / dl, math.sin(ph) / dl, 0.35 * cz / dl]
        ta = math.acos(1 - 2 * r())                                    # the vortex orbit: an axis in any direction
        tb = r() * TAU
        n = (math.sin(ta) * math.cos(tb), math.cos(ta), math.sin(ta) * math.sin(tb))
        ul = math.sqrt(n[1] * n[1] + n[0] * n[0])
        u = [n[1] / ul, -n[0] / ul, 0] if ul > 1e-6 else [1, 0, 0]     # n × z, then normalised
        w = [n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]]   # n × u
        gold = r() < 0.28
        g = GREENS[math.floor(r() * 3)]
        x = r() * Wu
        y = r() * H
        z = Z_NEAR + (Z_FAR - Z_NEAR) * r()
        lag = r()
        off = [r() * 2 - 1, r() * 2 - 1, r() * 2 - 1]
        wph = r() * TAU
        colX = Wu / 2 + (r() - 0.5) * Wu * 1.4
        colZ = Z_NEAR + (Z_FAR - Z_NEAR) * r()
        fall = 6 + 10 * r()
        rr = r()
        th = r() * TAU
        om = 2.2 + r()
        sim.darts.append(Obj(p=[x, y, z], v=[0.0, 0.0, 0.0], o=[1.0, 0.0, 0.0], col=GOLD if gold else g, lag=lag, off=off,
                             wph=wph, colX=colX, colZ=colZ, fall=fall, dir=dr, rr=rr, u=u, w=w, th=th, om=om))
    for _ in range(TRAIL_N):
        sim.trail.append([sim.hand[0], sim.hand[1]])
    set_form(sim, form)
    return sim


def idle_path(sim):
    """The hand's own path when nobody is moving it: a slow figure across the middle of the view."""
    return (sim.Wu * (0.5 + 0.32 * math.sin(0.45 * sim.t)), sim.Hu * (0.52 + 0.22 * math.sin(0.71 * sim.t + 1)))


def set_hand(sim, x, y):
    sim.hand[0] = x
    sim.hand[1] = y
    sim.handT = sim.t


def enter_form(sim, form):
    sim.form = form
    if form == "burst":
        kick(sim)
    if form == "rain":
        for d in sim.darts:                  # the swords fly up first, then rain down
            d.v[1] += 20 + 30 * d.rr


def set_form(sim, form):
    """A key or click: picks the shape and ends the tour. 'tour' starts the tour again. Anything else is ignored."""
    if form == "tour":
        sim.tour = True
        sim.tourTimer = TOUR_EVERY
        return True
    if form not in FORMS:
        return False
    sim.tour = False
    enter_form(sim, form)
    return True


def kick(sim):
    """The burst: every dart is thrown outward along its own direction."""
    for d in sim.darts:
        f = BURST_KICK * (0.6 + 0.4 * d.rr)
        d.v[0] += d.dir[0] * f
        d.v[1] += d.dir[1] * f
        d.v[2] += d.dir[2] * f
    sim.flash = 1


def poke(sim, x, y):
    """A click at (x, y): the hand jumps there and the swarm bursts from it."""
    set_hand(sim, x, y)
    set_form(sim, "burst")
    return "burst"


def step_dart(sim, d, i, dt):
    p, v, f, t, hx, hy = d.p, d.v, sim.form, sim.t, sim.hand[0], sim.hand[1]
    aim = None
    if f == "swarm":                         # stream along the hand's recent path, in a loose rippling flock
        q = sim.trail[math.floor(d.lag * (TRAIL_N - 1))]
        tx = q[0] + d.off[0] * 10
        ty = q[1] + d.off[1] * 4.5 + 5 * math.sin(1.6 * t + d.lag * 10)
        tz = d.off[2] * 12
        a0 = 4 * (tx - p[0]) - 2.6 * v[0] + 12 * (vnoise(p[0] * 0.15 + t * 0.4, p[1] * 0.15 + i * 0.013) - 0.5)
        a1 = 4 * (ty - p[1]) - 2.6 * v[1] + 12 * (vnoise(p[0] * 0.15 + 7.3, p[1] * 0.15 - t * 0.4) - 0.5)
        a2 = 4 * (tz - p[2]) - 2.6 * v[2]
    elif f == "rain":                        # fall in columns, swords pointing down
        a0 = 5 * (d.colX - p[0]) - 3.5 * v[0]
        a1 = 1.2 * (-d.fall - v[1])
        a2 = 5 * (d.colZ - p[2]) - 3.5 * v[2]
        aim = (0, -1, 0)
    elif f == "burst":                       # a hollow shell around the hand, every dart pointing out
        R = BURST_R * (0.5 + 0.5 * d.rr) * (1 + 0.06 * math.sin(2 * t + d.wph))
        a0 = 7 * (hx + d.dir[0] * R - p[0]) - 4.2 * v[0]
        a1 = 7 * (hy + d.dir[1] * R - p[1]) - 4.2 * v[1]
        a2 = 7 * (d.dir[2] * R - p[2]) - 4.2 * v[2]
        aim = d.dir
    else:                                    # a tight ball spinning around the hand, each dart on its own tilted orbit
        d.th += d.om * dt
        c, s, R = math.cos(d.th), math.sin(d.th), BALL_R * (0.85 + 0.15 * d.rr)
        a0 = 22 * (hx + R * (d.u[0] * c + d.w[0] * s) - p[0]) - 7 * v[0]
        a1 = 22 * (hy + R * (d.u[1] * c + d.w[1] * s) - p[1]) - 7 * v[1]
        a2 = 22 * (R * (d.u[2] * c + d.w[2] * s) - p[2]) - 7 * v[2]
        aim = (d.w[0] * c - d.u[0] * s, d.w[1] * c - d.u[1] * s, d.w[2] * c - d.u[2] * s)
    v[0] += a0 * dt
    v[1] += a1 * dt
    v[2] += a2 * dt
    sp = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if sp > VMAX:
        k = VMAX / sp
        v[0] *= k
        v[1] *= k
        v[2] *= k
    p[0] += v[0] * dt
    p[1] += v[1] * dt
    p[2] += v[2] * dt
    if f == "rain" and p[1] < -0.3 * sim.Hu:  # a sword that falls out of view comes in again at the top
        p[1] += 1.6 * sim.Hu
    if aim is None:
        aim = (v[0] / sp, v[1] / sp, v[2] / sp) if sp > 0.5 else d.o
    e, o = min(1, dt * 10), d.o
    o[0] += (aim[0] - o[0]) * e
    o[1] += (aim[1] - o[1]) * e
    o[2] += (aim[2] - o[2]) * e
    ol = math.sqrt(o[0] * o[0] + o[1] * o[1] + o[2] * o[2])
    if ol > 1e-9:
        o[0] /= ol
        o[1] /= ol
        o[2] /= ol


def step_once(sim, dt):
    sim.t += dt
    if sim.tour:
        sim.tourTimer -= dt
        if sim.tourTimer <= 0:
            sim.tourTimer += TOUR_EVERY
            enter_form(sim, FORMS[(FORMS.index(sim.form) + 1) % len(FORMS)])
    if sim.t - sim.handT > HAND_IDLE:
        q, k = idle_path(sim), min(1, dt * 1.5)
        sim.hand[0] += (q[0] - sim.hand[0]) * k
        sim.hand[1] += (q[1] - sim.hand[1]) * k
    sim.trailAcc += dt
    while sim.trailAcc >= TRAIL_DT:
        sim.trailAcc -= TRAIL_DT
        sim.trail.pop()
        sim.trail.insert(0, [sim.hand[0], sim.hand[1]])
    sim.halo += ((1 if sim.form == "rain" else 0) - sim.halo) * min(1, dt * 2)
    sim.flash = max(0, sim.flash - dt * 1.8)
    for i, d in enumerate(sim.darts):
        step_dart(sim, d, i, dt)


def step_sim(sim, dt):
    """Long frames are split into steps of at most 1/30 s, so the springs stay steady."""
    n = max(1, math.ceil(dt * 30 - 1e-9))
    h = dt / n
    for _ in range(n):
        step_once(sim, h)


def status_text(sim):
    mode = "tour, next in %d s" % math.ceil(sim.tourTimer) if sim.tour else "hand control"
    return "gesture swarm · %s · %s · %d darts" % (FORM_NAMES[sim.form], mode, len(sim.darts))


# ---- drawing as points: push(x, y, r, g, b, size, layer). Layers: 0 stars (static), 1 darts, swords and the ring
# (brightest wins where they overlap), 2 soft additive glow.
def emit_static(sim, push):
    for s in sim.stars:
        push(s[0], s[1], s[2] * 0.8, s[2] * 0.86, s[2], 0.3, 0)


def emit_dart(push, d, x, y, s, k, grow):
    c, o = d.col, d.o
    sp = math.sqrt(d.v[0] * d.v[0] + d.v[1] * d.v[1] + d.v[2] * d.v[2])
    ln = DART_L * s * grow * (0.75 + 0.8 * min(1, sp / 30))
    n = max(1, math.ceil(ln / STEP - 1e-9))
    for j in range(n + 1):
        f = j / n
        b = k * (1 - 0.8 * f)
        wh = 0.35 if j == 0 else 0                                       # a white-hot head and a fading tail
        push(x - o[0] * ln * f, y - o[1] * ln * f, (c[0] + (1 - c[0]) * wh) * b, (c[1] + (1 - c[1]) * wh) * b,
             (c[2] + (1 - c[2]) * wh) * b, 0.34 * s, 1)


def emit_sword(push, d, x, y, s, k):
    c, L = d.col, SWORD_L * s
    g = 0.74 * L                                                         # the point at (x, y), the guard g above it
    h = 0
    while h <= g:
        b = k * (0.45 + 0.55 * h / g)
        push(x, y + h, c[0] * b, c[1] * b, c[2] * b, 0.38 * s, 1)
        h += STEP
    q = -0.2 * L
    while q <= 0.2 * L + 1e-9:
        push(x + q, y + g, (c[0] + (1 - c[0]) * 0.3) * k, (c[1] + (1 - c[1]) * 0.3) * k, (c[2] + (1 - c[2]) * 0.3) * k, 0.36 * s, 1)
        q += STEP
    h = g + STEP
    while h <= L:
        push(x, y + h, c[0] * k * 0.7, c[1] * k * 0.7, c[2] * k * 0.7, 0.34 * s, 1)
        h += STEP
    push(x, y + L + 0.15 * s, k, k * 0.95, k * 0.8, 0.42 * s, 1)       # pommel


def emit_halo(sim, push):
    cx, cy, t, hk = sim.Wu / 2 + (sim.hand[0] - sim.Wu / 2) * 0.35, HALO_Y * sim.Hu, sim.t, sim.halo
    for ring in range(2):
        R = min(0.2 * sim.Wu, 22) * (1 - 0.09 * ring)
        ry, n = R * 0.17, 220
        for j in range(n):
            a = j / n * TAU + (-0.25 if ring else 0.3) * t
            x, y = cx + R * math.cos(a), cy + ry * math.sin(a)
            b = hk * (0.7 + 0.3 * math.sin(5 * a - 3 * t))
            push(x, y, b, b * 0.88, b * 0.6, 0.44, 1)
            if j % 6 == 0:
                push(x, y, 0.3 * hk, 0.18 * hk, 0.05 * hk, 4.5, 2)


def emit_dynamic(sim, push):
    cx, cy, swords = sim.Wu / 2, sim.Hu / 2, sim.halo > 0.5
    grow = 1.7 if sim.form == "burst" else 1.3 if sim.form == "ball" else 1
    for i, d in enumerate(sim.darts):
        p = d.p
        s = FOCAL / (FOCAL + p[2])
        x, y = cx + (p[0] - cx) * s, cy + (p[1] - cy) * s
        k = 0.5 + 0.55 * clamp((s - 0.76) / 0.57, 0, 1)                  # near darts brighter
        if swords:
            emit_sword(push, d, x, y, s, k)
        else:
            emit_dart(push, d, x, y, s, k, grow)
        if i % 8 == 0:
            push(x, y, d.col[0] * 0.09 * k, d.col[1] * 0.09 * k, d.col[2] * 0.09 * k, 3.4 * s, 2)
    if sim.halo > 0.02:
        emit_halo(sim, push)
    if sim.flash > 0.01:
        push(sim.hand[0], sim.hand[1], 0.25 * sim.flash, 0.6 * sim.flash, 0.35 * sim.flash, 30 * sim.flash, 2)


# ---------- terminal rendering (ports the page's sky shader; static cells are cached) ----------
RAMP = " .,:-~=+*vxo%#&W@"
BG = (4, 6, 14)
SEED = 1
FPS = 24
MIN_W, MIN_H = 40, 16
START_FORMS = ["tour"] + FORMS
MOUSE_ON = "\x1b[?1000h\x1b[?1003h\x1b[?1006h"     # SGR reports for clicks and, where the terminal allows, motion
MOUSE_OFF = "\x1b[?1000l\x1b[?1003l\x1b[?1006l"
MOUSE_RE = re.compile(r"\x1b\[<(\d+);(\d+);(\d+)([Mm])")
ESC_PREFIX_RE = re.compile(r"\x1b[\[O](<[\d;]*)?")


def sky(y):
    """The page's sky shader: deep navy, a touch lighter low down, kept below the first glyph."""
    k = (1 - y / WORLD_H) ** 6
    return [0.004 + 0.004 * k, 0.005 + 0.0015 * k, 0.012 + 0.006 * k]  # stays under the first glyph: no false horizon


class Canvas:
    """Everything that never moves, worked out once per terminal size: the sky colour of every cell, with the stars
    stamped into their cells."""

    def __init__(self, W, rows, sim):
        self.W, self.rows = W, rows
        self.cu, self.ru = sim.Wu / W, WORLD_H / rows
        self.base = []
        for r in range(rows):
            col = sky((rows - 1 - r + 0.5) * self.ru)
            self.base.append([list(col) for _ in range(W)])

        def push(x, y, r, g, b, size, layer):
            c, rr = self.cell(x, y)
            if 0 <= c < W and 0 <= rr < rows:
                self.base[rr][c] = [r, g, b]

        emit_static(sim, push)

    def cell(self, x, y):
        return math.floor(x / self.cu), self.rows - 1 - math.floor(y / self.ru)


def render(sim, cv):
    W, rows, cu, ru = cv.W, cv.rows, cv.cu, cv.ru
    col = [[c[:] for c in row] for row in cv.base]
    glow = []

    def push(x, y, r, g, b, size, layer):
        if layer == 2:
            glow.append((x, y, r, g, b, size))
            return
        c = math.floor(x / cu)
        rr = rows - 1 - math.floor(y / ru)
        if 0 <= c < W and 0 <= rr < rows:                                   # the brightest colour wins, as on the page
            cell = col[rr][c]
            if r > cell[0]:
                cell[0] = r
            if g > cell[1]:
                cell[1] = g
            if b > cell[2]:
                cell[2] = b

    emit_dynamic(sim, push)
    for x, y, r, g, b, size in glow:                                        # soft additive glow
        rad = size / 2
        ca0, rb = cv.cell(x - rad, y - rad)
        ca1, ra = cv.cell(x + rad, y + rad)
        for rr in range(max(0, ra), min(rows, rb + 1)):
            cy = (rows - 1 - rr + 0.5) * ru
            for c in range(max(0, ca0), min(W, ca1 + 1)):
                d = math.hypot((c + 0.5) * cu - x, cy - y) / rad
                if d < 1:
                    f = (1 - d) ** 2
                    cell = col[rr][c]
                    cell[0] += r * f
                    cell[1] += g * f
                    cell[2] += b * f

    chars, colours = [], []
    n = len(RAMP)
    for row in col:
        crow, ccol = [], []
        for rr, gg, bb in row:
            lum = max(rr, gg, bb)
            idx = int(min(0.999, max(0.0, lum ** 0.75 * 1.1 if lum > 0 else 0.0)) * n)
            crow.append(RAMP[idx])
            k = (0.45 + 0.75 * lum) / max(lum, 1e-3)
            ccol.append((min(255, max(0, int(rr * k * 255))), min(255, max(0, int(gg * k * 255))),
                         min(255, max(0, int(bb * k * 255)))))
        chars.append(crow)
        colours.append(ccol)
    return chars, colours


def status(sim, paused, W, last_click):
    line = " " + status_text(sim) + (" · paused" if paused else "") + (" · " + last_click if last_click else "")
    line += " · 1-4 0 click Space R Q"
    return line[:W].ljust(W)


def to_ansi(ch, co, line):
    out = ["\x1b[H", "\x1b[48;2;%d;%d;%dm" % BG]
    last = None
    for crow, ccol in zip(ch, co):
        for s, rgb in zip(crow, ccol):
            if rgb != last:
                out.append("\x1b[38;2;%d;%d;%dm" % rgb)
                last = rgb
            out.append(s)
        out.append("\r\n")
    out.append("\x1b[38;2;125;130;153m" + line)
    return "".join(out)


_pending = ""   # unfinished escape sequence carried over to the next read


def read_keys(fd):
    """Return keys pressed since the last frame: names, plus ("mouse", b, x, y, down) for SGR mouse events."""
    global _pending
    fresh = ""
    while select.select([fd], [], [], 0)[0]:
        chunk = os.read(fd, 256)
        if not chunk:
            break
        fresh += chunk.decode(errors="ignore")
    data, _pending = _pending + fresh, ""
    keys, i = [], 0
    while i < len(data):
        if data[i] == "\x1b":
            if data[i + 1:i + 2] in ("[", "O") and data[i + 2:i + 3] in ("A", "B", "C", "D"):
                i += 3                                   # arrow keys do nothing here
                continue
            m = MOUSE_RE.match(data, i)
            if m:
                keys.append(("mouse", int(m[1]), int(m[2]), int(m[3]), m[4] == "M"))
                i = m.end()
                continue
            if fresh and ESC_PREFIX_RE.fullmatch(data, i):   # split mid-sequence: finish it next frame
                _pending = data[i:]
                break
            if data.startswith("\x1b[<", i):   # malformed mouse report: skip it, never treat it as Esc
                i += 3
                continue
            keys.append("esc")
        else:
            keys.append(data[i].lower())
        i += 1
    return keys


def parse_args(argv):
    ap = argparse.ArgumentParser(description="ASCII gesture swarm for the terminal.")
    ap.add_argument("--at", type=float, metavar="T", help="print one plain-text frame at T seconds and exit")
    ap.add_argument("--form", choices=START_FORMS, default="tour",
                    help="tour (default: every shape in turn), swarm, rain, burst or ball")
    return ap.parse_args(argv)


def view_size():
    W, H = shutil.get_terminal_size((100, 40))
    return W, H - 1                      # the last row is the status line


def main():
    args = parse_args(sys.argv[1:])
    form = args.form

    def new_sim(W, rows):
        return make_sim(W / (rows * 2), SEED, form)   # a terminal cell is about twice as tall as it is wide

    if args.at is not None:
        W, rows = view_size()
        if W < MIN_W or rows < MIN_H - 1:
            print("Make the terminal at least %dx%d." % (MIN_W, MIN_H))
            return
        sim = new_sim(W, rows)
        while sim.t + 1e-9 < args.at:
            step_sim(sim, min(1 / 30, args.at - sim.t))
        ch, _ = render(sim, Canvas(W, rows, sim))
        print("\n".join("".join(r).rstrip() for r in ch))
        print(status(sim, False, W, "").rstrip())
        return

    out = sys.stdout
    fd = sys.stdin.fileno()
    old = None
    if termios and sys.stdin.isatty():
        old = termios.tcgetattr(fd)
        tty.setcbreak(fd)
    out.write("\x1b[?1049h\x1b[?25l\x1b[48;2;%d;%d;%dm\x1b[2J" % BG + (MOUSE_ON if old else ""))
    sim, cv, size, paused, last_click = None, None, None, False, ""
    last = time.monotonic()
    try:
        while True:
            now = time.monotonic()
            dt, last = min(0.1, now - last), now
            W, rows = view_size()
            if (W, rows) != size:
                size = (W, rows)
                out.write("\x1b[2J")
                if W >= MIN_W and rows >= MIN_H - 1:
                    sim = new_sim(W, rows)
                    cv = Canvas(W, rows, sim)
                    last = time.monotonic()        # building the view is not swarm time
                else:
                    sim = cv = None
            for k in read_keys(fd) if old else []:
                if isinstance(k, tuple):
                    _, b, x, y, down = k
                    if not sim or b & 64:          # wheel ignored
                        continue
                    wx, wy = (x - 0.5) * cv.cu, (rows - (y - 0.5)) * cv.ru
                    if b & 32:                     # motion: the mouse leads the swarm
                        set_hand(sim, wx, wy)
                    elif down and not b & 3:       # left button press: burst there
                        last_click = poke(sim, wx, wy)
                        form = "burst"
                    continue
                if k in ("q", "esc"):
                    return
                if not sim:
                    continue
                if k == " ":
                    paused = not paused
                elif k == "r":
                    sim, last_click = new_sim(W, rows), ""
                elif k in ("1", "2", "3", "4"):
                    form = FORMS[int(k) - 1]
                    set_form(sim, form)
                elif k in ("0", "t"):
                    form = "tour"
                    set_form(sim, form)
            if not sim:
                out.write("\x1b[H\x1b[38;2;255;255;255mMake the terminal at least %dx%d." % (MIN_W, MIN_H))
                out.flush()
                time.sleep(0.3)
                continue
            if not paused:
                step_sim(sim, dt)
            ch, co = render(sim, cv)
            out.write(to_ansi(ch, co, status(sim, paused, W, last_click)))
            out.flush()
            time.sleep(max(0.0, 1 / FPS - (time.monotonic() - now)))
    except KeyboardInterrupt:
        pass
    finally:
        if old:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
        out.write((MOUSE_OFF if old else "") + "\x1b[0m\x1b[2J\x1b[?25h\x1b[?1049l")
        out.flush()


if __name__ == "__main__":
    main()
