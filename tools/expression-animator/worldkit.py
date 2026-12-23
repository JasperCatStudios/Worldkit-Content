"""Pack a character's expressions into one moving portrait for WorldKit's Tea Time and Share a Meal.

  python worldkit.py FOLDER                     -> FOLDER/animated/<folder name> moving portrait.json
  python worldkit.py FOLDER --face Blush=love   use another picture for one face

It uses up to six pictures: neutral (the only one it must have), joy, anger, sadness, surprise and embarrassment.
WorldKit does the moving, so the file stays small. Blinks are painted as in animate.py; fix them with fix_eyes.bat.

Talking (optional):
  python worldkit.py FOLDER --talk              find each mouth and make it move
  python worldkit.py FOLDER --talk --quiet joy  but not this one

Look at "animated/mouths.png" afterwards. If a mouth is wrong, paint it yourself: make a folder "mouths" beside the pictures,
copy the picture into it twice, change only the mouth, and call them joy-1.png (a little open) and joy-2.png (wide open).
Mouths painted by hand are always used, with or without --talk.
"""
import argparse, base64, io, json, sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import animate
import mouth

# WorldKit's six faces, and the names a picture for each may have, best first
FACES = {
    "Neutral": ["neutral"],
    "Happy": ["joy", "happy", "amusement", "content"],
    "Angry": ["anger", "angry", "annoyance"],
    "Sad": ["sadness", "sad", "disappointment", "grief"],
    "Surprised": ["surprise", "surprised", "realization"],
    "Blush": ["embarrassment", "blush", "love"],
}


def find(files, names):
    """A picture called joy.png, or ending in it (Felix-Happy.png)."""
    for name in names:
        for f in files:
            stem = f.stem.lower()
            if stem == name or stem.endswith(("-" + name, "_" + name, " " + name)):
                return f


def data(img, quality):
    out = io.BytesIO()
    Image.fromarray(img).save(out, "WEBP", quality=quality, alpha_quality=90, method=6)
    return "data:image/webp;base64," + base64.b64encode(out.getvalue()).decode()


