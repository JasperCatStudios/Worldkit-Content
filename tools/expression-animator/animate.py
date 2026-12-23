"""Turn transparent character sprites into looping animated WebP (breathing, idle sway, blink).

  python animate.py FOLDER                  animate every PNG in FOLDER -> FOLDER/animated
  python animate.py FOLDER --only joy love  just these
  python animate.py FOLDER --edit           click to mark eyes (needed once per new sprite)
"""
import argparse, json, math, os, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

SS = 4  # supersampling for eyelid drawing


def curve(x0, y0, x1, y1, bulge, n=40):
    """Points from corner to corner, bowing `bulge` px below the straight line (negative = above)."""
    t = np.linspace(0, 1, n)
    return np.stack([x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + bulge * 4 * t * (1 - t)], 1)


def poly(pts):
    return np.round(pts * SS * 16).astype(np.int32)  # 4 fractional bits


def patch(pixels, x0, y0, x1, y1):
    """Pixels of a box given in unscaled coordinates, from a supersampled image."""
    h, w = pixels.shape[:2]
    xa, xb = int(max(x0 * SS, 0)), int(min(x1 * SS, w))
    ya, yb = int(max(y0 * SS, 0)), int(min(y1 * SS, h))
    return pixels[ya:yb, xa:xb].reshape(-1, 3) if xb > xa and yb > ya else None


