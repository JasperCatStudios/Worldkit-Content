"""Draws the "Spirit energy" and "Battle" (elements, weapons, healing) effects: beams, shots and bursts, as pixel art, from formulas alone.

No picture is read or traced: every shape below is worked out here, so the result is original and free to share with the kit.
    python tools/draw-spirit-effects.py            writes sprites/spirit-effects/*.webp and sprites/battle-effects/*.webp
Needs numpy and Pillow. Each file is a strip of square frames, pointing right (see WorldKit, src/combat-map-art.js).
"""
import os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image

N, UP = 96, 2                      # frames are drawn at N x N and doubled, so the pixels stay crisp
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'sprites', 'spirit-effects')
BATTLE = os.path.join(OUT, '..', 'battle-effects')
Y, X = np.mgrid[0:N, 0:N].astype(float)
X = (X + .5) / N * 2 - 1           # -1 left .. 1 right
Y = (Y + .5) / N * 2 - 1
R, A = np.hypot(X, Y), np.arctan2(Y, X)

def hexes(s): return [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in s.split()]
# outer edge first, core last
PAL = {
    'cero': hexes('4a0510 a30d1c e8303a ff8f7a fff1e0'), 'dark': hexes('0a3a34 1fae8c 0b1512 05080a 0f1f1c'),
    'violet': hexes('241063 4a2bc4 7d6bff b9c4ff ffffff'), 'mask': hexes('2a0008 8c0a14 1a0508 d8202a ffd9c9'),
    'blue': hexes('0b2f8a 1668e0 35b4ff a5ecff ffffff'), 'black': hexes('7a0612 d3202c 2a0a10 0c0508 1a0a10'),
    'fire': hexes('7a1204 d23a08 ff8a1c ffd75a fffbe0'), 'bolt': hexes('8a5a00 e0a500 ffd93a fff39a ffffff'),
    'ice': hexes('1d5f9e 4fa9dc 93dcf5 d2f5ff ffffff'), 'petal': hexes('8c2f5c d2608f f39ab9 ffcfdc fff3f6'),
    'petaldark': hexes('5c1a44 8c2f5c b8487f d9729f f0a3be'),
    'reishi': hexes('0a4f8f 1f9fe0 62d8ff b8f5ff ffffff'), 'gold': hexes('7d4a07 d08a12 ffc53d ffe88f ffffff'),
    'steel': hexes('2f3a4a 6d7f94 b4c2d1 e4ecf3 ffffff'), 'ash': hexes('3a3340 6c6172 9c90a0 cfc5cf f2ecf0'),
    'water': hexes('0a2f6e 1766b8 2fa3e6 8fe0ff f2fdff'), 'wind': hexes('1c6b58 4fbf9c 97ecc9 d3fbe9 ffffff'), 'earth': hexes('3b2413 7a4e28 b07c45 dcb27a fbe6c0'),
    'leaf': hexes('123d12 2f7d22 6abf35 b6e86a f4ffd0'), 'shadow': hexes('0b0612 2a1246 5a2a91 9a5fd6 e3c8ff'), 'holy': hexes('a87412 f0bf3c ffe88a fff8d2 ffffff'),
    'anti': hexes('05030a 160a12 3a0a14 a3122a ff5a6a'), 'space': hexes('12104a 3a2fa0 6f6af0 7fe3ff ffffff'), 'dream': hexes('4a1a5c 9a3fb0 e07ad6 ffc4ef ffffff'),
    'steam': hexes('8f9aa3 b9c3ca d9e0e4 eef2f4 ffffff'), 'skin': hexes('5a2a22 a8604a d08a6c e8b092 f8d4ba'),
    'blood': hexes('2e0208 7a0614 c4122a f0485a ffc0c0'), 'venom': hexes('2a0f3a 5b2a7d 7fb52a b9ea4a f3ffc0'), 'green': hexes('0c5a35 1ea35c 55d98a b4f7c8 ffffff'), 'bone': hexes('5a0f18 b3262f e9d9c4 fff5e4 ffffff'),
}

def noise(seed, fx, fy, shift=0., bands=5):
    """Smooth streaks that travel: a sum of a few sines with random phases."""
    r = np.random.default_rng(seed)
    out = np.zeros_like(X)
    for _ in range(bands):
        a, b, p = r.uniform(.4, 1.) * fx, r.uniform(-1, 1) * fy, r.uniform(0, 6.28)
        out += np.sin(a * (X - shift) + b * Y + p)
    return out / bands

def paint(v, pal, cuts=(.08, .28, .5, .7, .86)):
    """A field from 0 to 1 as flat steps of colour. Nothing is half see-through: that is what makes it pixel art."""
    img = np.zeros((N, N, 4), np.uint8)
    for c, col in zip(cuts, PAL[pal]): img[v >= c] = (*col, 255)
    return img

def over(a, b):
    m = b[..., 3] > 0; a = a.copy(); a[m] = b[m]; return a

ONLY = sys.argv[2:]
JOBS, DRAW = [], {}
def job(fn):
    """Calling one of the drawing functions below only writes it down; main() then draws them side by side."""
    DRAW[fn.__name__] = fn
    return lambda *a, **k: JOBS.append((fn.__name__, a, k))
def run(j): DRAW[j[0]](*j[1], **j[2])
def save(name, frames):
    strip = np.concatenate(frames, 1)
    im = Image.fromarray(strip, 'RGBA').resize((strip.shape[1] * UP, N * UP), Image.NEAREST)
    # The elements and the plain blows are a pack of their own, for every world.
    im.save(os.path.join(BATTLE if name.startswith('Battle ') else OUT, name + '.webp'), lossless=True, quality=100, method=6)

# ---------------------------------------------------------------- beams: fills the frame from left to right
GROW = [(.45, .55), (1.1, 1.), (1.3, 1.1), (1.3, .96), (1.3, 1.08), (1.3, .8), (1.3, .42), (1.3, .15)]   # how far, how wide

@job
def beam(name, pal, width=.42, seed=1, twist=0., twin=0., cuts=(.08, .28, .5, .7, .86)):
    out = []
    for i, (far, wide) in enumerate(GROW):
        tip = far * 2 - 1
        flame = noise(seed, 9, 14, i * .35) * .16 + noise(seed + 7, 20, 25, i * .5) * .08
        w = width * wide * (1 - .55 * np.exp(-(X + 1) * 7)) * np.sqrt(np.clip((tip - X) / .35, 0, 1))
        def core(cy): return np.clip(1 - np.abs(Y - cy) / np.maximum(w * (1 + flame * 1.8), 1e-3), 0, 1)
        if twin: v = np.maximum(core(-twin), core(twin))
        elif twist:
            s = np.sin(X * 7 - i * 1.3) * w * .75
            v = np.maximum(core(0) * .8, np.clip(1 - np.abs(Y - s) / (w * .28 + 1e-3), 0, 1) * (w > .02)); v = np.maximum(v, np.clip(1 - np.abs(Y + s) / (w * .28 + 1e-3), 0, 1) * (w > .02) * .9)
        else: v = core(0)
        v = np.where(X < tip, v ** .8, 0)
        out.append(paint(v, pal, cuts))
    save(name + '.beam', out)