def changed_box(images, base, pad=3, above=0):
    """The smallest box holding everything that differs from the base picture."""
    visible = base[..., 3] > 20
    diff = np.zeros(base.shape[:2], bool)
    for img in images:
        diff |= (np.abs(img[..., :3].astype(int) - base[..., :3]).max(2) > 12) & visible
    # single stray pixels are not a change
    diff = cv2.morphologyEx(diff.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    ys, xs = np.nonzero(diff)
    if not len(xs):
        return None
    h, w = base.shape[:2]
    return [int(max(xs.min() - pad, 0)), int(max(ys.min() - pad, 0)), int(min(xs.max() + 1 + pad, w)), int(min(ys.max() + 1 + pad, h))]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", type=Path)
    p.add_argument("--face", action="append", default=[], metavar="Blush=love", help="use this picture for that face")
    p.add_argument("--talk", action="store_true", help="find the mouths and make them move")
    p.add_argument("--quiet", nargs="+", default=[], metavar="NAME", help="pictures whose mouth must not move")
    p.add_argument("--size", type=int, default=1024, help="longest side of the pictures (default 1024)")
    p.add_argument("--quality", type=int, default=88)
    p.add_argument("--out", type=Path)
    a = p.parse_args()

    files = sorted(a.folder.glob("*.png"))
    chosen = {}
    for face, names in FACES.items():
        f = find(files, names)
        if f:
            chosen[face] = f
    for item in a.face:
        face, _, name = item.partition("=")
        f = next((f for f in files if f.stem.lower() == name.lower().removesuffix(".png")), None)
        if face not in FACES or not f:
            sys.exit(f"--face {item}: the face must be one of {', '.join(FACES)}, and the picture must be in the folder.")
        chosen[face] = f
    if "Neutral" not in chosen:
        sys.exit("There is no neutral.png in that folder. It is the only picture that must be there.")

    store = a.folder / "eyes.json"
    eyes = json.loads(store.read_text()) if store.exists() else {}
    for f in chosen.values():
        if f.stem not in eyes and animate.MODEL.exists():
            eyes[f.stem] = animate.detect(f)
            store.write_text("{\n" + ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in sorted(eyes.items())) + "\n}\n")

    size = Image.open(chosen["Neutral"]).size
    z = min(1, a.size / max(size))
    small = (round(size[0] * z), round(size[1] * z))

    def load(path):
        img = Image.open(path).convert("RGBA")
        if img.size != size:
            sys.exit(f"{path.name} is {img.size[0]}x{img.size[1]}, but neutral is {size[0]}x{size[1]}. They must be the same size.")
        return np.array(img)

    shrink = lambda img: np.array(Image.fromarray(img).resize(small, Image.LANCZOS)) if z < 1 else img
    img, faces, sheet = {}, {}, []
    for face, f in chosen.items():
        full = load(f)
        base = shrink(full)
        if (base[[0, 0], [0, -1], 3] > 200).all():
            print(f"  warning: {f.name} has no transparent background")
        img[f"face-{face}"] = data(base, a.quality)
        faces[face] = {"eyes": None, "mouth": None}
        notes = []
        lids = eyes.get(f.stem) or []
        if lids:
            pair = [shrink(animate.blink(full, lids, c)) for c in (0.55, 1.0)]
            box = changed_box(pair, base)
            if box:
                faces[face]["eyes"] = box
                for n, lid in enumerate(pair, 1):
                    img[f"eyes-{face}-{n}"] = data(lid[box[1]:box[3], box[0]:box[2]], 92)
                notes.append("blinks")
        mouths = [a.folder / "mouths" / f"{f.stem}-{n}.png" for n in (1, 2)]
        painted = all(m.exists() for m in mouths)
        pair = None
        if painted:
            pair = [load(m) for m in mouths]
        elif a.talk and f.stem not in a.quiet:
            found = mouth.find_mouth(full, lids)
            if found:
                pair = [mouth.speak(full, found, amount) for amount in (0.5, 1.0)]
            else:
                notes.append("no mouth found, so it stays still")
        if pair:
            sheet.append((f.stem, full, pair))
            pair = [shrink(m) for m in pair]
            box = changed_box(pair, base)
            if painted and box and (box[2] - box[0]) * (box[3] - box[1]) > base.shape[0] * base.shape[1] * 0.15:
                sys.exit(f"The mouth pictures for {f.stem} differ from it in more than the mouth. Paint only the mouth on a copy.")
            if box:
                faces[face]["mouth"] = box
                for n, m in enumerate(pair, 1):
                    img[f"mouth-{face}-{n}"] = data(m[box[1]:box[3], box[0]:box[2]], 92)
                notes.append("talks, painted by hand" if painted else "talks")
        print(f"  {face}: {f.name}" + (f" ({', '.join(notes)})" if notes else "") + ("" if faces[face]["eyes"] else " - no blink; see fix_eyes.bat"))

    # Where the head is, from the eyes of the neutral picture (else from the outline), and what moves how
    alpha = shrink(load(chosen["Neutral"]))[..., 3] > 20
    ys, xs = np.nonzero(alpha)
    top, bottom = int(ys.min()), int(ys.max())
    e = [[v * z for v in eye] for eye in eyes.get(chosen["Neutral"].stem) or []]
    if len(e) == 2:
        mid = [((v[0] + v[2]) / 2, (v[1] + v[3]) / 2) for v in e]
        apart = np.hypot(mid[0][0] - mid[1][0], mid[0][1] - mid[1][1])
        # a turned head shows its eyes closer together, so the eyes' own width counts too
        apart = max(apart, 1.45 * max(np.hypot(v[2] - v[0], v[3] - v[1]) for v in e))
        cx, cy = np.mean(mid, 0)
        head = [cx, cy - 1.7 * apart, 3.5 * apart]
    else:
        tall = (bottom - top) * (0.16 if not alpha[-2:].any() else 0.4)
        row = xs[ys < top + tall]
        head = [float(np.median(row)), top, tall]
    x, y, h = head
    chin = y + h
    # a bust runs off the bottom of the picture; a whole figure stands on its feet
    still = small[1] if bottom >= small[1] - 3 else chin + (bottom - chin) * 0.45
    r = lambda v: [round(float(n), 1) for n in v]
    rig = {"width": small[0], "height": small[1], "head": r(head), "faces": faces,
           "motion": {"still": round(float(still), 1), "chest": r([x, chin + h * 0.75, h * 0.5]), "neck": r([x, chin - h * 0.05, chin + h * 0.4])}}
    out = a.out or a.folder / "animated" / f"{(a.folder.parent if a.folder.name.lower() == 'expressions' else a.folder).name} moving portrait.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    if sheet:
        # each talking face three times, so a wrong mouth is seen at a glance
        rows = Image.new("RGB", (900, 300 * len(sheet)), (110, 110, 115))
        for n, (name, full, pair) in enumerate(sheet):
            box = changed_box(pair, full) or [0, 0, *size]
            mx, my, half = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, max(box[2] - box[0], box[3] - box[1]) * 1.4
            for k, m in enumerate([full, *pair]):
                cut = Image.fromarray(m).crop((round(mx - half), round(my - half), round(mx + half), round(my + half))).resize((300, 300), Image.LANCZOS)
                rows.paste(cut, (k * 300, n * 300), cut)
        rows.save(out.parent / "mouths.png")
        print(f"Check the mouths: {out.parent / 'mouths.png'}")
    out.write_text(json.dumps({"format": "worldkit-moving-portrait-2", "rig": rig, "img": img}))
    print(f"{out}: {len(faces)} faces, {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