def blink(img, eyes, closed):
    """Return a copy of RGBA `img` with eyelids lowered by `closed` (0..1)."""
    out = img.copy()
    for x0, y0, x1, y1, up, down in eyes:
        width_px = max(math.hypot(x1 - x0, y1 - y0), 4)
        pad = int(up + down + width_px * 1.6) + 6
        bx0, bx1 = max(int(min(x0, x1)) - pad, 0), min(int(max(x0, x1)) + pad, img.shape[1])
        by0 = max(int(min(y0, y1) - up) - pad, 0)
        by1 = min(int(max(y0, y1) + down) + pad, img.shape[0])
        roi = out[by0:by1, bx0:bx1]
        big = cv2.resize(roi[..., :3], None, fx=SS, fy=SS, interpolation=cv2.INTER_CUBIC)
        a, b, c, d = x0 - bx0, y0 - by0, x1 - bx0, y1 - by0

        def area(top, bottom):
            m = np.zeros(big.shape[:2], np.uint8)
            cv2.fillPoly(m, [poly(np.vstack([top, bottom[::-1]]))], 255, cv2.LINE_8, 4)
            return m

        # whole eye including upper lashes and the wing past the outer corner
        dx, dy = (c - a) * 0.12, (d - b) * 0.12
        upper = curve(a - dx, b - dy, c + dx, d + dy, -(up + width_px * 0.16))
        lower = curve(a - dx, b - dy, c + dx, d + dy, down + width_px * 0.16)
        eye = area(upper, lower)

        # colours are read from this character: skin from the cheek, hair from above the eye
        lab = cv2.cvtColor(big, cv2.COLOR_RGB2LAB).astype(np.float32) * np.float32([0.5, 1, 1])
        mx, my = (a + c) / 2, (b + d) / 2
        skin_ref = patch(lab, mx - width_px * 0.3, my + down + width_px * 0.3,
                         mx + width_px * 0.3, my + down + width_px * 0.75)
        if skin_ref is None:
            continue
        skin_like = np.linalg.norm(lab - np.median(skin_ref, 0), axis=2) < 17
        line = lab[..., 0] < 38  # dark line art

        # bangs that cross the eye must stay in front of the lid: hair colour that reaches in from above
        hair = np.zeros(eye.shape, np.uint8)
        above = patch(lab, mx - width_px * 0.7, my - up - width_px * 1.5,
                      mx + width_px * 0.7, my - up - width_px * 0.5)
        if above is not None:
            above = above[(np.linalg.norm(above - np.median(skin_ref, 0), axis=1) > 20) & (above[:, 0] > 38)]
        if above is not None and len(above) > 50:
            like = np.linalg.norm(lab - np.median(above, 0), axis=2) < 22
            # opening drops thin line art, so only real strands of hair survive
            solid = cv2.morphologyEx((like & ~skin_like & ~line).astype(np.uint8), cv2.MORPH_OPEN,
                                     cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (SS * 2 + 1, SS * 2 + 1)))
            _, parts = cv2.connectedComponents(solid)
            top_y = curve(a - dx, b - dy, c + dx, d + dy, -(up + width_px * 0.45))
            outside = area(curve(a - dx, b - dy, c + dx, d + dy, -(up + width_px * 3)), top_y) > 0
            reaching = np.setdiff1d(np.unique(parts[outside]), [0])
            hair = np.isin(parts, reaching).astype(np.uint8) * 255
            hair = cv2.dilate(hair, np.ones((SS * 2 + 1, SS * 2 + 1), np.uint8))

        # skin fill: one smooth gradient fitted to the clean skin around the eye
        k = np.ones((SS * 3 + 1, SS * 3 + 1), np.uint8)
        reach = max(3, int(abs(c - a) * 0.3)) * SS | 1
        ring = cv2.dilate(eye, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (reach, reach)))
        blocked = cv2.dilate(eye | hair | line.astype(np.uint8) * 255, k) > 0
        sample = (ring > 0) & skin_like & ~blocked
        if sample.sum() < 40:
            sample = skin_like & ~blocked
        if sample.sum() < 40:
            continue  # no skin to borrow: leave this eye open
        yy, xx = np.nonzero(sample)
        col = big[sample].astype(np.float64)
        good = np.abs(col - np.median(col, 0)).sum(1) < 45  # drop irises, lips, blush edges
        A = np.stack([xx, yy, np.ones_like(xx)], 1).astype(np.float64)
        coef = np.linalg.lstsq(A[good], col[good], rcond=None)[0]
        gy, gx = np.mgrid[0:big.shape[0], 0:big.shape[1]]
        skin = np.stack([gx, gy, np.ones_like(gx)], 2) @ coef
        lo, hi = np.percentile(col[good], [3, 97], axis=0)
        skin = np.clip(skin, lo, hi).astype(np.uint8)

        # the lid edge travels from the open lash line down to a shallow closed curve
        shut = down * 0.55
        lid_bulge = -(up + 0.5) + (shut + up + 0.5) * closed
        lid = curve(a - dx, b - dy, c + dx, d + dy, lid_bulge)
        covered = area(curve(a - dx, b - dy, c + dx, d + dy, -(up + width_px * 0.2)),
                       lid if closed < 0.99 else lower)

        # an upper lash line outside that shape goes too; ink that runs on further out is a brow or hair, and stays
        def grown(share):
            size = max(1, int(width_px * share * SS)) * 2 + 1
            return cv2.dilate(eye, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))) > 0
        over = np.zeros(eye.shape, bool)
        slope = (d - b) / ((c - a) or 1)
        over[(gy / SS) < b + slope * (gx / SS - a) + down * 0.5] = True
        near, rim = grown(0.2), grown(0.24)
        ink_there = ((lab[..., 0] < 60) & ~skin_like & rim & over & (hair == 0) & (covered == 0)).astype(np.uint8)
        _, parts = cv2.connectedComponents(ink_there)
        beside = cv2.dilate(covered, np.ones((SS * 2 + 1, SS * 2 + 1), np.uint8)) > 0
        gone = set(np.unique(parts[beside])) - {0}
        for p in gone:
            piece = parts == p
            if (piece & ~near).sum() > 0.12 * piece.sum():  # runs on: take only what hugs the eye
                piece &= grown(0.09)
            covered[(cv2.dilate(piece.astype(np.uint8), np.ones((SS * 2 + 1, SS * 2 + 1), np.uint8)) > 0) & (hair == 0)] = 255

        painted = big.copy()
        painted[covered > 0] = skin[covered > 0]
        lash = painted.copy()
        ink = (52, 24, 24)
        width = max(0.8, width_px * 0.075)
        cv2.polylines(lash, [poly(lid)], False, ink, int(width * SS), cv2.LINE_AA, 4)
        mid = lid[8:-8]
        cv2.polylines(lash, [poly(mid)], False, ink, int(width * 1.5 * SS), cv2.LINE_AA, 4)

        keep = (hair > 0)
        lash[keep] = big[keep]
        changed = cv2.GaussianBlur((np.any(lash != big, axis=2)).astype(np.float32), (0, 0), SS * 0.4)
        down_rgb = cv2.resize(lash, (roi.shape[1], roi.shape[0]), interpolation=cv2.INTER_AREA)
        w = cv2.resize(changed, (roi.shape[1], roi.shape[0]), interpolation=cv2.INTER_AREA)[..., None]
        w = np.clip(w * 1.6, 0, 1)
        roi[..., :3] = (roi[..., :3] * (1 - w) + down_rgb * w + 0.5).astype(np.uint8)
    return out


MODEL = Path(__file__).parent / "models" / "eye_detect.onnx"
_session = None