@job
def lightning(name, pal, thick=.05, branches=3, seed=3):
    out = []
    for i, (far, wide) in enumerate(GROW):
        r = np.random.default_rng(seed + i // 2); v = np.zeros_like(X)
        for k in range(branches + 1):
            pts = np.linspace(-1, 1, 11); ys = np.cumsum(r.uniform(-.17, .17, 11)); ys -= np.linspace(ys[0], ys[-1], 11)
            if k: ys *= 1.9 + .5 * k
            line = np.interp(X[0], pts, ys)[None, :]
            v = np.maximum(v, np.clip(1 - np.abs(Y - line) / (thick * (3 if not k else 1.4) * wide + 1e-3), 0, 1))
        out.append(paint(np.where(X < far * 2 - 1, v, 0), pal))
    save(name + '.beam', out)

@job
def blade(name):
    out = []
    for far, wide in GROW[:5] + [(1.3, 1.), (.8, 1.), (.3, 1.)]:
        tip = far * 2 - 1; w = .055 * np.clip((tip - X) / .16, 0, 1)
        img = paint(np.where(np.abs(Y) < w, .3 + .6 * (Y < 0), 0), 'steel', (.1, .3, .6, .85, 2))
        glint = (np.abs(Y + .012) < .012) & (X < tip - .1); img[glint] = (255, 255, 255, 255); out.append(img)
    save(name + '.beam', out)

# ---------------------------------------------------------------- shots
@job
def orb(name, pal, size=.34, tail=.9, seed=5, balls=((0, 0),)):
    out = []
    for i in range(6):
        v = np.zeros_like(X)
        for bx, by in balls:
            x, y = X - .35 - bx, Y - by
            body = 1 - np.hypot(x, y) / (size * (1 + .06 * np.sin(i * 2.1)))
            wag = noise(seed, 10, 12, -i * .4) * .5
            t = np.clip(-x / tail, 0, 1); trail = (1 - np.abs(y) / (size * (1 - t) ** 1.1 * (.85 + wag) + 1e-3)) * (x < 0) * (1 - t) ** .5
            v = np.maximum(v, np.clip(np.maximum(body * 1.15, trail), 0, 1))
        out.append(paint(v, pal, (.05, .22, .42, .62, .8)))
    save(name + '.shot', out)

@job
def arrow(name, pal, many=((0, 0, 1),), seed=9):
    out = []
    for i in range(6):
        v = np.zeros_like(X)
        for ax, ay, s in many:
            x, y = (X - ax) / s, (Y - ay) / s
            head = np.clip(1 - np.abs(y) / (.16 * np.clip((.82 - x) / .34, 0, 1) + 1e-3), 0, 1) * (x > .42) * (x < .82)
            shaft = np.clip(1 - np.abs(y) / .045, 0, 1) * (x > -.55) * (x < .5)
            wisp = np.clip(1 - np.abs(y + .07 * np.sin(x * 11 - i * 1.6)) / (.075 * np.clip((x + .95) / .7, 0, 1) + 1e-3), 0, 1) * (x > -.95) * (x < .1) * .62
            v = np.maximum.reduce([v, head, shaft, wisp])
        out.append(paint(v, pal, (.05, .25, .45, .62, .78)))
    save(name + '.shot', out)

@job
def crescent(name, pal, r=.8, thick=.42, seed=11, still=False):
    """A cut of energy flying edge first: the space between two circles, frayed behind."""
    out = []
    for i in range(6):
        cx, k = -.12, 1 + .03 * np.sin(i * 2)
        fray = noise(seed, 8, 18, -i * .4) * .13
        outer = r * k - np.hypot(X - cx, Y * .92); inner = np.hypot(X - cx + thick * .95, Y * .92) - (r * k * .93 + fray)
        v = np.clip(np.minimum(outer * 4.2, inner * 2.6 + .05), 0, 1) * (X > -.75)
        # brightest at the leading edge
        v = np.where(v > .05, np.clip(v * .3 + np.clip(1.12 - outer / (thick * .8), 0, 1) * .72, .1, 1), 0)
        out.append(paint(v, pal, (.05, .3, .5, .68, .84)))
    save(name + '.shot', out)

@job
def scatter(name, pal, kind, count=26, seed=13):
    out = []
    r = np.random.default_rng(seed); px, py, sp, sz, ph = r.uniform(-1.1, .8, count), r.normal(0, .3, count), r.uniform(.6, 1.4, count), r.uniform(.06, .12, count), r.uniform(0, 6.28, count)
    for i in range(6):
        img = np.zeros((N, N, 4), np.uint8)
        for k in range(count):
            x = (px[k] + sp[k] * i * .1 + 1) % 2 - 1; y = py[k] * (1 - .3 * x) + .05 * np.sin(ph[k] + i)
            t = ph[k] + i * .7 if kind == 'petal' else .15 * np.sin(ph[k]); c, s = np.cos(t), np.sin(t)
            u, w = ((X - x) * c + (Y - y) * s) / sz[k], (-(X - x) * s + (Y - y) * c) / sz[k]
            if kind == 'petal': v = np.clip(1 - np.hypot(u, w * (2.1 + u)), 0, 1)
            elif kind == 'shard': v = np.clip(1 - np.abs(u) * .55 - np.abs(w) * 1.9, 0, 1)
            else: v = np.clip(1 - np.hypot(u * .8, w), 0, 1) * .8
            img = over(img, paint(v * 1.05, pal, (.05, .2, .4, .6, .8)))
        out.append(img)
    save(name + '.shot', out)

def petal(x, y, size, turn, flat=1.):
    """One sakura petal as a blade: rounded and notched at one end, a point at the other, bright along one edge."""
    c, s = np.cos(turn), np.sin(turn); reach = size * 1.3
    r0, r1 = max(0, int((y - reach + 1) / 2 * N)), min(N, int((y + reach + 1) / 2 * N) + 2); c0, c1 = max(0, int((x - reach + 1) / 2 * N)), min(N, int((x + reach + 1) / 2 * N) + 2)
    if r0 >= r1 or c0 >= c1: return None
    box = np.s_[r0:r1, c0:c1]; dx, dy = X[box] - x, Y[box] - y
    u, w = (dx * c + dy * s) / size, (-dx * s + dy * c) / size / flat
    half = .46 * np.clip(1 - u, 0, 2) ** .75 * np.clip((u + 1) / .5, 0, 1) ** .5
    on = (np.abs(w) < half) & (np.abs(u) < 1) & ~((u < -.62) & (np.abs(w) < (-.62 - u) * .8))
    return box, np.where(on, np.clip(.62 - w / (half + 1e-3) * .36, .12, 1), 0)

def lay(img, got, pal, cuts=(.05, .3, .5, .7, .86)):
    if got is None: return
    box, v = got; small = np.zeros((*v.shape, 4), np.uint8)
    for c, col in zip(cuts, PAL[pal]): small[v >= c] = (*col, 255)
    m = small[..., 3] > 0; img[box][m] = small[m]

@job
def petals(name, count=70, wide=.3, seed=41, big=.13):
    """A river of petal blades from one to the other: thin at the hand, breaking over the target."""
    r = np.random.default_rng(seed); at, lane, sz, ph = r.uniform(0, 1, count), r.normal(0, .5, count), r.uniform(.6, 1.15, count), r.uniform(0, 6.28, count); out = []
    for i in range(10):
        img = np.zeros((N, N, 4), np.uint8); front = min(1.15, .3 + i * .25); back = max(-.1, (i - 6) * .34)
        for layer in range(2):
            for k in range(layer, count, 2):
                go = (at[k] + i * .11 * (1 + .4 * layer)) % 1.12
                if not back < go < front: continue
                x = go * 2 - 1.05; y = lane[k] * wide * (.3 + 1.1 * go) + .16 * np.sin(go * 6 - i * .55) + .05 * np.sin(ph[k] + i)
                lay(img, petal(x, y, big * sz[k] * (.75 + .35 * layer), .25 * np.cos(go * 6 - i * .55) + .5 * np.sin(ph[k] + i * .8), .55 + .45 * abs(np.cos(ph[k] + i * .9))), 'petal' if layer else 'petaldark')
        out.append(img)
    save(name + '.beam', out)

@job
def storm(name, count=64, seed=43, big=.13, cuts=5):
    """The petals close in around somebody, turning, cut from every side at once and scatter."""
    r = np.random.default_rng(seed); a0, lev, sz, ph = r.uniform(0, 6.28, count), r.uniform(-.72, .8, count), r.uniform(.65, 1.2, count), r.uniform(0, 6.28, count); ca = r.uniform(0, 3.14, cuts); out = []
    for i in range(14):
        t = i / 13; img = np.zeros((N, N, 4), np.uint8); near = 1.25 - 1.0 * min(1, t * 1.9) + 1.7 * max(0, t - .72)
        turn = a0 + t * 7.5; depth = np.sin(turn)
        def ring(front):
            for k in np.argsort(depth):
                if (depth[k] > 0) != front or (t > .8 and k % 3 == 0): continue
                rad = near * (.75 + .3 * np.cos(lev[k] * 2.2)); x, y = np.cos(turn[k]) * rad, lev[k] * (.9 + .35 * max(0, t - .7)) + depth[k] * .16
                lay(img, petal(x, y, big * sz[k] * (.8 + .3 * depth[k]), ph[k] + t * 9 - np.pi / 2 * depth[k], .5 + .5 * abs(np.cos(ph[k] + i))), 'petal' if front else 'petaldark')
        ring(False)
        for j in range(cuts):
            q = t * 14 - 4 - j * 1.1
            if 0 <= q < 2.6:
                c, s = np.cos(ca[j]), np.sin(ca[j]); u, w = X * c + Y * s, -X * s + Y * c - (j - cuts / 2) * .09
                v = np.clip(1 - np.abs(w) / (.05 * np.clip(1 - np.abs(u) / .95, 0, 1) * (1 - q / 3.4) + 1e-4), 0, 1); img = over(img, paint(v, 'petal', (.04, .1, .2, .35, .5)))
        ring(True); out.append(img)
    save(name + '.effect', out)

# ---------------------------------------------------------------- landing on somebody
@job
def burst(name, pal, spikes=9, seed=17, rise=0., size=.85):
    out = []
    spikes *= 2; r = np.random.default_rng(seed); amp = np.where(np.arange(spikes) % 2, r.uniform(.2, .55, spikes), r.uniform(.75, 1, spikes))
    for i in range(9):
        t = (i + 1) / 9
        u = (A + np.pi) / (2 * np.pi); a = (u + .035 * np.sin(u * 6.283 * 2 + seed) + .02 * np.sin(u * 6.283 * 5 + seed * 2)) % 1 * spikes; k = a.astype(int) % spikes; tooth = (1 - np.abs(a % 1 - .5) * 2) ** 1.7
        rad = size * min(1, t * 2.1) * (.36 + .72 * amp[k] * tooth) ; hole = max(0, t - .42) * 1.75 * size
        v = np.clip((rad - R) / (rad + 1e-3) * 1.7, 0, 1) * (R > hole * (.75 + .3 * noise(seed, 7, 7, i * .2)))
        v *= 1.05 - .45 * t
        img = paint(v, pal)
        for s in range(14):   # sparks
            q = np.random.default_rng(seed * 50 + s); ang, spd = q.uniform(0, 6.28), q.uniform(.5, 1.05); d = spd * t ** .6
            if t > .25: img = over(img, paint(np.clip(1 - np.hypot(X - np.cos(ang) * d, Y - np.sin(ang) * d) / (.055 * (1.15 - t)), 0, 1), pal, (.02, .2, .35, .5, .7)))
        out.append(img)
    save(name + '.effect', out)

@job
def slash(name, pal, tilt=-.5, seed=19, thick=.3):
    out = []
    c, s = np.cos(tilt), np.sin(tilt); u, w = X * c + Y * s, -X * s + Y * c
    for i in range(8):
        t = i / 7; head = -1.1 + 2.5 * min(1, t * 1.9); back = -1.15 + 2.4 * max(0, t - .42) / .58
        curve = .34 * u * u - .2; body = np.clip((1 - (u / 1.02) ** 2), 0, 1) ** .7 * thick * (1 - .45 * t) + 1e-3
        d = (w - curve) / body
        v = np.where((d > 0) & (d < 1) & (u < head) & (u > back), 1 - d * .92, 0) * (1 + .12 * noise(seed, 16, 4, t))
        out.append(paint(np.clip(v, 0, 1), pal, (.04, .3, .52, .72, .87)))
    save(name + '.effect', out)

@job
def pillar(name, pal, seed=23, second=None):
    """Spiritual pressure let loose: a column that shoots up from the ground, with a ring at the feet."""
    out = []
    for i in range(12):
        t = i / 11; tall = min(1, t * 2.4) * 2.1; w = .5 * np.sin(np.pi * min(1, .12 + t * .95)) ** .7
        edge = 1 + noise(seed, 12, 16, 0) * .1 + np.sin(Y * 13 + i * 2.2 + X * 4) * .16 + np.sin(Y * 27 + i * 3.1) * .08
        top = .92 - tall; v = np.clip(1 - np.abs(X) / (w * edge * (1 + .35 * np.clip(Y, 0, 1)) + 1e-3), 0, 1) ** .75 * (Y > top + np.abs(X) * 1.1) * (Y < .92)
        img = paint(v * (1.02 - .25 * max(0, t - .6) / .4), pal)
        ring = np.abs(np.hypot(X, (Y - .84) * 3.6) - .25 - .75 * t); img = over(img, paint(np.clip(1 - ring / (.11 * (1.15 - t)), 0, 1) * (Y < .99), second or pal, (.1, .3, .5, .7, .9)))
        q = np.random.default_rng(seed)
        for _ in range(16):
            x, sp, ph = q.uniform(-.75, .75), q.uniform(.8, 1.7), q.uniform(0, 1); y = .9 - ((t * sp + ph) % 1) * 1.8
            if .1 < t < .92: img = over(img, paint(np.clip(1 - np.abs(X - x) / .02 - np.abs(Y - y) / .1, 0, 1), pal, (.02, .15, .3, .5, .7)))
        out.append(img)
    save(name + '.effect', out)

@job
def frost(name, pal='ice', seed=29):
    out = []; q = np.random.default_rng(seed); sh = [(q.uniform(-.6, .6), q.uniform(.5, 1.35), q.uniform(-.4, .4), q.uniform(.1, .17)) for _ in range(9)]
    for i in range(9):
        t = (i + 1) / 9; g = min(1, t * 2.2); img = np.zeros((N, N, 4), np.uint8)
        for x, h, lean, w in sorted(sh, key=lambda s: -s[1]):
            up = (.85 - Y) / (h * g + 1e-3); cx = x + lean * (.85 - Y); half = w * np.clip(1 - up, 0, 1) ** .7
            on = (up > 0) & (up < 1) & (np.abs(X - cx) < half); side = (X - cx) / (half + 1e-3)
            v = np.where(on, np.where(side < -.25, .9, np.where(side < .35, .6, .34)), 0)
            v = np.where(on & (np.abs(side) > .82), .15, v)
            if t > .66: v = v * (noise(seed + 3, 24, 24) > (t - .66) * 3.4 - .6)
            img = over(img, paint(v, pal, (.1, .3, .55, .8, 2)))
        out.append(img)
    save(name + '.effect', out)

def box(img, x0, y0, x1, y1, cols):
    """A filled box with an edge: cols is (edge, inside)."""
    on = (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1); e = 2.4 / N; inner = (X >= x0 + e) & (X <= x1 - e) & (Y >= y0 + e) & (Y <= y1 - e)
    img[on] = (*cols[0], 255); img[on & inner] = (*cols[1], 255)

def poly(img, pts, col):
    """A filled convex shape."""
    on = np.ones_like(X, bool)
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]): on &= (bx - ax) * (Y - ay) - (by - ay) * (X - ax) >= 0
    img[on] = (*col, 255)

