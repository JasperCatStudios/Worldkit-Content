"""Pack a character's expressions into one moving portrait for WorldKit's Tea Time and Share a Meal.

  python worldkit.py FOLDER                     -> FOLDER/animated/<folder name> moving portrait.json
  python worldkit.py FOLDER --face Blush=love   use another picture for one face

A folder with many characters (Felix-Happy.png, Dimitri-Sad.png) gives a file for each of them (group.py sorts them):
  python worldkit.py FOLDER --who Felix Dimitri  only these
  python worldkit.py FOLDER --all               make everyone again, also those whose pictures did not change

portrait_maker.bat does the same on a page with buttons; what is chosen there is kept in portrait.json beside the pictures.
Every picture is laid on the neutral one, so only the face changes (match.py). --whole NAME uses a picture as it is.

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
import group
import match
import mouth
from group import FACES  # WorldKit's six faces, and the names a picture for each may have, best first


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


def choices_of(folder, who=None):
    """What was chosen on the check page (portrait.json beside the pictures); `who` in a folder with many characters."""
    if who:
        cast = choices_of(folder).get("cast")
        got = cast.get(who) if isinstance(cast, dict) else None
        return got if isinstance(got, dict) else {}
    try:
        got = json.loads((folder / "portrait.json").read_text(encoding="utf-8"))
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def made(folder, who, one):
    """Whether this character's file is there and newer than the pictures."""
    out = Path(folder) / "animated" / f"{who} moving portrait.json"
    return out.exists() and out.stat().st_mtime >= max(f.stat().st_mtime for f in one["files"])