def detect(path):
    """Find the eyes of one sprite automatically. Returns a list in eyes.json format."""
    global _session
    if _session is None:
        import onnxruntime as ort
        _session = ort.InferenceSession(str(MODEL), providers=["CPUExecutionProvider"])
    im = Image.open(path).convert("RGBA")
    x0, y0, x1, y1 = im.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()
    bg = Image.new("RGB", im.size, (128, 128, 128))
    bg.paste(im, mask=im)
    found = []
    # look at the top of the character; the larger windows cover chibi proportions and busts
    windows = [(x0, y0, x1, y0 + max(int((y1 - y0) * part), 32)) for part in (0.3, 0.55, 1.0)]
    bw, bh = x1 - x0, y1 - y0
    tiles = [(x0 + int(bw * i * 0.25), y0 + int(bh * j * 0.2), x0 + int(bw * (i * 0.25 + 0.5)),
              y0 + int(bh * (j * 0.2 + 0.3))) for j in (0, 1) for i in (0, 1, 2)]
    for n, window in enumerate(windows + tiles):
        if n == len(windows) and found:
            break
        left, top = window[:2]
        crop = bg.crop(window)
        z = 640 / max(crop.size)
        w, h = max(round(crop.width * z), 1), max(round(crop.height * z), 1)
        canvas = Image.new("RGB", (640, 640), (128, 128, 128))
        canvas.paste(crop.resize((w, h), Image.LANCZOS), (0, 0))
        data = np.asarray(canvas, np.float32).transpose(2, 0, 1)[None] / 255
        out = _session.run(None, {"images": data})[0][0]
        if out.shape[0] < out.shape[1]:
            out = out.T
        for cx, cy, ew, eh, score in out[out[:, 4] > 0.228]:
            found.append((float(score), left + cx / z, top + cy / z, ew / z, eh / z))

    keep = []
    for f in sorted(found, reverse=True):
        if all(abs(f[1] - k[1]) > (f[3] + k[3]) / 3 or abs(f[2] - k[2]) > (f[4] + k[4]) / 3 for k in keep):
            keep.append(f)
    if not keep:
        return []
    # partner of the best eye: similar size, a plausible distance away
    best = keep[0]
    mates = [k for k in keep[1:] if 0.45 < k[3] / best[3] < 2.2
             and best[3] * 0.8 < math.hypot(k[1] - best[1], k[2] - best[2]) < best[3] * 4]
    if not mates and best[0] < 0.6:  # a lone weak hit is usually armour or jewellery
        return []
    pair = sorted([best] + mates[:1], key=lambda k: k[1])
    tilt = (pair[1][2] - pair[0][2]) / (pair[1][1] - pair[0][1] or 1) if len(pair) == 2 else 0
    tilt = max(-0.8, min(tilt, 0.8))

    eyes = []
    for _, cx, cy, bw, bh in pair:
        if bh / bw < 0.27:  # just a lash line: already closed
            continue
        half = bw * 0.47
        mid = cy + bh * 0.06
        eyes.append([round(cx - half), round(mid - tilt * half), round(cx + half), round(mid + tilt * half),
                     round(bh * 0.46), round(bh * 0.40)])
    return eyes