def line(img, a, b, w, pal, cuts=(.05, .25, .45, .65, .85)):
    d = np.array(b, float) - a; L = max(1e-6, d @ d); t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / L, 0, 1)
    return over(img, paint(np.clip(1 - np.hypot(X - a[0] - t * d[0], Y - a[1] - t * d[1]) / w, 0, 1), pal, cuts))
blank = lambda: np.zeros((N, N, 4), np.uint8)

# ---------------------------------------------------------------- kido
@job
def coffin(name):
    """A black box rises around somebody, spears close in on it from every side, and it breaks."""
    out = []; q = np.random.default_rng(5); sp = [(q.uniform(0, 6.28), q.uniform(-.1, .1)) for _ in range(16)]; dark, edge, glow = (10, 6, 18), (96, 58, 168), (186, 140, 255)
    for i in range(16):
        img = blank(); t = i / 15; up = min(1, t / .3); top = .85 - 1.65 * up
        if t < .8:
            img = over(img, paint(np.clip(.9 - np.abs(np.hypot(X, (Y - .85) * 3) - .75) * 6, 0, 1) * (Y < .98), 'violet'))
            box(img, -.52, top, .52, .87, (edge, dark))
            for k in range(-2, 3): img[(np.abs(X - k * .19) < .012) & (Y > top + .06) & (Y < .82)] = (38, 24, 62, 255)
        if .3 < t < .8:
            go = min(1, (t - .3) / .2)
            for a, off in sp:
                c, s_ = np.cos(a), np.sin(a); far, near = 1.5 - .75 * go, 1.05 - .75 * go
                img = line(img, (c * near + off, s_ * near), (c * far + off, s_ * far), .05, 'violet')
        if .5 < t < .56: img[(img[..., 3] > 0)] = (*glow, 255)
        if t >= .8:
            g = (t - .8) / .2; r = np.random.default_rng(9)
            for _ in range(26):
                a, d0, z = r.uniform(0, 6.28), r.uniform(.1, .6), r.uniform(.05, .13) * (1.1 - g); x, y = np.cos(a) * (d0 + g * .6), np.sin(a) * (d0 + g * .6)
                box(img, x - z, y - z, x + z, y + z, (edge, dark))
        out.append(img)
    save(name + '.effect', out)

@job
def bars(name, pal, n=6, late=0.):
    """Broad beams of light that slam into the middle and stay."""
    out = []
    for i in range(12):
        t = i / 11; img = blank()
        for k in range(n):
            a = 2 * np.pi * k / n + .26; go = np.clip((t - k * .035) / .22, 0, 1); near = 1.5 - 1.28 * go; w = .13 * (1 if t < .75 else (1 - t) / .25)
            if go > 0 and w > .01: img = line(img, (np.cos(a) * near, np.sin(a) * near), (np.cos(a) * (near + .72), np.sin(a) * (near + .72)), w, pal, (.12, .3, .5, .7, .86))
        if .35 < t < .8: img = over(img, paint(np.clip(1 - R / (.2 + .04 * np.sin(i * 2)), 0, 1), pal))
        out.append(img)
    save(name + '.effect', out)