def make(folder, faces=None, talk=None, quiet=(), whole=(), size=1024, quality=88, out=None, match_neutral=None, who=None, one=None):
    """Makes the file. Returns { file, kb, faces: { Happy: { picture, notes, blinks, talks, whole, warning } } }; ValueError in plain words.
    `who` and `one` (from group.py): one character of a folder with many."""
    folder = Path(folder)
    saved = choices_of(folder, who)
    talk = saved.get("talk", False) if talk is None else talk
    match_neutral = saved.get("match", True) if match_neutral is None else match_neutral
    quiet, whole = set(quiet) | set(saved.get("quiet", [])), set(whole) | set(saved.get("whole", []))
    files = one["files"] if one else sorted(folder.glob("*.png"))
    chosen = dict(one["faces"]) if one else {}
    for face, names in ({} if one else FACES).items():
        f = find(files, names)
        if f:
            chosen[face] = f
    for face, name in {**saved.get("faces", {}), **(faces or {})}.items():
        f = next((f for f in files if f.stem.lower() == str(name).lower().removesuffix(".png")), None)
        if face not in FACES or not f:
            raise ValueError(f"{face}={name}: the face must be one of {', '.join(FACES)}, and the picture must be in the folder.")
        chosen[face] = f
    if "Neutral" not in chosen:
        raise ValueError("There is no neutral.png in that folder. It is the only picture that must be there.")
    neutral = chosen["Neutral"]

    store = folder / "eyes.json"
    eyes = json.loads(store.read_text()) if store.exists() else {}
    for f in chosen.values():
        if f.stem not in eyes and animate.MODEL.exists():
            eyes[f.stem] = animate.detect(f)
            store.write_text("{\n" + ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in sorted(eyes.items())) + "\n}\n")

    dims = Image.open(neutral).size
    z = min(1, size / max(dims))
    small = (round(dims[0] * z), round(dims[1] * z))

    def load(path, strict=True):
        img = Image.open(path).convert("RGBA")
        if img.size != dims:
            if strict or abs(img.width / img.height - dims[0] / dims[1]) > 0.02:
                raise ValueError(f"{path.name} is {img.size[0]}x{img.size[1]}, but neutral is {dims[0]}x{dims[1]}. They must be the same size.")
            img = img.resize(dims, Image.LANCZOS)
        return np.array(img)

    shrink = lambda img: np.array(Image.fromarray(img).resize(small, Image.LANCZOS)) if z < 1 else img
    plain = load(neutral)
    clear = not (plain[[0, 0], [0, -1], 3] > 200).all()
    base_eyes = eyes.get(neutral.stem) or []
    matching = match_neutral and len(base_eyes) == 2
    if match_neutral and clear:
        plain = match.clean_edge(plain)
    home = mouth.find_mouth(plain, base_eyes) if len(base_eyes) == 2 else None
    img, rig_faces, sheet, report = {}, {}, [], {}
    for face, f in chosen.items():
        notes, warning = [], ""
        lids = eyes.get(f.stem) or []
        laid = f == neutral
        full = plain if laid else load(f, strict=False)
        if matching and not laid and f.stem not in whole:
            full, found = match.match(full, plain, base_eyes)
            laid = found["ok"]
            warning = found["why"]
            if laid:
                notes.append("laid on neutral")
                if found["moved"] and found["moved"] >= 0.35:  # the picture moved, and its eyes with it
                    lids = match.moved_eyes(lids, found["matrix"])
        if not laid and match_neutral and clear:
            full = match.clean_edge(full)
        base = shrink(full)
        if (base[[0, 0], [0, -1], 3] > 200).all():
            warning = (warning + " " if warning else "") + "It has no transparent background."
        img[f"face-{face}"] = data(base, quality)
        rig_faces[face] = {"eyes": None, "mouth": None}
        if lids:
            pair = [shrink(animate.blink(full, lids, c)) for c in (0.55, 1.0)]
            box = changed_box(pair, base)
            if box:
                rig_faces[face]["eyes"] = box
                for n, lid in enumerate(pair, 1):
                    img[f"eyes-{face}-{n}"] = data(lid[box[1]:box[3], box[0]:box[2]], 92)
                notes.append("blinks")
        mouths = [folder / "mouths" / f"{f.stem}-{n}.png" for n in (1, 2)]
        painted = all(m.exists() for m in mouths)
        pair = None
        if painted:
            pair = [load(m) for m in mouths]
        elif talk and f.stem not in quiet:
            found = mouth.find_on_neutral(full, plain, base_eyes, home) if home and laid and matching else mouth.find_mouth(full, lids)
            if found and not laid and len(lids) == 2 and mouth.teeth_above(full, found, lids):
                found = None
            if found:
                pair = [mouth.speak(full, found, amount) for amount in (0.5, 1.0)]
            else:
                notes.append("no mouth found, so it stays still")
        if pair:
            sheet.append((f.stem, full, pair))
            pair = [shrink(m) for m in pair]
            box = changed_box(pair, base)
            if painted and box and (box[2] - box[0]) * (box[3] - box[1]) > base.shape[0] * base.shape[1] * 0.15:
                raise ValueError(f"The mouth pictures for {f.stem} differ from it in more than the mouth. Paint only the mouth on a copy.")
            if box:
                rig_faces[face]["mouth"] = box
                for n, m in enumerate(pair, 1):
                    img[f"mouth-{face}-{n}"] = data(m[box[1]:box[3], box[0]:box[2]], 92)
                notes.append("talks, painted by hand" if painted else "talks")
        report[face] = {"picture": f.stem, "notes": notes, "warning": warning, "blinks": bool(rig_faces[face]["eyes"]), "talks": bool(rig_faces[face]["mouth"]),
                        "painted": painted, "laid": laid, "quiet": f.stem in quiet, "whole": f.stem in whole}

    # Where the head is, from the eyes of the neutral picture (else from the outline), and what moves how
    alpha = shrink(plain)[..., 3] > 20
    ys, xs = np.nonzero(alpha)
    top, bottom = int(ys.min()), int(ys.max())
    e = [[v * z for v in eye] for eye in base_eyes]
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
    rig = {"width": small[0], "height": small[1], "head": r(head), "faces": rig_faces,
           "motion": {"still": round(float(still), 1), "chest": r([x, chin + h * 0.75, h * 0.5]), "neck": r([x, chin - h * 0.05, chin + h * 0.4])}}
    out = Path(out) if out else folder / "animated" / f"{who or (folder.parent if folder.name.lower() == 'expressions' else folder).name} moving portrait.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    if sheet:
        # each talking face three times, so a wrong mouth is seen at a glance
        rows = Image.new("RGB", (900, 300 * len(sheet)), (110, 110, 115))
        for n, (name, full, pair) in enumerate(sheet):
            box = changed_box(pair, full) or [0, 0, *dims]
            mx, my, half = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, max(box[2] - box[0], box[3] - box[1]) * 1.4
            for k, m in enumerate([full, *pair]):
                cut = Image.fromarray(m).crop((round(mx - half), round(my - half), round(mx + half), round(my + half))).resize((300, 300), Image.LANCZOS)
                rows.paste(cut, (k * 300, n * 300), cut)
        rows.save(out.parent / (f"{who} mouths.png" if who else "mouths.png"))
    out.write_text(json.dumps({"format": "worldkit-moving-portrait-2", "rig": rig, "img": img}))
    return {"file": str(out), "kb": out.stat().st_size // 1024, "talk": bool(talk), "match": bool(match_neutral), "faces": report,
            "missing": [n for n in FACES if n not in chosen], "eyeModel": animate.MODEL.exists()}


