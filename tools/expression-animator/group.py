"""One folder with the pictures of many characters: sorts them by name (Felix-Happy.png, TS-Felix-Happy.png, Death Knight_neutral.png).

  python group.py FOLDER     shows who is in it, and changes nothing

The last word is the expression, the rest is the character. Capitals do not matter. Nothing is moved or renamed.
"""
import difflib, re, sys
from pathlib import Path

FACES = {
    "Neutral": ["neutral"],
    "Happy": ["joy", "happy", "amusement", "content"],
    "Angry": ["anger", "angry", "annoyance"],
    "Sad": ["sadness", "sad", "disappointment", "grief"],
    "Surprised": ["surprise", "surprised", "realization"],
    "Blush": ["embarrassment", "blush", "love"],
}
WORDS = {w: face for face, words in FACES.items() for w in words}


def slip(word, free):
    """The face a misspelt word most likely means (Haooy, Suprised), among those the character has no picture for."""
    if len(word) < 5 or not word.isalpha():
        return None
    near = difflib.get_close_matches(word, [w for w in WORDS if WORDS[w] in free and w[0] == word[0]], 1, 0.6)
    return WORDS[near[0]] if near else None


def group(folder):
    """Returns (cast, left): cast = { name: { faces: { Happy: path }, files: [path], notes: [text] } }, left = [(file name, why)]."""
    files, cast, bare, left = sorted(Path(folder).glob("*.png")), {}, {}, []
    parted = []
    for f in files:
        m = re.match(r"^(.*[^\s_-])[\s_-]+([^\s_-]+)$", f.stem)
        if m and not m[2].isdigit():
            parted.append((f, m[1], m[2].lower()))
        elif m:
            left.append((f.name, "it ends in a number, not in an expression"))
        else:
            bare[f.stem.lower()] = f
    # who has a real expression; the longest name wins, so Ignatz-No-Glasses belongs to Ignatz
    known = {name.lower() for _, name, word in parted if word in WORDS}
    for f, name, word in parted:
        key = name.lower()
        if word not in WORDS and key not in known:
            owner = max((k for k in known if re.match(re.escape(k) + r"[\s_-]", key)), key=len, default=None)
            if owner:
                key, name, word = owner, name[:len(owner)], f.stem[len(owner):].strip(" _-").lower()
        one = cast.setdefault(key, {"name": name, "words": {}, "files": [], "notes": []})
        one["words"][word] = f
        one["files"].append(f)
        if word == "neutral":
            one["name"] = name
    out = {}
    for key, one in cast.items():
        faces = {}
        for face, words in FACES.items():
            hit = next((one["words"][w] for w in words if w in one["words"]), None)
            if hit:
                faces[face] = hit
        for word, f in one["words"].items():
            face = word not in WORDS and slip(word, [n for n in FACES if n not in faces])
            if face:
                faces[face] = f
                one["notes"].append(f"{f.name} is used as {face}")
        if "Neutral" not in faces and faces and key in bare:
            faces["Neutral"] = bare[key]
            one["files"].append(bare.pop(key))
            one["notes"].append(f"{faces['Neutral'].name} is used as Neutral")
        if "Neutral" in faces:
            out[one["name"]] = {"faces": {n: faces[n] for n in FACES if n in faces}, "files": sorted(one["files"]), "notes": one["notes"]}
        else:
            cast[key]["lost"] = True
    names = {n.lower(): n for n in out}
    for key, one in cast.items():
        if one.get("lost"):
            near = difflib.get_close_matches(key, names, 1, 0.8)
            why = f"no neutral picture for {one['name']}" + (f". Is this {names[near[0]]}? Then rename it" if near else "")
            left += [(f.name, why) for f in one["files"]]
    for key, f in bare.items():
        left.append((f.name, "the name has no expression" + (f"; {names[key]} has a set of their own" if key in names else "")))
    return dict(sorted(out.items(), key=lambda x: x[0].lower())), sorted(left)


def many(folder):
    """The cast of a folder with more than one character; None for the folder of one character."""
    cast, left = group(folder)
    return (cast, left) if len(cast) > 1 else None


if __name__ == "__main__":
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_dir():
        sys.exit(__doc__)
    cast, left = group(sys.argv[1])
    for name, one in cast.items():
        print(f"{name}: {', '.join(one['faces'])}" + "".join(f"\n    {n}" for n in one["notes"]))
    print(f"\n{len(cast)} characters. Not used: {len(left)}")
    for name, why in left:
        print(f"  {name}: {why}")
