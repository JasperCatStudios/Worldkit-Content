# Expression Animator

Turns transparent character sprites (PNG) into looping animated WebP: breathing, idle sway and blinking.
Feet stay planted. Output keeps the sprite's name (`joy.png` -> `animated/joy.webp`), so SillyTavern
expression folders can use the results directly.

## First time
Install Python from python.org, then double-click `setup.bat`. It installs what the tool needs and downloads the model that finds
the eyes (43 MB). This runs on a computer, not on a phone.

## Use
Drag a sprite folder onto `animate.bat`, or:

    python animate.py "path\to\sprites"
    python animate.py "path\to\sprites" --only joy anger

Eyes are found automatically on the first run and saved to `eyes.json` in the sprite folder.

## Fixing a blink
Drag the folder onto `fix_eyes.bat` (or add `--edit`). Click the face to zoom, `C` to clear the eyes,
then click left corner, right corner, top lid, bottom lid for each eye. `B` previews the closed eyes,
`N` means "no blink". Then run `animate.py` again.

## Moving portrait for WorldKit
Drag the folder onto `portrait_maker.bat`. A page opens in your browser where every face blinks and talks. It makes one small file,
`animated/<name> moving portrait.json`, for the Tea Time and Share a Meal screens. Add it on the character's profile, Gallery tab,
"Add a moving portrait". The page runs on your own computer only.

**Many characters in one folder.** Name the pictures `character-expression.png` (`Felix-Happy.png`, `TS-Dimitri-Sad.png`) and drag the
whole folder onto `portrait_maker.bat`. The page lists everybody. **Make everyone** makes a file for each of them, about ten seconds a
character; the next time it only makes those with new or changed pictures. Click a name to see and mend that character. Nothing is moved or renamed.
- The last word is the expression, the rest is the character, so names may have hyphens. Everybody needs a `neutral`.
- The others are `happy`, `angry`, `sad`, `surprised`, `blush`, or `joy`, `anger`, `sadness`, `surprise`, `embarrassment`. Small spelling
  mistakes are understood (`Haooy`), and the page says so.
- Pictures that could not be used are listed with the reason.
- Without the page: drag the folder onto `worldkit_talking.bat`. To only see who is in it: `python group.py "folder"`.

On the page you can:
- keep a mouth still, or choose another picture for a face,
- fix the eyes by hand,
- read the pictures again after you made one over.

**Pictures made by an image model.** Such edits shift a little each time, and the hair and clothes would swim when the face changes.
So every picture is laid on `neutral`: it is lined up, its colours are evened out, and only the face is carried over. When more than
the face changed (hands in the picture, another pose, closer or further away), the page says so and uses the picture as it is.
Making that one picture again usually helps. Ask for "only the face changes, same size, same place, no hands".

`worldkit.bat` and `worldkit_talking.bat` make the same file without the page.

It uses up to six pictures, all the same size: `neutral` (the only one it must have), `joy`, `anger`, `sadness`, `surprise`,
`embarrassment`. To use another picture for a face: `python worldkit.py "folder" --face Blush=love`.

**Talking (optional).** Use `worldkit_talking.bat` instead. It finds each mouth by itself: a shut mouth opens, an open one closes a
little. A mouth hidden behind a hand stays still. Look at `animated/mouths.png` afterwards. If one looks wrong:
- leave it still: `python worldkit.py "folder" --talk --quiet joy`, or
- paint it yourself: make a folder `mouths` beside the pictures, copy the picture into it twice, change only the mouth, and call
  them `joy-1.png` (a little open) and `joy-2.png` (wide open).

## Options
| Option | Default | Meaning |
|---|---|---|
| `--strength` | 1.0 | amount of movement (0 = blink only) |
| `--seconds` | 8 | loop length |
| `--breaths` | 2 | breaths per loop |
| `--fps` | 12.5 | frame rate |
| `--scale` | 1.0 | output size (0.75 = smaller files) |
| `--quality` | 80 | WebP quality |
| `--no-blink` | | body movement only |

To redo eye detection, delete the folder's `eyes.json`.

Needs Python with `pillow numpy opencv-python onnxruntime`. `setup.bat` installs them.
The eye model is `eye_detect_v1.0_s` from [deepghs/anime_eye_detection](https://huggingface.co/deepghs/anime_eye_detection) (OpenRAIL licence). It is
downloaded from there and is not part of this folder.