def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Body:
    """Warps a premultiplied sprite. Feet stay planted; chest, shoulders and head move."""

    def __init__(self, img):
        a = img[..., 3]
        ys, xs = np.nonzero(a > 20)
        self.top, self.bottom = ys.min(), ys.max()
        H = self.bottom - self.top
        self.H = H
        band = (ys > self.top + 0.25 * H) & (ys < self.top + 0.45 * H)
        self.cx = float(np.median(xs[band]))
        pm = img.astype(np.float32)
        pm[..., :3] *= pm[..., 3:] / 255
        self.pm = pm
        self.gx, self.gy = np.meshgrid(np.arange(a.shape[1], dtype=np.float32),
                                       np.arange(a.shape[0], dtype=np.float32))
        h = (self.bottom - self.gy) / H  # 0 at the soles, 1 at the top of the hair
        self.lift = smooth(0.45, 0.74, h)
        self.chest = np.exp(-((h - 0.68) / 0.06) ** 2) * np.exp(-((self.gx - self.cx) / (0.10 * H)) ** 2)
        self.sway = np.clip(h, 0, 1) ** 2

    def frame(self, pm, breath, sway, amp):
        unit = self.H / 1200
        map_y = self.gy + self.lift * (breath * 5.0 * amp * unit)
        map_x = self.gx - (self.gx - self.cx) * self.chest * (breath * 0.022 * amp)
        map_x = map_x - self.sway * (sway * 3.5 * amp * unit)
        w = cv2.remap(pm, map_x.astype(np.float32), map_y.astype(np.float32), cv2.INTER_CUBIC,
                      borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        alpha = np.clip(w[..., 3:], 0, 255)
        rgb = np.where(alpha > 0.5, w[..., :3] * 255 / np.maximum(alpha, 0.5), 0)
        return np.dstack([np.clip(rgb, 0, 255), alpha]).round().astype(np.uint8)


def timeline(a):
    """List of (time_ms, duration_ms, eyelid_closed)."""
    loop = int(a.seconds * 1000)
    step = round(1000 / a.fps)
    # one single blink and one double blink per loop
    starts = [] if a.no_blink else [int(loop * f) for f in (0.28, 0.72)] + [int(loop * 0.72) + 300]
    shape = [(40, 0.55), (90, 1.0), (50, 0.65), (40, 0.3)]
    frames, t = [], 0
    pending = sorted(starts)
    while t < loop:
        if pending and t + step > pending[0]:
            gap = pending.pop(0) - t
            if gap >= 20:
                frames.append((t, gap, 0.0))
                t += gap
            for dur, closed in shape:
                frames.append((t, dur, closed))
                t += dur
            continue
        dur = min(step, loop - t)
        frames.append((t, dur, 0.0))
        t += dur
    return frames


def render(job):
    path, eyes, a = job
    img = np.array(Image.open(path).convert("RGBA"))
    body = Body(img)
    cache = {0.0: body.pm}
    frames, durations = [], []
    loop = a.seconds * 1000
    for t, dur, closed in timeline(a):
        if not eyes:
            closed = 0.0
        if closed not in cache:
            lid = blink(img, eyes, closed).astype(np.float32)
            lid[..., :3] *= lid[..., 3:] / 255
            cache[closed] = lid
        phase = t / loop
        breath = 0.5 - 0.5 * math.cos(2 * math.pi * phase * a.breaths)
        sway = math.sin(2 * math.pi * phase)
        f = Image.fromarray(body.frame(cache[closed], breath, sway, a.strength))
        if a.scale != 1:
            f = f.resize((round(f.width * a.scale), round(f.height * a.scale)), Image.LANCZOS)
        frames.append(f)
        durations.append(dur)
    out = Path(a.out) / (path.stem + ".webp")
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durations, loop=0,
                   quality=a.quality, alpha_quality=60, method=4, minimize_size=False)
    return f"{out.name}: {len(frames)} frames, {out.stat().st_size / 1e6:.1f} MB"