def tell(done):
    for face, f in done["faces"].items():
        print(f"  {face}: {f['picture']}.png" + (f" ({', '.join(f['notes'])})" if f["notes"] else "") + ("" if f["blinks"] else " - no blink; see fix_eyes.bat"))
        if f["warning"]:
            print(f"    look at this one: {f['warning']}")
    print(f"{done['file']}: {len(done['faces'])} faces, {done['kb']} KB", flush=True)


def make_cast(a, cast, left):
    """Everybody in the folder, one after the other. One that goes wrong does not stop the rest."""
    if a.out or a.face:
        sys.exit("--out and --face are for the folder of one character. Choose pictures on the page of portrait_maker.bat instead.")
    names = {n.lower(): n for n in cast}
    unknown = [w for w in a.who if w.lower() not in names]
    if unknown:
        sys.exit(f"Not in this folder: {', '.join(unknown)}. There is: {', '.join(cast)}")
    todo = [names[w.lower()] for w in a.who] or list(cast)
    wrong, look, same = [], [], 0
    for n, who in enumerate(todo, 1):
        if not a.all and not a.who and made(a.folder, who, cast[who]):
            same += 1
            continue
        print(f"\n{who} ({n} of {len(todo)})", flush=True)
        for note in cast[who]["notes"]:
            print(f"  {note}")
        try:
            done = make(a.folder, None, a.talk, a.quiet, a.whole, a.size, a.quality, None, False if a.no_match else None, who, cast[who])
            tell(done)
            look += [f"{who}: {', '.join(f for f, v in done['faces'].items() if v['warning'])}"] if any(v["warning"] for v in done["faces"].values()) else []
        except Exception as err:
            wrong.append(f"{who}: {err}")
            print(f"  did not work: {err}", flush=True)
    print(f"\nFinished: {len(todo) - same - len(wrong)} made, {same} already there, {len(wrong)} did not work.")
    for title, rows in (("Did not work", wrong), ("Worth a look", look), ("Pictures that were not used", [f"{name}: {why}" for name, why in left])):
        if rows:
            print(f"\n{title}:\n  " + "\n  ".join(rows))
    if wrong:
        sys.exit(1)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", type=Path)
    p.add_argument("--face", action="append", default=[], metavar="Blush=love", help="use this picture for that face")
    p.add_argument("--talk", action="store_true", default=None, help="find the mouths and make them move")
    p.add_argument("--quiet", nargs="+", default=[], metavar="NAME", help="pictures whose mouth must not move")
    p.add_argument("--whole", nargs="+", default=[], metavar="NAME", help="pictures to use as they are, not laid on neutral")
    p.add_argument("--no-match", action="store_true", help="use every picture as it is")
    p.add_argument("--size", type=int, default=1024, help="longest side of the pictures (default 1024)")
    p.add_argument("--quality", type=int, default=88)
    p.add_argument("--out", type=Path)
    p.add_argument("--who", nargs="+", default=[], metavar="NAME", help="in a folder with many characters: only these")
    p.add_argument("--all", action="store_true", help="in a folder with many characters: also make again what is already there")
    a = p.parse_args()
    many = group.many(a.folder)
    if many:
        return make_cast(a, *many)
    try:
        done = make(a.folder, dict(i.partition("=")[::2] for i in a.face), a.talk, a.quiet, a.whole, a.size, a.quality, a.out, False if a.no_match else None)
    except ValueError as err:
        sys.exit(str(err))
    tell(done)


if __name__ == "__main__":
    main()