@job
def ropes(name, pal, coils=3, thick=.075):
    """A rope of light winds around somebody, from the feet up."""
    out = []
    for i in range(12):
        t = i / 11; img = blank(); show = min(1, t * 1.8); fade = 1 if t < .8 else (1 - t) / .2; s = np.linspace(0, 1, 90 * coils // 3)
        for front in (False, True):
            v = np.zeros_like(X)
            for u in s[s <= show]:
                a = u * 6.28 * coils + i * .25; 
                if (np.sin(a) > 0) != front: continue
                x, y = .5 * np.cos(a), .62 - u * 1.1 + .1 * np.sin(a) + .015 * np.sin(u * 90 + i * 2)
                v = np.maximum(v, 1 - np.hypot(X - x, Y - y) / (thick * fade + 1e-3))
            img = over(img, paint(np.clip(v, 0, 1) * (1 if front else .55), pal, (.05, .28, .45, .62, .8)))
        out.append(img)
    save(name + '.effect', out)

@job
def pillars(name, pal, n=5):
    """Heavy columns that drop out of the sky, one after the other."""
    out = []; xs = [0, -.62, .62, -.32, .32][:n]
    for i in range(13):
        t = i / 12; img = blank()
        for k in sorted(range(n), key=lambda k: abs(xs[k]) < .1):
            go = np.clip((t - .08 * k) / .16, 0, 1); 
            if go <= 0 or t > .92: continue
            foot = -1 + 1.85 * go ** 2 - .06 * (abs(xs[k]) > .4); box(img, xs[k] - .13, -1.2, xs[k] + .13, foot, (PAL[pal][0], PAL[pal][2])); img[(X > xs[k] - .09) & (X < xs[k] - .04) & (Y < foot - .05)] = (*PAL[pal][4], 255); img[(X > xs[k] + .05) & (X < xs[k] + .1) & (Y < foot - .05)] = (*PAL[pal][1], 255)
            if go == 1 and t - .08 * k < .42: img = over(img, paint(np.clip(1 - np.abs(np.hypot(X - xs[k], (Y - foot) * 3) - (t - .08 * k) * 1.1) / .09, 0, 1) * (Y > foot - .12), pal))
        out.append(img)
    save(name + '.effect', out)

@job
def ward(name, pal, shape='disc'):
    """Something raised between somebody and the blow. It stands at the front edge and lets one see through it."""
    out = []
    for i in range(12):
        t = i / 11; g = min(1, t * 3.2); fade = t > .8; img = blank(); e = 3 / N
        if shape == 'disc':
            r = np.hypot(X / .82, Y) / (.86 * g + 1e-3); a = A + i * .45; v = np.where(r < 1, .16 + .5 * (np.abs(np.sin(a * 4 + r * 5)) > .8), 0); v = np.where((r > .9) & (r < 1), .9, v); v = np.where((r > .5) & (r < .56), .72, v)
        elif shape == 'wall':
            w, h = .8 * g, .88; on = (np.abs(X) < w) & (np.abs(Y) < h); v = np.where(on, .14, 0); v = np.where(on & ((np.abs(X) > w - e * 1.6) | (np.abs(Y) > h - e * 1.6)), .9, v); v = np.where(on & (np.abs((X + Y * .5 - (t * 3.2 - 1.6))) < .09), .7, v); v = np.where(on & ((np.abs(X % .4) < e / 2) | (np.abs(Y % .44) < e / 2)), np.maximum(v, .34), v)
        else:   # a pyramid on its point
            h = (Y + .85) / 1.7; half = .88 * (1 - h) * g; on = (h > 0) & (h < 1) & (np.abs(X) < half); v = np.where(on, np.where(X < -.1 * half, .3, .16), 0); v = np.where(on & ((np.abs(np.abs(X) - half) < e * 1.6) | (h < .035) | (np.abs(X + .12 * (1 - h)) < e * .8)), .9, v)
        # see-through: every other pixel of the thin parts is left out
        gx, gy = np.mgrid[0:N, 0:N]; v = np.where((v < .25) & ((gx + gy) % 2 == 0), 0, v)
        if fade: v = np.where(noise(31, 26, 26) > (t - .8) * 5 - .6, v, 0)
        out.append(paint(v, pal, (.1, .28, .5, .68, .85)))
    save(name + '.effect', out)

@job
def ring(name, pal):
    """A spiked ring of energy, flying and turning."""
    out = []
    for i in range(6):
        saw = np.abs(((A + i * .28) / 6.283 * 12) % 1 - .5) * 2; rad = np.hypot(X / .62, Y); out.append(paint(np.clip(1 - np.abs(rad - .72) / (.1 + .17 * saw * (rad > .72)), 0, 1), pal))
    save(name + '.shot', out)

@job
def twister(name, pal):
    out = []
    for i, (far, wide) in enumerate(GROW):
        w = (.16 + .3 * (X + 1)) * min(1, wide); band = np.sin(X * 13 - i * 1.7 + np.arcsin(np.clip(Y / (w + 1e-3), -1, 1)) * 1.6); v = np.where((np.abs(Y) < w * (1 + .1 * band)) & (X < far * 2 - 1), .3 + .32 * band + .25 * (1 - np.abs(Y) / (w + 1e-3)), 0)
        out.append(paint(np.clip(v, 0, 1) * (1 if i < 6 else .6), pal, (.12, .3, .48, .66, .82)))
    save(name + '.beam', out)

@job
def dragons(name, pal, n=5):
    out = []
    for i in range(14):
        t = i / 13; img = blank()
        for k in range(n):
            a = -np.pi / 2 + (k - (n - 1) / 2) * .5; s = np.linspace(0, 1, 40); grow = min(1, t * 1.9); fade = 1 if t < .75 else (1 - t) / .25; v = np.zeros_like(X)
            px, py = np.cos(a) * s * 1.05 + .13 * np.sin(s * 9 + k - i * .6), .9 + np.sin(a) * s * 1.6 + 0 * s
            for u, x, y in zip(s, px, py):
                if u < grow: v = np.maximum(v, 1 - np.hypot(X - x, Y - y) / ((.13 - .05 * u + .03 * (np.sin(u * 60) > 0)) * fade + 1e-3))
            img = over(img, paint(np.clip(v, 0, 1), pal, (.05, .25, .42, .62, .82)))
            if fade < .05: continue
            j = max(1, int(grow * 39) - 1); hx, hy = px[j], py[j]; way = np.arctan2(hy - py[max(0, j - 5)], hx - px[max(0, j - 5)]); c, s_ = np.cos(way), np.sin(way); side = -1 if c < 0 else 1; z = .2 * fade
            at = lambda u, w: (hx + (u * c - w * side * s_) * z, hy + (u * s_ + w * side * c) * z)
            def part(pts, col):
                q = [at(*o) for o in pts]; poly(img, q if side > 0 else q[::-1], col)
            P = PAL[pal]
            for grown, (edge, fill) in ((1.22, (P[0], P[0])), (1., (P[2], P[3]))):   # an outline first, then the head on it: horns, jaws, eye
                g = grown
                part([(-.5 * g, -.5), (-1.7 * g, -1.25 * g), (-.1, -.75 * g)], fill); part([(-.9 * g, -.1), (-1.9 * g, -.45 * g), (-.4, -.6 * g)], fill)
                part([(-.8 * g, -.55 * g), (.35, -.72 * g), (1.7 * g, -.3 * g), (1.6 * g, .02 * g), (.1, .12 * g), (-.8 * g, .5 * g)], edge)
                part([(-.8 * g, .1), (.1, .18), (1.25 * g, .62 * g), (1.0 * g, .84 * g), (-.4, .72 * g)], edge)
            part([(.05, -.42), (.55, -.4), (.35, -.16)], (150, 16, 10))
        out.append(img)
    save(name + '.effect', out)

@job
def holes(name, n=8):
    out = []
    for i in range(12):
        t = i / 11; img = blank()
        for k in range(n + 1):
            g = np.clip((t - .05 * k) / .15, 0, 1) * (1 if t < .82 else (1 - t) / .18); x, y = (0, 0) if k == n else (.7 * np.cos(k * 6.283 / n), .7 * np.sin(k * 6.283 / n)); r = (.3 if k == n else .19) * g
            if r > .01: d = np.hypot(X - x, Y - y) / r; v = np.where(d < .66, .3, np.where(d < 1 + .12 * np.sin(np.arctan2(Y - y, X - x) * 5 + i), .72, 0)); p = paint(v, 'violet', (2, 2, .5, .85, 2)); p[(v > 0) & (v < .5)] = (8, 4, 14, 255); img = over(img, p)
        out.append(img)
    save(name + '.effect', out)

# ---------------------------------------------------------------- playing cards
def card(img, x, y, size, turn, face=True, squeeze=1., glow=False):
    """One playing card: a white face with a pip, or a black back with a gold pattern."""
    c, s = np.cos(turn), np.sin(turn); u, w = ((X - x) * c + (Y - y) * s) / size / max(.12, squeeze), (-(X - x) * s + (Y - y) * c) / size
    on = (np.abs(u) < .68) & (np.abs(w) < 1); edge = on & ((np.abs(u) > .54) | (np.abs(w) > .88)); gold, black = (240, 184, 50), (22, 18, 26)
    if glow: img[(np.abs(u) < .9) & (np.abs(w) < 1.2) & ~on] = (255, 226, 120, 255)
    if face:
        img[on] = (250, 246, 236, 255); img[edge] = (176, 160, 140, 255); red = (int(x * 50) + int(turn * 7)) % 2; pip = np.abs(u) / .3 + np.abs(w) / .42 < 1; img[on & pip] = (200, 24, 40, 255) if red else (*black, 255)
    else:
        img[on] = (*black, 255); img[edge] = (*gold, 255); img[on & (np.abs(np.abs(u) / .36 + np.abs(w) / .56 - 1) < .3)] = (*gold, 255)

@job
def cards_shot(name, n=5):
    out = []; q = np.random.default_rng(3); lane = np.linspace(-.5, .5, n); lag = np.abs(lane) * .7 + q.uniform(-.06, .06, n); ph = q.uniform(0, 6.28, n)
    for i in range(6):
        img = blank()
        for k in range(n):
            x = .5 - lag[k]; img = line(img, (x - .85, lane[k] * .8), (x, lane[k]), .045, 'gold', (.2, .5, .75, .9, 2))
        for k in range(n): card(img, .5 - lag[k], lane[k], .17, ph[k] + i * 1.05, k % 2 == 0, .35 + .65 * abs(np.cos(ph[k] + i * .8)))
        out.append(img)
    save(name + '.shot', out)

@job
def cards_wall(name, rows=3, cols=5):
    """The deck fans out into a wall, takes the blow in a flash of gold and folds away."""
    out = []
    for i in range(13):
        t = i / 12; go = min(1, t * 2.6); away = max(0, (t - .78) / .22); img = blank()
        for r in range(rows):
            for c in range(cols):
                k = r * cols + c; g = np.clip(go * 1.6 - k * .035, 0, 1); 
                if g <= 0 or away > .95: continue
                tx, ty = (c - (cols - 1) / 2) * .36, (r - (rows - 1) / 2) * .56; x, y = tx * g * (1 - away), .7 + (ty - .7) * g + away * (0.6 - ty) ; card(img, x, y, .27 * (1 - away * .5), (c - 2) * .05 + (1 - g) * 3, (r + c) % 2 == 0 and t < .8, .25 + .75 * g, glow=.42 < t < .56)
        if .42 < t < .7: img = over(img, paint(np.clip(1 - np.abs(R - (t - .4) * 4) / .08, 0, 1), 'gold'))
        out.append(img)
    save(name + '.effect', out)

@job
def cards_payout(name):
    """Five cards laid down in a fan, one after the other; they light up, and everything comes due."""
    out = []; q = np.random.default_rng(8); sparks = [(q.uniform(0, 6.28), q.uniform(.5, 1.25), q.uniform(.03, .065)) for _ in range(30)]
    for i in range(16):
        t = i / 15; img = blank()
        if t > .5:
            b = (t - .5) / .5; tooth = 1 - np.abs(((A / 6.283 * 14) % 1) - .5) * 2; rad = min(1, b * 3) * (.55 + .5 * tooth ** 1.5); img = over(img, paint(np.clip((rad - R) / rad * 1.7, 0, 1) * (R > max(0, b - .35) * 1.5) * (1.1 - .5 * b), 'gold'))
            for a, sp, z in sparks:   # coins
                x, y = np.cos(a) * sp * b, np.sin(a) * sp * b + .5 * b * b - .1; d = np.hypot((X - x) / (.35 + .65 * abs(np.cos(a * 3 + i))), Y - y); img[d < z] = (170, 104, 10, 255); img[d < z * .65] = (255, 214, 80, 255)
        if t < .72:
            for k in range(5):
                g = np.clip((t - k * .06) / .1, 0, 1); 
                if g <= 0: continue
                a = (k - 2) * .3; fly = max(0, (t - .55) / .17); card(img, np.sin(a) * .85 * (1 + fly), .5 - np.cos(a) * .72 - (1 - g) * .8 - fly * .2, .3, a, True, .2 + .8 * g, glow=t > .42)
        out.append(img)
    save(name + '.effect', out)

@job
def cards_ante(name):
    """The deck wakes: a gold column, and the cards rise in a turning ring around it."""
    out = []
    for i in range(14):
        t = i / 13; img = blank(); w = .3 * np.sin(np.pi * min(1, .1 + t * .92)); col = paint(np.clip(1 - np.abs(X) / (w * (1 + .2 * np.sin(Y * 15 + i * 2)) + 1e-3), 0, 1) ** .8 * (Y < .9) * (Y > .9 - min(1, t * 2.5) * 2), 'gold')
        ang = [k * 6.283 / 9 + t * 6.5 for k in range(9)]; pos = [(np.cos(a) * (.35 + .4 * min(1, t * 2)), .62 - t * 1.1 + .16 * np.sin(a) + .05 * (k % 3), a) for k, a in enumerate(ang)]
        for x, y, a in pos:
            if np.sin(a) < 0 and t < .95: card(img, x, y, .15, .2 * np.cos(a), False, abs(np.sin(a)) * .7 + .3)
        img = over(img, col)
        for x, y, a in pos:
            if np.sin(a) >= 0 and t < .95: card(img, x, y, .19, .2 * np.cos(a), True, abs(np.sin(a)) * .7 + .3)
        out.append(img)
    save(name + '.effect', out)

# ---------------------------------------------------------------- more cuts
@job
def cuts(name, pal, strokes, thick=.2, seed=19):
    """Several cuts in one picture: each is (tilt, moment it starts, bend, sideways)."""
    out = []
    for i in range(11):
        img = blank()
        for tilt, at, bend, side in strokes:
            t = (i / 10 - at) / .55
            if not 0 <= t <= 1: continue
            c, s = np.cos(tilt), np.sin(tilt); u, w = X * c + Y * s, -X * s + Y * c - side; head, back = -1.1 + 2.6 * min(1, t * 2.4), -1.15 + 2.4 * max(0, t - .4) / .6
            body = np.clip(1 - (u / 1.02) ** 2, 0, 1) ** .7 * thick * (1 - .4 * t) + 1e-3; d = (w - bend * (u * u - .5)) / body; img = over(img, paint(np.where((d > 0) & (d < 1) & (u < head) & (u > back), 1 - d * .92, 0), pal, (.04, .3, .52, .72, .87)))
        out.append(img)
    save(name + '.effect', out)

@job
def thrust(name, pal):
    out = []
    for i in range(8):
        t = i / 7; tip = -1 + 2.1 * min(1, t * 2.2); tail = -1.1 + 2 * max(0, t - .4) / .6; v = np.clip(1 - np.abs(Y) / (.12 * np.clip((tip - X) / .5, 0, 1) * (1 - .4 * t) + 1e-3), 0, 1) * (X < tip) * (X > tail); img = paint(v, pal)
        if t > .35: img = over(img, paint(np.clip(1 - np.abs(np.hypot((X - .35) * 2.6, Y) - (t - .3) * 1.1) / .1, 0, 1), pal))
        out.append(img)
    save(name + '.effect', out)

# ---------------------------------------------------------------- the elements
@job
def blaze(name, seed=61, size=1., pal='fire'):
    """Fire that leaps up around somebody and burns out from below."""
    out = []; q = np.random.default_rng(seed); tongues = [(q.uniform(-.62, .62), q.uniform(.7, 1.5), q.uniform(.2, .34), q.uniform(0, 6.28)) for _ in range(9)]
    for i in range(13):
        t = i / 12; g = min(1, t * 2.6) * size; gone = max(0, t - .55) / .45; v = np.zeros_like(X)
        for x, h, w, ph in tongues:
            up = (.88 - Y) / (h * g + 1e-3); sway = .13 * np.sin(up * 5 - i * 1.1 + ph) * np.clip(up, 0, 1)
            body = 1 - np.abs(X - x * size - sway) / (w * size * np.clip(1 - up, 0, 1) ** .75 * (1 + .5 * np.clip(up * 3, 0, 1) * (up < .35)) + 1e-3)
            v = np.maximum(v, np.clip(body, 0, 1) ** .7 * (up > -.02) * (up < 1) * (1.05 - .55 * np.clip(up, 0, 1)))
        v = v * (noise(seed + 2, 11, 13, 0) + 1.15 > gone * 2.1 + .25 * gone * (Y + 1)); img = paint(np.clip(v, 0, 1), pal)
        for _ in range(16):
            x, sp, ph = q.uniform(-.8, .8), .7 + (_ % 5) * .2, (_ * .37) % 1; y = .8 - ((t * sp + ph) % 1) * 1.8
            if .15 < t < .95: img = over(img, paint(np.clip(1 - np.hypot(X - x, Y - y) / .035, 0, 1), pal, (.02, .1, .3, .5, .8)))
        out.append(img)
    save(name + '.effect', out)

@job
def strike(name, pal='bolt', bolts=1, seed=63):
    """Lightning from above: the bolt, the flash where it hits, and sparks that crawl away."""
    out = []
    for i in range(11):
        t = i / 10; img = blank(); r = np.random.default_rng(seed + i // 2)
        for b in range(bolts):
            on = t - b * .12
            if 0 <= on < .55:
                x0 = (b - (bolts - 1) / 2) * .55; ys = np.linspace(-1.1, .8, 9); xs = x0 + np.cumsum(r.uniform(-.2, .2, 9)); xs = x0 + (xs - np.linspace(xs[0], xs[-1], 9)); w = .12 * (1 - on)
                for k in range(8):
                    img = line(img, (xs[k], ys[k]), (xs[k + 1], ys[k + 1]), w, pal)
                    if k in (2, 4, 6): img = line(img, (xs[k], ys[k]), (xs[k] + r.uniform(-.55, .55), ys[k] + r.uniform(.15, .4)), w * .55, pal)
        if .05 < t < .6: img = over(img, paint(np.clip(1.1 - np.hypot(X, (Y - .72) * 1.7) / (.6 * (1 - t)), 0, 1), pal))
        if t > .2:
            for k in range(7):
                a = r.uniform(0, 6.28); d = r.uniform(.25, .85); x, y = np.cos(a) * d, .15 + np.sin(a) * d * .8; z = .055 * (1.1 - t); img = line(line(img, (x, y), (x + .09, y - .11), z, pal), (x + .09, y - .11), (x + .2, y - .02), z, pal)
        out.append(img)
    save(name + '.effect', out)

@job
def splash(name, pal='water', seed=65, size=1.):
    """A wave that breaks over somebody: a crown of water, then drops falling back."""
    out = []; q = np.random.default_rng(seed); arms = [(q.uniform(-1, 1), q.uniform(.75, 1.25), q.uniform(.1, .17)) for _ in range(13)]
    for i in range(12):
        t = i / 11; img = blank(); high = np.sin(np.pi * min(1, .1 + t * 1.0)) * size
        v = np.clip(1 - np.abs(np.hypot(X, (Y - .74) * 3.2) - .3 - .65 * t) / (.2 * (1.1 - t)), 0, 1); img = over(img, paint(v * (Y < .99), pal))
        for dx, h, w in arms:
            s = np.linspace(0, 1, 14); px = dx * (.25 + .6 * s * (.5 + t)); py = .78 - h * high * 1.35 * np.sin(s * np.pi * .62); v = np.zeros_like(X)
            for u, x, y in zip(s, px, py): v = np.maximum(v, 1 - np.hypot(X - x, Y - y) / (w * (1.15 - .5 * u) * (1.1 - .7 * t) + 1e-3))
            img = over(img, paint(np.clip(v, 0, 1), pal, (.05, .3, .52, .74, .9)))
        for k in range(20):
            a, sp, x0 = (k * 2.4) % 3.14, .8 + (k % 4) * .22, 0; x = np.cos(a) * sp * t * 1.05; y = .5 - np.sin(a) * sp * 1.9 * t + 2.1 * t * t
            if .15 < t: img = over(img, paint(np.clip(1 - np.hypot(X - x, Y - y) / .05, 0, 1), pal, (.02, .15, .4, .6, .8)))
        out.append(img)
    save(name + '.effect', out)

@job
def whirl(name, pal='wind', seed=67, blades=3):
    """A whirlwind around somebody, with cuts of air flying off it."""
    out = []
    for i in range(12):
        t = i / 11; g = min(1, t * 3); fade = 1 if t < .7 else (1 - t) / .3; h = (Y + .95) / 1.85; img = blank()
        w = (.78 - .5 * h) * g; inside = (np.abs(X) < w) & (h > 0) & (h < 1); turn = np.arcsin(np.clip(X / (w + 1e-3), -1, 1)); band = np.sin(h * 17 + turn * 1.5 - i * 1.9 + .8 * noise(seed, 5, 5))
        v = np.where(inside & (band > .25 + .5 * (1 - fade)), .25 + .55 * band * (.55 + .45 * np.cos(turn)), 0); img = over(img, paint(v, pal, (.1, .32, .5, .64, .74)))
        for k in range(blades):
            q = (t * 1.7 - k * .22)
            if 0 < q < .7:
                a = k * 2.3 + .5; cx, cy = np.cos(a) * q * 1.1, np.sin(a) * q * .7 - .05; r1 = np.hypot(X - cx, Y - cy); r2 = np.hypot(X - cx + np.cos(a) * .16, Y - cy + np.sin(a) * .16); img = over(img, paint(np.clip(np.minimum((.34 - r1) * 9, (r2 - .33) * 9), 0, 1), pal, (.05, .2, .4, .6, .8)))
        out.append(img)
    save(name + '.effect', out)

@job
def rocks(name, pal='earth', seed=69, count=7, size=1.):
    """Slabs of stone break out of the ground and fall apart."""
    out = []; q = np.random.default_rng(seed); slabs = sorted([(q.uniform(-.68, .68), q.uniform(.55, 1.3) * size, q.uniform(.13, .22), q.uniform(-.25, .25)) for _ in range(count)], key=lambda s: -s[1])
    for i in range(12):
        t = i / 11; g = min(1, t * 3) ** .6; fall = max(0, t - .62) / .38; img = blank()
        for n, (x, h, w, lean) in enumerate(slabs):
            top = .88 - h * g * (1 - fall * .9); ang = x + lean * (.88 - Y); side = (X - ang) / w; edge = top + .13 * np.abs(side + .3) + .05 * np.sin(side * 5 + n)
            on = (np.abs(side) < 1 - .28 * np.clip((.88 - Y) / (h + 1e-3), 0, 1)) & (Y > edge) & (Y < .9); v = np.where(on, np.where(side < -.3, .8, np.where(side < .35, .55, .32)), 0); v = np.where(on & (np.abs(np.sin(Y * 11 + side * 2 + n)) < .12), .12, v); v = np.where(on & (Y < edge + .07), .92, v); img = over(img, paint(v, pal, (.1, .3, .5, .72, .9)))
        for k in range(16):
            a = .35 + (k * .61) % 2.4; sp = .7 + (k % 4) * .25; x, y = np.cos(a) * sp * t * 1.15, .7 - np.sin(a) * sp * 1.8 * t + 1.9 * t * t; z = .035 + .02 * (k % 3)
            if t > .1 and y < .92: box(img, x - z, y - z, x + z, y + z, (PAL[pal][0], PAL[pal][2]))
        dust = np.clip(1 - np.hypot((X) / (.5 + .55 * t), (Y - .86) * 4) , 0, 1) * (noise(seed, 14, 9, t * 2) > t * 1.3 - .75); img = over(img, paint(dust * .62, pal, (.08, .3, .45, .58, 2)))
        out.append(img)
    save(name + '.effect', out)

@job
def thorns(name, pal='leaf', seed=71, count=6):
    """Vines whip up from the ground, with thorns, and leaves are torn loose."""
    out = []; q = np.random.default_rng(seed); vines = [(q.uniform(-.75, .75), q.uniform(-.7, .7), q.uniform(1.1, 1.65), q.uniform(0, 6.28)) for _ in range(count)]
    for i in range(12):
        t = i / 11; g = min(1, t * 2.4); fade = 1 if t < .72 else (1 - t) / .28; img = blank()
        for x, bend, h, ph in vines:
            s = np.linspace(0, 1, 34); s = s[s <= g]; v = np.zeros_like(X)
            for u in s:
                px, py = x + bend * u * u * .9 + .12 * np.sin(u * 8 + ph), .92 - h * u; v = np.maximum(v, 1 - np.hypot(X - px, Y - py) / ((.085 - .05 * u) * fade + 1e-3))
            img = over(img, paint(np.clip(v, 0, 1), pal, (.05, .3, .55, .8, .95)))
            for u in s[3::5]:
                px, py = x + bend * u * u * .9 + .12 * np.sin(u * 8 + ph), .92 - h * u; d = .13 * fade
                if d > .03: img = line(img, (px, py), (px + d * (1 if int(u * 34) % 2 else -1), py - d * .6), .03, pal)
        for k in range(14):
            a = k * 2.4; d = .25 + t * (.5 + .1 * (k % 5)); lay(img, petal(np.cos(a) * d, .1 + np.sin(a) * d * .8, .09 * min(1, t * 3) * (1.2 - t * .7) + 1e-3, a + t * 6), pal)
        out.append(img)
    save(name + '.effect', out)

@job
def rays(name, pal='holy', seed=73, size=1.):
    """Light falls on somebody from above and opens into a star."""
    out = []
    for i in range(12):
        t = i / 11; fall = min(1, t * 3); fade = 1 if t < .65 else (1 - t) / .35; img = blank(); w = .32 * size * fade * (1 - .45 * t)
        col = np.clip(1 - np.abs(X) / (w * (1 + .12 * np.sin(Y * 9 + i)) + 1e-3), 0, 1) * (Y < -1 + 1.75 * fall); img = over(img, paint(col ** .8 * .9, pal, (.06, .25, .45, .65, .85)))
        if t > .22:
            k = min(1, (t - .22) * 4) * fade * size
            for n in range(4):
                a = n * np.pi / 4 + .02 * i; L = (.98 if n % 2 == 0 else .62) * k; c, s = np.cos(a), np.sin(a); u, v2 = X * c + (Y - .1) * s, -X * s + (Y - .1) * c; img = over(img, paint(np.clip((1 - np.abs(u) / (L + 1e-3)) * 1.1 - np.abs(v2) / (.11 * k + 1e-3), 0, 1), pal))
        for n in range(12):
            a = n * 2.4; d = .3 + .6 * ((t + n * .13) % 1); x, y = np.cos(a) * d, .1 + np.sin(a) * d
            if .25 < t < .95: img = over(img, paint(np.clip(1 - np.abs(X - x) / .045 - np.abs(Y - y) / .045, 0, 1), pal, (.02, .1, .2, .4, .6)))
        out.append(img)
    save(name + '.effect', out)

@job
def maw(name, pal='shadow', seed=75, size=1.):
    """A dark sphere swallows somebody: it draws everything in, holds, and tears open."""
    out = []
    for i in range(13):
        t = i / 12; img = blank(); r0 = size * (.68 * min(1, t * 2.2) if t < .75 else .68 * (1 + (t - .75) * 1.8)); swirl = A * 2 + R * 7 - i * .9
        halo = np.where((R > r0 * .96) & (R < r0 * 1.5), (.35 + .55 * np.sin(swirl * 1.5 + noise(seed, 6, 6) * 3)) * (1.5 - R / (r0 + 1e-3)) * 2, 0); img = over(img, paint(np.clip(halo, 0, 1), pal, (.22, .36, .5, .68, .86)))
        ball = np.where(R < r0, np.clip(.12 + .75 * np.clip((R / (r0 + 1e-3) - .62) / .38, 0, 1) + .16 * np.sin(swirl), .1, 1), 0)
        if t > .72: ball = np.where((np.abs(np.sin(A * 4.5 + R * 5 + seed)) < (t - .72) * 3.6), 0, ball)
        img = over(img, paint(ball, pal, (.08, .34, .55, .74, .9)))
        for n in range(12):
            a = n * 2.4 + t * 2; d = 1.05 - ((t * 1.6 + n * .17) % 1) * .8
            if t < .7: img = line(img, (np.cos(a) * d, np.sin(a) * d), (np.cos(a) * (d + .16), np.sin(a) * (d + .16)), .03, pal)
        out.append(img)
    save(name + '.effect', out)

@job
def rift(name, pal='space', seed=77):
    """Space is cut open where somebody stands, shows what is behind it, and snaps shut."""
    out = []; q = np.random.default_rng(seed); stars = [(q.uniform(-.45, .45), q.uniform(-.8, .8)) for _ in range(22)]
    for i in range(12):
        t = i / 11; o = np.sin(np.pi * min(1, .06 + t * .97)) ** .6; tilt = .35; u, w = X * np.cos(tilt) + Y * np.sin(tilt), -X * np.sin(tilt) + Y * np.cos(tilt)
        half = .46 * o * np.clip(1 - (w / .98) ** 2, 0, 1) ** .8 + .05 * np.sin(w * 15 + i) * o; d = np.abs(u) / (half + 1e-3); v = np.where(np.abs(w) < .98, np.where(d < 1, np.where(d > .78, .95, np.where(d > .6, .6, .16)), np.clip(1.45 - d, 0, 1) * .8), 0); img = paint(v, pal, (.1, .3, .52, .7, .9))
        for x, y in stars:
            hu, hw = x * np.cos(tilt) + y * np.sin(tilt), -x * np.sin(tilt) + y * np.cos(tilt)
            if abs(hu) < .5 * .46 * o: img[np.hypot(X - x, Y - y) < .022] = (255, 255, 255, 255)
        out.append(img)
    save(name + '.effect', out)

@job
def mirage(name, pal='dream', seed=79):
    """Rings that will not hold still, and eyes that open in them."""
    out = []
    for i in range(12):
        t = i / 11; fade = 1 if t < .75 else (1 - t) / .25; wob = R * (1 + .09 * np.sin(A * 5 + i * .8)) ; v = np.where((np.sin(wob * 16 - i * 1.1) > .35) & (wob < .95 * min(1, t * 2.4)), .3 + .6 * (1 - wob), 0) * fade; img = paint(v, pal, (.12, .28, .45, .65, .84))
        for k in range(3):
            a = k * 2.1 + .5; go = np.clip((t - .15 - k * .1) * 5, 0, 1) * fade; x, y = np.cos(a) * .48, np.sin(a) * .45
            if go > .05:
                eye = 1 - np.abs(X - x) / .27 - np.abs(Y - y) / (.17 * go); img = over(img, paint(np.where(eye > 0, .95, 0), pal)); img = over(img, paint(np.where((np.abs(X - x) < .055) & (eye > 0), .12, 0), pal))
        out.append(img)
    save(name + '.effect', out)

@job
def mend(name, pal='green', seed=81):
    """Healing: soft rings rise, with little crosses in them."""
    out = []; q = np.random.default_rng(seed); plus = [(q.uniform(-.65, .65), q.uniform(0, 1), q.uniform(.07, .12)) for _ in range(9)]
    for i in range(13):
        t = i / 12; img = blank(); fade = 1 if t < .7 else (1 - t) / .3
        for k in range(3):
            y = .85 - ((t * 1.25 - k * .22)) * 1.5
            if t * 1.25 > k * .22 and y > -.85: img = over(img, paint(np.clip(1 - np.abs(np.hypot(X, (Y - y) * 3.4) - .64) / (.1 * fade + 1e-3), 0, 1), pal, (.1, .3, .5, .7, .9)))
        for x, ph, z in plus:
            y = .85 - ((t * 1.1 + ph) % 1) * 1.7; z *= fade
            if .06 < t and z > .02: img[((np.abs(X - x) < z) & (np.abs(Y - y) < z * .36)) | ((np.abs(Y - y) < z) & (np.abs(X - x) < z * .36))] = (*PAL[pal][3], 255)
        out.append(img)
    save(name + '.effect', out)

# ---------------------------------------------------------------- giants: bodies with a weak spot (WorldKit, src/combat-body.js)
def puffs(img, t, seed, count=12, wide=.8, base=.75, rise=1.3, size=.26, pal='steam'):
    """Steam: round clouds that climb, swell and wear through."""
    q = np.random.default_rng(seed); wear = noise(seed + 1, 12, 12)
    for n in range(count):
        x, late, sp, z = q.uniform(-wide, wide), q.uniform(0, .35), q.uniform(.7, 1.2), q.uniform(.6, 1.15) * size; u = (t - late) / (1 - late)
        if not 0 < u < 1: continue
        y = base - rise * sp * u; r = z * (.45 + .9 * u) + 1e-3; d = np.hypot(X - x - .08 * np.sin(u * 5 + n), Y - y) / r
        v = np.clip(1 - d, 0, 1) ** .6 * (.75 + .25 * np.clip(-(X - x + Y - y) / r, -1, 1)); img = over(img, paint(np.where(wear + 1 > u * 2.1, v, 0), pal, (.12, .34, .52, .68, .82)))
    return img

def drops(img, t, seed, pal, count=18, x0=0., y0=0., speed=1.):
    q = np.random.default_rng(seed)
    for _ in range(count):
        a, sp, z = q.uniform(-2.9, -.25), q.uniform(.5, 1.25) * speed, q.uniform(.035, .075); x, y = x0 + np.cos(a) * sp * t * 1.1, y0 + np.sin(a) * sp * t * 1.2 + 1.5 * t * t
        img = over(img, paint(np.clip(1 - np.hypot(X - x, Y - y) / (z * (1.15 - .6 * t)), 0, 1), pal, (.02, .2, .4, .6, .8)))
    return img

@job
def titan_change(name, seed=121):
    """Somebody turns into a giant: bolts from the sky, a column of light, then steam."""
    out = []
    for i in range(16):
        t = i / 15; img = puffs(blank(), max(0, (t - .2) / .8), seed, 18, .95, .85, 1.5, .34); r = np.random.default_rng(seed + i // 2)
        if t < .6:
            wide = .5 * np.sin(np.pi * min(1, t / .6)) ** .6 + 1e-3; img = over(img, paint(np.clip(1.05 - np.abs(X + .05 * noise(seed, 3, 14, i)) / wide, 0, 1) * (Y < .9), 'bolt', (.12, .34, .52, .7, .84)))
            for b in range(4):
                x0 = (b - 1.5) * .5; ys = np.linspace(-1.1, .85, 8); xs = x0 * np.linspace(1.3, .5, 8) + r.uniform(-.14, .14, 8)
                for k in range(7): img = line(img, (xs[k], ys[k]), (xs[k + 1], ys[k + 1]), .085 * (1 - t), 'bolt')
        out.append(img)
    save(name + '.effect', out)

@job
def quake(name, seed=123, size=1.):
    """A giant's blow: the ground jumps, a ring runs out, stones fly."""
    out = []
    for i in range(11):
        t = i / 10; img = puffs(blank(), t, seed, int(9 * size), .85, .85, .55 * size, .24, 'earth')
        ring_ = np.clip(1 - np.abs(np.hypot(X, (Y - .72) * 2.8) - .2 - .85 * t) / (.17 * (1.12 - t)), 0, 1); img = over(img, paint(ring_, 'earth'))
        if t < .5: img = over(img, paint(np.clip(1.1 - (np.abs(np.cos(A * 4 + seed)) * .45 + .7) * np.hypot(X, Y - .2) / (min(.72 * size, .8) * min(1, .45 + t * 4) * (1 - t)), 0, 1), 'gold', (.1, .3, .5, .66, .8)))
        for k in range(int(14 * size)):
            a = .3 + (k * .67) % 2.5; sp = (.75 + (k % 4) * .22) * size; x, y = np.cos(a) * sp * t * 1.2, .7 - np.sin(a) * sp * 2 * t + 2 * t * t; z = .035 + .022 * (k % 3)
            if t > .05 and y < .95: box(img, x - z, y - z, x + z, y + z, (PAL['earth'][0], PAL['earth'][3]))
        out.append(img)
    save(name + '.effect', out)

@job
def grasp(name, seed=125):
    """A giant hand shuts around somebody: the palm behind, four fingers across them, the thumb below."""
    def limb(img, x0, y0, x1, y1, w):
        dx, dy = x1 - x0, y1 - y0; u = np.clip(((X - x0) * dx + (Y - y0) * dy) / (dx * dx + dy * dy + 1e-6), 0, 1); d = np.hypot(X - x0 - u * dx, Y - y0 - u * dy) / w
        side = np.clip((Y - y0 - u * dy) / w, -1, 1); return over(img, paint(np.where(d < 1, np.where(d > .84, .1, .62 - .3 * side), 0), 'skin', (.05, .25, .42, .6, .78)))
    out = []
    for i in range(13):
        t = i / 12; shut = min(1, t / .35) ** 2; gone = max(0, t - .8) / .2; shake = .025 * np.sin(i * 2.6) * (t > .35); img = blank(); off = 1.5 * (1 - shut)
        img = limb(img, .62 + off, -.16 + shake, .62 + off, .38 + shake, .32); img = limb(img, .6 + off, .55 + shake, -.12 + off, .74 + shake, .17)
        for n in range(4):
            y = -.3 + n * .27 + shake; tip = -.42 + .07 * abs(n - 1.3) + off; img = limb(img, .72 + off, y - .02, tip, y, .145)
            img = over(img, paint(np.where((np.abs(X - tip - .0) < .07) & (np.abs(Y - y) < .075), .95, 0), 'skin'))
            for joint in (.38, .82): img[(np.abs(X - tip - joint) < .018) & (np.abs(Y - y) < .1)] = (*PAL['skin'][1], 255)
        if .3 < t < .62: img = over(img, paint(np.clip(1 - np.abs(np.hypot(X, Y) - .55 - (t - .3) * 1.6) / .07, 0, 1), 'steam'))
        if gone: img[noise(seed, 14, 14) + 1 < gone * 2.2] = 0
        out.append(img)
    save(name + '.effect', out)

@job
def bite(name, seed=127, n=6):
    """Two rows of teeth come together, and blood flies."""
    out = []
    for i in range(12):
        t = i / 11; gap = .95 * (1 - min(1, t / .36) ** 2.2) if t < .5 else (t - .5) * 1.7; img = blank()
        if t > .34: img = drops(img, (t - .34) / .66, seed, 'blood', 26, 0, 0, 1.2)
        for up in (-1, 1):
            edge = up * gap; d = (Y - edge) * up; arch = .1 * X * X
            img = over(img, paint(np.where((d > .3 + arch) & (d < .52 + arch) & (np.abs(X) < .92), .4, 0), 'blood', (.05, .2, .38, .8, 1)))
            cell = (X + .9) / 1.8 * n; k = np.floor(cell); f = np.abs(cell % 1 - .5) * 2; inside = (k >= 0) & (k < n)
            on = inside & (f < .9) & (d > .02 + arch + .09 * f ** 3) & (d < .38 + arch)
            img = over(img, paint(np.where(on, np.where(f > .72, .3, np.where(d > .3 + arch, .55, .8)), 0), 'bone', (.99, .2, .5, .75, 1)))
        if .34 < t < .5: img = over(img, paint(np.clip(1 - np.abs(Y) / .07, 0, 1) * (np.abs(X) < 1 - (t - .34) * 2), 'steam'))
        if t > .8: img[noise(seed, 13, 13) + 1 < (t - .8) * 10] = 0
        out.append(img)
    save(name + '.effect', out)

@job
def hew(name, strokes, seed=129, blood=10, steam=5, flash=0):
    """Blades through a giant's hide: the strokes, then blood that turns to steam."""
    out = []
    for i in range(13):
        t = i / 12; img = puffs(blank(), max(0, (t - .3) / .7), seed, steam, .5, .35, 1.1, .22) if steam else blank()
        if blood and t > .15: img = drops(img, (t - .15) / .85, seed + 1, 'blood', blood, 0, 0, 1.1)
        if flash and t < .55: img = over(img, paint(np.clip(1.1 - (np.abs(np.cos(A * 3 + .5)) * .6 + .5) * R / (flash * min(1, .4 + t * 4) * (1 - t * 1.6) + 1e-3), 0, 1), 'holy'))
        for tilt, at, thick in strokes:
            q = (t - at) / .5
            if not 0 <= q <= 1: continue
            c, s_ = np.cos(tilt), np.sin(tilt); u, w = X * c + Y * s_, -X * s_ + Y * c; head, back = -1.1 + 2.6 * min(1, q * 2.4), -1.15 + 2.4 * max(0, q - .4) / .6
            body = np.clip(1 - (u / 1.05) ** 2, 0, 1) ** .7 * thick * (1 - .4 * q) + 1e-3; d = (w - .1 * (u * u - .5)) / body; img = over(img, paint(np.where((d > 0) & (d < 1) & (u < head) & (u > back), 1 - d * .9, 0), 'steel', (.04, .28, .5, .7, .86)))
        out.append(img)
    save(name + '.effect', out)

@job
def bared(name, seed=131):
    """The weak spot lies open: marks close in on it from four sides, and it flares."""
    out = []
    for i in range(12):
        t = i / 11; img = blank(); far = .95 - .55 * min(1, t / .5) ** .6; turn = .785 + (1 - min(1, t / .5)) * 1.2
        if t > .35: img = over(img, paint(np.clip(1.1 - (np.abs(np.sin(A * 2)) * 1.6 + .35) * R / (.5 * np.sin(np.pi * min(1, (t - .35) / .65)) + 1e-3), 0, 1), 'bolt'))
        if t < .92:
            for k in range(4):
                a = turn + k * 1.5708; u, w = X * np.cos(a) + Y * np.sin(a), -X * np.sin(a) + Y * np.cos(a); v = (u > far - .02) & (np.abs(w) < (u - far) * .75 + .02) & (u < far + .24) & ~((u > far + .13) & (np.abs(w) < (u - far - .13) * .75))
                img = over(img, paint(np.where(v, .3 + (u - far) * 2.4, 0), 'cero', (.05, .36, .5, .7, .95)))
        out.append(img)
    save(name + '.effect', out)

@job
def steam(name, seed=133):
    out = [puffs(blank(), (i + .5) / 13, seed, 16, .6, .7, 1.35, .25) for i in range(13)]
    save(name + '.effect', out)

def battle():
    """One landing, one hard landing and one shot for each element, and the plain blows. WorldKit finds them by these names."""
    blaze('Battle Fire'); blaze('Battle Fire Crit', 62, 1.25); orb('Battle Fire', 'fire', .3, 1.05, 90)
    strike('Battle Thunder'); strike('Battle Thunder Crit', bolts=3, seed=64); orb('Battle Thunder', 'bolt', .24, .9, 91); lightning('Battle Thunder', 'bolt', .06, 3, 92)
    frost('Battle Ice', seed=93); frost('Battle Ice Crit', seed=94); scatter('Battle Ice', 'ice', 'shard', 20, 95)
    splash('Battle Water'); splash('Battle Water Crit', seed=66, size=1.3); orb('Battle Water', 'water', .33, 1.1, 96)
    whirl('Battle Wind'); whirl('Battle Wind Crit', seed=68, blades=6); crescent('Battle Wind', 'wind', .7, .32, 97)
    rocks('Battle Earth'); rocks('Battle Earth Crit', seed=70, count=11, size=1.25); scatter('Battle Earth', 'earth', 'shard', 16, 98)
    thorns('Battle Plant'); thorns('Battle Plant Crit', seed=72, count=11); scatter('Battle Plant', 'leaf', 'petal', 26, 99)
    rays('Battle Light'); rays('Battle Light Crit', seed=74, size=1.3); arrow('Battle Light', 'holy', ((0, -.3, .7), (.1, 0, .8), (0, .3, .7)))
    maw('Battle Dark'); maw('Battle Dark Crit', seed=76, size=1.25); crescent('Battle Dark', 'shadow', .8, .44, 100)
    slash('Battle Anti', 'anti', -.8, thick=.5); burst('Battle Anti Crit', 'anti', 12, 101, size=1.); crescent('Battle Anti', 'anti', .9, .52, 102)
    rift('Battle Space'); orb('Battle Space', 'space', .26, .8, 103); mirage('Battle Illusion'); orb('Battle Illusion', 'dream', .22, 1., 104, ((0, -.3), (.1, .05), (-.1, .38)))
    splash('Battle Blood', 'blood', 105, .8); scatter('Battle Blood', 'blood', 'shard', 18, 106); splash('Battle Poison', 'venom', 107, .75); orb('Battle Poison', 'venom', .26, .7, 108)
    burst('Battle Magic', 'violet', 8, 109, size=.75); orb('Battle Magic', 'violet', .24, .9, 110)
    slash('Battle Slash', 'steel', -.6, thick=.24); cuts('Battle Slash Crit', 'steel', [(-.8, 0, .12, 0), (.8, .3, .12, 0)], .26); thrust('Battle Pierce', 'steel'); burst('Battle Blow', 'gold', 6, 111, size=.6); burst('Battle Blow Crit', 'gold', 10, 112, size=.95)
    mend('Battle Heal'); ward('Battle Ward', 'gold'); ward('Battle Defend', 'steel', 'wall'); burst('Battle Block', 'steel', 5, 113, size=.5); pillar('Battle Release', 'violet', 114)
    # Giants, and anything else that only dies by its weak spot
    titan_change('Battle Titan Release'); quake('Battle Titan'); quake('Battle Titan Crit', 124, 1.35); grasp('Battle Seized'); bite('Battle Titan Bite')
    hew('Battle Body Cut', [(-.6, 0, .2)]); bared('Battle Weak Open'); hew('Battle Weak Struck', [(-.5, 0, .24), (.55, .16, .24)], 130, 26, 9, .8); steam('Battle Steam')

def main():
    os.makedirs(OUT, exist_ok=True); os.makedirs(BATTLE, exist_ok=True); battle()
    beam('Cero', 'cero', .4); beam('Cero Debil', 'cero', .2, 2); beam('Cero Sincronizado', 'cero', .27, 3, twin=.3)
    beam('Cero Oscuras', 'dark', .52, 4, cuts=(.05, .16, .34, .5, .8)); beam('Gran Rey Cero', 'violet', .6, 5, twist=1); beam('Vizard Cero', 'mask', .46, 6, cuts=(.05, .2, .42, .62, .82))
    lightning('Hado 4 Byakurai', 'ice', .035, 1, 3); lightning('Hado 63 Raikoho', 'bolt', .07, 3, 5); lightning('Hado 88 Hiryu Gekizoku Shinten Raiho', 'blue', .1, 5, 8)
    blade('Shinso')
    orb('Bala', 'cero', .22, .7); orb('Bala Barrage', 'cero', .14, .5, balls=((.2, -.45), (0, -.1), (.25, .2), (-.25, .5), (-.4, -.35)))
    orb('Kido', 'reishi', .24, .8); orb('Hado 31 Shakkaho', 'fire', .36, .95, 6); orb('Hado 33 Sokatsui', 'blue', .4, 1.15, 7); orb('Hado 73 Soren Sokatsui', 'blue', .28, 1.1, 8, ((0, -.36), (0, .36)))
    orb('Spirit Shot', 'gold', .2, 1.)
    crescent('Getsuga', 'blue'); crescent('Final Getsuga Tensho', 'black', .92, .55, 12)
    arrow('Reishi Arrow', 'reishi'); arrow('Spirit Bow', 'reishi', ((0, 0, .85),)); arrow('Licht Regen', 'reishi', ((.1, -.6, .5), (-.15, -.32, .5), (.25, -.05, .5), (-.1, .25, .5), (.15, .55, .5))); arrow('Ginrei Kojaku', 'steel', ((0, 0, 1),))
    petals('Senbonzakura'); petals('Senbonzakura Kageyoshi', 150, .52, 42, .125); storm('Senbonzakura'); storm('Senbonzakura Kageyoshi', 130, 44, .13, 9); scatter('Haineko', 'ash', 'ash', 46, 14); scatter('Hyorinmaru', 'ice', 'shard', 24, 15); scatter('Sode no Shirayuki', 'ice', 'ash', 40, 16)
    burst('Cero', 'cero'); burst('Cero Oscuras', 'dark', 11, 18, size=.95); burst('Gran Rey Cero', 'violet', 12, 19, size=.98); burst('Bala', 'cero', 7, 20, size=.55)
    burst('Kido', 'reishi', 8, 21, size=.65); burst('Hado 31 Shakkaho', 'fire', 9, 22); burst('Hado 33 Sokatsui', 'blue', 9, 23); burst('Hado 63 Raikoho', 'bolt', 13, 24, size=.95); burst('Reishi Arrow', 'reishi', 6, 25, size=.6); burst('Spirit Shot', 'gold', 6, 26, size=.5)
    slash('Getsuga', 'blue'); slash('Final Getsuga Tensho', 'black', -.9, thick=.42); slash('Zanpakuto', 'steel', -.7, thick=.24)
    frost('Hyorinmaru'); frost('Sode no Shirayuki', seed=31)
    pillar('Shikai', 'reishi'); pillar('Bankai', 'black', 27, 'cero'); pillar('Resurreccion', 'bone', 33, 'cero')
    # Kido, by its number. Those without a line of their own share the plain "Kido" and "Bakudo" pictures.
    orb('Hado 1 Sho', 'steel', .16, .35); burst('Hado 1 Sho', 'steel', 5, 40, size=.5); lightning('Hado 11 Tsuzuri Raiden', 'bolt', .03, 2, 14); burst('Hado 11 Tsuzuri Raiden', 'bolt', 10, 41, size=.7)
    crescent('Hado 32 Okasen', 'gold', .92, .3, 15); burst('Hado 32 Okasen', 'gold', 8, 42); beam('Hado 54 Haien', 'violet', .3, 16); burst('Hado 54 Haien', 'violet', 7, 43); twister('Hado 58 Tenran', 'green')
    ring('Hado 78 Zangerin', 'gold'); coffin('Hado 90 Kurohitsugi'); orb('Hado 91 Senju Koten Taiho', 'petal', .12, .7, balls=tuple((.2 * np.cos(k * 1.7) - .1, -.8 + k * .178) for k in range(10))); burst('Hado 91 Senju Koten Taiho', 'petal', 14, 44, size=1.05)
    pillar('Hado 96 Itto Kaso', 'fire', 45); dragons('Hado 99 Goryutenmetsu', 'gold')
    ropes('Bakudo 4 Hainawa', 'bolt'); ropes('Bakudo 63 Sajo Sabaku', 'gold', 4, .12); bars('Bakudo 30 Shitotsu Sansen', 'bolt', 3); bars('Bakudo 61 Rikujokoro', 'gold', 6); bars('Bakudo 62 Hyapporankan', 'reishi', 12); pillars('Bakudo 75 Gochutekkan', 'steel'); holes('Bakudo 79 Kuyo Shibari')
    ward('Bakudo', 'reishi'); ward('Bakudo 39 Enkosen', 'gold'); ward('Bakudo 73 Tozansho', 'blue', 'pyramid'); ward('Bakudo 81 Danku', 'reishi', 'wall')
    # Swordsmanship
    cuts('Quick Cut', 'steel', [(-.35, 0, .3, 0)], .13); cuts('Rising Cut', 'steel', [(-1.1, 0, .36, 0)], .24); thrust('Piercing Thrust', 'steel'); cuts('Cross Cut', 'steel', [(-.8, 0, .12, 0), (.8, .3, .12, 0)], .2); cuts('Wide Sweep', 'steel', [(.05, 0, .62, 0), (.05, .12, .5, .16)], .2)
    cuts('Drawing Cut', 'reishi', [(-.15, 0, .05, 0), (-.15, .4, .03, -.2), (-.15, .4, .03, .2)], .13)
    # Fullbring, and a deck of cards
    pillar('Fullbring', 'green', 46, 'gold'); pillar('Complete Fullbring', 'gold', 47); burst('Fullbring Strike', 'green', 8, 48); beam('Bringer Light', 'green', .28, 17); cuts('Cross of Scaffold', 'green', [(1.57, 0, .02, 0), (0, .25, .02, 0)], .34)
    cards_shot('Card Throw'); cuts('Card Throw', 'gold', [(-.6, 0, .1, -.25), (-.5, .12, .1, .05), (-.7, .24, .1, .35)], .11); cards_wall('Card Wall'); cards_payout('Card Payout'); cards_shot('Card Payout', 9); cards_ante('Card Ante')
    # Mirrors
    ward('Mirror Ripple', 'ice'); bars('Mirror Lattice', 'ice', 9); burst('Mirror Shatter', 'ice', 12, 49)
    jobs = [j for j in JOBS if not ONLY or any(o in j[1][0] for o in ONLY)]
    with Pool(min(4, os.cpu_count() or 1)) as pool: pool.map(run, jobs, chunksize=1)
    print(len(os.listdir(OUT)), 'files,', sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)) // 1024, 'KB')

if __name__ == '__main__': main()