def edit(files, eyes, save):
    """Click 4 points per eye: left corner, right corner, top of upper lid, bottom of lower lid."""
    import tkinter as tk
    from PIL import ImageDraw, ImageTk

    root = tk.Tk()
    label = tk.Label(root, font=("Segoe UI", 10))
    label.pack()
    canvas = tk.Canvas(root, width=1200, height=760, bg="#5a6e5a")
    canvas.pack()
    state = {"i": 0, "pts": [], "view": None, "img": None}
    # start at the first sprite that has no entry yet
    state["i"] = next((n for n, f in enumerate(files) if f.stem not in eyes), 0)

    def show():
        f = files[state["i"]]
        im = Image.open(f).convert("RGBA")
        if state["view"] is None:  # whole image first; click the face to zoom
            z = 760 / im.height
            view = (0, 0, z)
            shown = im.resize((round(im.width * z), 760))
        else:
            x, y, z = view = state["view"]
            shown = im.crop((x, y, x + 1200 // z, y + 760 // z)).resize((1200, 760), Image.LANCZOS)
        d = ImageDraw.Draw(shown)
        x, y, z = view
        S = lambda p: ((p[0] - x) * z, (p[1] - y) * z)
        for x0, y0, x1, y1, up, down in eyes.get(f.stem, []):
            for b in (-up, down):
                d.line([S(p) for p in curve(x0, y0, x1, y1, b)], fill="cyan", width=1)
        for p in state["pts"]:
            px, py = S(p)
            d.ellipse((px - 3, py - 3, px + 3, py + 3), fill="yellow")
        state["img"] = ImageTk.PhotoImage(shown)
        canvas.delete("all")
        canvas.create_image(0, 0, anchor="nw", image=state["img"])
        step = ["left corner", "right corner", "top of upper lid", "bottom of lower lid"]
        hint = "click the face to zoom" if state["view"] is None else f"click {step[len(state['pts']) % 4]}"
        label.config(text=f"{f.stem}  ({state['i'] + 1}/{len(files)}) - {hint}    "
                          "[Right/Left] next/prev   [C] clear eyes   [N] eyes closed, no blink   [B] preview blink")

    def click(e):
        if state["view"] is None:
            z = 760 / Image.open(files[state["i"]]).height
            state["view"] = (max(int(e.x / z) - 100, 0), max(int(e.y / z) - 63, 0), 6)
        else:
            x, y, z = state["view"]
            state["pts"].append((x + e.x / z, y + e.y / z))
            if len(state["pts"]) == 4:
                (ax, ay), (bx, by), top, bot = state["pts"]
                chord = lambda p: ay + (by - ay) * (p[0] - ax) / ((bx - ax) or 1)
                eyes.setdefault(files[state["i"]].stem, []).append(
                    [round(ax), round(ay), round(bx), round(by),
                     round(chord(top) - top[1]), round(bot[1] - chord(bot))])
                state["pts"] = []
                save()
        show()

    def go(n):
        state.update(i=(state["i"] + n) % len(files), pts=[], view=None)
        show()

    def clear(_=None, closed=False):
        name = files[state["i"]].stem
        if closed:
            eyes[name] = []
        else:
            eyes.pop(name, None)
        state["pts"] = []
        save()
        show()

    def preview(_):
        f = files[state["i"]]
        e = eyes.get(f.stem)
        if not e:
            return
        img = blink(np.array(Image.open(f).convert("RGBA")), e, 1.0)
        x = max(min(min(v[0], v[2]) for v in e) - 30, 0)
        y = max(min(v[1] for v in e) - 50, 0)
        shown = Image.fromarray(img).crop((x, y, x + 200, y + 127)).resize((1200, 760), Image.LANCZOS)
        state["img"] = ImageTk.PhotoImage(shown)
        canvas.delete("all")
        canvas.create_image(0, 0, anchor="nw", image=state["img"])

    canvas.bind("<Button-1>", click)
    root.bind("<Right>", lambda e: go(1))
    root.bind("<Left>", lambda e: go(-1))
    root.bind("c", clear)
    root.bind("n", lambda e: clear(closed=True))
    root.bind("b", preview)
    show()
    root.mainloop()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", type=Path)
    p.add_argument("--only", nargs="+", metavar="NAME", help="sprite names without .png")
    p.add_argument("--out", help="output folder (default FOLDER/animated)")
    p.add_argument("--seconds", type=float, default=8, help="loop length (default 8)")
    p.add_argument("--breaths", type=int, default=2, help="breaths per loop (default 2)")
    p.add_argument("--fps", type=float, default=12.5)
    p.add_argument("--strength", type=float, default=1.0, help="movement amount (0 = blink only)")
    p.add_argument("--scale", type=float, default=1.0, help="output size, e.g. 0.75")
    p.add_argument("--quality", type=int, default=80)
    p.add_argument("--no-blink", action="store_true")
    p.add_argument("--edit", action="store_true", help="mark or fix eye positions")
    p.add_argument("--detect", action="store_true", help="only find eyes and write eyes.json")
    a = p.parse_args()

    files = sorted(a.folder.glob("*.png"))
    if a.only:
        files = [f for f in files if f.stem in a.only]
    if not files:
        sys.exit("No matching PNG files found.")
    store = a.folder / "eyes.json"
    eyes = json.loads(store.read_text()) if store.exists() else {}

    def save():
        rows = ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in sorted(eyes.items()))
        store.write_text("{\n" + rows + "\n}\n")

    if a.edit:
        return edit(files, eyes, save)

    a.out = a.out or str(a.folder / "animated")
    Path(a.out).mkdir(parents=True, exist_ok=True)
    missing = [f for f in files if f.stem not in eyes]
    if missing and not a.no_blink:
        if MODEL.exists():
            print(f"Finding eyes in {len(missing)} sprites...")
            for f in missing:
                eyes[f.stem] = detect(f)
                if len(eyes[f.stem]) < 2:
                    print(f"  check {f.stem}: found {len(eyes[f.stem])} eyes (fix with --edit --only {f.stem})")
            save()
        else:
            print(f"No eye model at {MODEL}; these will not blink: {', '.join(f.stem for f in missing)}")
    if a.detect:
        return
    with ProcessPoolExecutor(max_workers=max(2, min((os.cpu_count() or 4) // 2, 8)),
                             initializer=cv2.setNumThreads, initargs=(1,)) as pool:
        for msg in pool.map(render, [(f, eyes.get(f.stem, []), a) for f in files]):
            print(msg, flush=True)


if __name__ == "__main__":
    main()
