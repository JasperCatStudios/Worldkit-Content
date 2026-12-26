# Worldkit sample content

Optional sample content for the [Worldkit extension](https://github.com/JasperCatStudios/WorldKit): a sample world, a lorebook, character packs and artwork, so you can try combat without making anything first. The extension works without any of this and does not download it. Nothing here is built in: you import it yourself, the same way you would import something a friend sent you. The franchise packs carry no portraits, no personal characters and no lorebook entries.

**Getting it, the easy way:** in SillyTavern open the Worldkit menu, then **Content Kit** in the side list. The address of this repository is already filled in. The tab lists what is here, and you press **Import**, **Download** or **Copy** on the pieces you want; only those are fetched. (Older versions of Worldkit have one **Download** button that fetches everything first.) Nothing is imported until you press its button. This repository carries a `manifest.json` that loads no code, because SillyTavern's installer needs one; it shows in the extension list and does nothing there.

**Getting it by hand:** press the green **Code** button on this page and choose **Download ZIP**, then unzip it anywhere (not inside SillyTavern's extensions folder). Import the files you want from there, as described below.

**For the repository's owner:** after adding or renaming a file, run `node tools/build-catalog.mjs` and commit `catalog.json` with the change. After changing a family tree in a world file, run `node tools/build-families.mjs <path to WorldKit>` first. A new folder under `art/`, `sounds/`, `sprites/` or `maps/` becomes a pack people can choose by itself. WorldKit itself carries no game art: it belongs here, and nothing here is ever required.

```
Worldkit-Content/
  worlds/        a world type (the rules of a fight)
  lorebooks/     a SillyTavern lorebook for the sample world
  characters/    character packs, each with combat sheets filled in
  items/         item databases for the Inventory tab (items and presets); import from the Content Kit under Item databases
  calendars/     holidays of a world for the calendar: download one, then Scene menu, Calendar, Birthdays and events, Import a file
  regex/         SillyTavern regex scripts that dress the bond, vitals and inventory blocks under replies, plus three looks (parchment, persona, tactical)
  sprites/       battle figures and effects: one folder is one pack to choose
    battle-effects/  every element, weapon hits, healing and guarding for the battle map (any world)
    spirit-effects/  beams, spells, barriers, sword cuts, petals and playing cards for the battle map (Bleach rules)
  maps/          battle map pictures: one folder is one pack; an optional ground.json says which tiles are what (none yet)
  combat-art/    cut-in pictures for fights: one folder is one pack (none yet)
  backdrops/     wide pictures behind missions and activities: one folder is one pack
  explore/       places seen from above to walk around in: one folder is one pack
  world-maps/    one overview picture of a whole world, with pins for its places (Explore, World)
    fire-emblem/     Garreg Mach: 39 places
    bleach/          Karakura Town, Soul Society and Hueco Mundo: 46 places
    attack-on-titan/ Paradis: 24 places
    black-clover/    the Clover Kingdom and its neighbours: 30 places
  loras/         (planned) picture styles: small .lora.json files with a link, because the files are too big for git
  animation/     (planned) movement data for making battle figures
  sounds/        sound packs: one folder with a map.json is one pack
  art/           optional Fire Emblem artwork: house banners
  narrator-cards/ an example narrator card (one card that voices a whole cast) with original names; import it in SillyTavern like any character card
  presets/       SillyTavern Chat Completion presets (a simple "Assistant" preset for use with the modules); import it from the Content Kit under Presets
  tools/         programs for your own computer: each folder with a tool.json is one, with a zip of it beside it. The loose files look after this repository
  workflows/     ComfyUI workflows for the Phone's pictures: selfie workflows and a general one
```

## 1. The sample world: Lantern Coast Skirmishes

A harbour-town world, made with the **Create a world type** editor (Combat tab, Settings, World types) and then exported. It shows what a custom world looks like: seven stats on 0 to 100, a Physical and a Spirit damage channel, three skills graded Novice to Master (Blades, Charms, Tactics), six abilities, a Health / Wind / Resolve set of pools, and a straight-line stat bonus.

| File | What it is |
| --- | --- |
| `worlds/lantern-coast.world.json` | the world type |
| `lorebooks/Lantern_Coast.lorebook.json` | a lorebook: one entry for the world and one for each of the five people, written in the "Attributes {...}" format the lore importer reads |
| `characters/lantern-coast.characters.json` | five invented people: Marlow Reed, Sable Quill, Tobias Fenn, Ilsa Thorne and Corvin Ashby |

**To use it**

1. Combat tab, Settings, World types: **Import a world type file**, and pick `lantern-coast.world.json`. Then choose *Lantern Coast Skirmishes* under **World type**.
2. In SillyTavern, open World Info and **Import World Info** with `Lantern_Coast.lorebook.json`.
3. Open the Worldkit menu, Characters: **Import characters** and pick `lantern-coast.characters.json`. Their combat sheets come with them. Link each to its lorebook entry by name if you want their profile text in the story.
4. Open Combat, pick two of them, and fight.

## 2. Franchise cast packs

Combat sheets for a cast from each of the built-in worlds. The rules themselves (Fire Emblem, Bleach, Black Clover) are already in WorldKit, so there is no world type to import: a pack brings the people.

| Characters | World file | World type | Who |
| --- | --- | --- | --- |
| `characters/fire-emblem-three-houses-academy.characters.json` | `worlds/fire-emblem-three-houses-academy_system.json` | Fire Emblem | 49 people on their official starting stats. Byleth is the protagonist |
| `characters/fire-emblem-three-houses-war.characters.json` | One for each route of the game: `worlds/fire-emblem-three-houses-war-crimson-flower_system.json`, `worlds/fire-emblem-three-houses-war-azure-moon_system.json`, `worlds/fire-emblem-three-houses-war-verdant-wind_system.json`, `worlds/fire-emblem-three-houses-war-silver-snow_system.json` | Fire Emblem | the same 49 on their official maximum stats, for after the timeskip. The route decides who stands on which side, who is dead and who leads |
| `characters/bleach-arrancar-arc.characters.json` | `worlds/bleach-arrancar-arc_system.json` | Bleach | 109 people as they stand in the Arrancar arc |
| `characters/bleach-lost-agent-arc.characters.json` | `worlds/bleach-lost-agent-arc_system.json` | Bleach | 83 people, with Xcution |
| `characters/bleach-blood-war-arc.characters.json` | `worlds/bleach-blood-war-arc_system.json` | Bleach | 111 people, with the Sternritter |
| `characters/black-clover.characters.json` | `worlds/black-clover_system.json` | Black Clover | 50 people with grimoires and magic |

Take one or the other:

- **A characters file** adds the people to the world you have open: Worldkit menu, Characters, **Import characters**. Then pick the matching world type in the Combat tab.
- **A world file** (Content Kit tab, **Import**, or Import JSON in the list of worlds) is a separate world (a System) with the same people, their family trees and circles (houses, squads, divisions and so on), and the right rules switched on. It leaves your other settings alone, and your open world is kept beside it.

Things to know:

- The family trees and circles are in the world files, and on their own in `families/` for people who have the characters already. They go into the world you have open, for all its chats. They hold spoilers. What characters hide from each other is marked as a secret, but you can read all of it.
- Every sheet has a MOV. There are no portraits and no lore, so add your own.
- **Fire Emblem** numbers come from Serenes Forest: [base stats](https://serenesforest.net/three-houses/characters/base-stats/), [maximum stats](https://serenesforest.net/three-houses/characters/maximum-stats/) and [skill levels](https://serenesforest.net/three-houses/characters/skill-levels/). The game has none for Rodrigue, Judith, Thales, Solon, Kronya and Cornelia: those six are estimates on the same scale. Classes, levels and skill ranks in the war pack are estimates too, and so are Sothis's skill ranks in both.
- The Academy pack is on a much lower scale than the war pack. Do not mix them in one fight. WorldKit's own enemy list has a half for each.
- **Bleach** and **Black Clover** have no official stats. Bleach sheets were set by rank and then tuned by thousands of test fights, so the higher rank usually wins, a close match can go either way, and no faction is hopeless. Change anything in the Combat tab roster.

## 3. Regex scripts

`regex/` holds every regex the extension uses to dress its blocks under a reply: the Bond Tracker's bars (positive and negative affection), the bond context saver, the Vitals bars (health, hunger and mood), the Inventory rows, the Internal States menus and Tidy scripts (each agenda field, Chekhov bullet and thought field on its own line), and `themes/` with three full looks (Cozy Parchment, Persona HUD, Tactical Glass Telemetry) for Bonds, Vitals, Inventory and Internal States. In SillyTavern open Extensions, Regex, press the import arrow and pick the files. `regex/README.md` says what each one matches.

## 4. Artwork (optional)

`art/fire-emblem/` has `banners/` (Ashen Wolves, Black Eagles, Blue Lions, Golden Deer, Knights of Seiros and a neutral one). They are presentation only: nothing depends on them, and a world that has none falls back to plain built-in icons. Weapon and crest pictures are not included: WorldKit shows its own built-in icons for those, or your own pictures from `data/<your user>/user/images/worldkit-art/fire-emblem/weapon-icons/` and `crests/`.

`art/activities/tea/` is the anime-style Tea Time picture set for the Activities module: `table.webp` (a garden tea table), `tabletop.webp` (a top-down empty tabletop to choose from), `teas/` (eight cups of tea: berry, citrus, flower, herb, spice, apple, black, leaf) and `snacks/` (ten snacks: shortcake, macarons, cookies, tart, scone, honeycake, sandwiches, cheese, pastry, skewer), each cut out so it can be hovered and picked. The Tea Time screen finds them in the installed Content Kit, or in `data/<your user>/user/images/worldkit-art/activities/tea/`, and falls back to plain icons when it finds neither. Generated with fal.ai (Nano Banana 2); generic items only, no characters.

**Installing the art:** copy the whole `art` folder into your SillyTavern data as `data/<your user>/user/images/worldkit-art/` (so the banners end up at `data/<your user>/user/images/worldkit-art/fire-emblem/banners/`). SillyTavern only serves `/user/images/` and `/user/files/` from a user's folder, so that exact place is what lets the extension show the pictures. If you use another folder, set its web path under Appearance, Faction colours and artwork. Turn "Use world artwork" off there to go back to built-in icons.

These images were AI generated for this project. They are fan art inspired by Fire Emblem, not files from the games.

## 5. ComfyUI workflows for the Phone (optional)

Two workflows for the Phone's picture settings, already set up with the placeholders the Phone fills in. They are for [ComfyUI](https://github.com/comfyanonymous/ComfyUI) and need the ComfyUI node pack **Pixaroma** and the model files named in the notes inside each workflow.

| File | What it is for | Placeholders |
| --- | --- | --- |
| `workflows/selfie-character-sheet.workflow.json` | A picture **of** the contact. An image-edit model (FLUX 3 Klein) takes their character sheet and your prompt and draws the selfie from it. | `%image%` (the character sheet), `%prompt%`, `%seed%` |
| `workflows/selfie-character-sheet-qwen21-fast.workflow.json` | The same job as the selfie workflow above, on **Qwen Image 2.1** with Viggle's 6-step turbo LoRA. About 8 seconds a picture on a fast card, so it is the one to use for quick selfies. Needs ComfyUI 0.37.0 or newer, `qwen_image_2.1_int8_convrot.safetensors` (in `models/diffusion_models/qwen`), `qwen3vl_8b_int8_convrot.safetensors` (`models/text_encoders`), `qwen_image_2.1_vae_bf16.safetensors` (`models/vae`) and the LoRA `Qwen-Image-2.1-viggle-turbo-v0.2.1-6step-lora-r128.safetensors` (`models/loras/qwen2.1`). Qwen Research License: non-commercial use only. Use one selfie workflow at a time. | `%image%` (the character sheet), `%prompt%`, `%seed%` |
| `workflows/selfie-character-sheet-uncensored-minimax-h3.workflow.json` | The same job as the selfie workflow above, on **MiniMax H3 Image**, for people who find the FLUX one too restrictive (in the author's use it would not make a swimsuit photo). Use one selfie workflow at a time. | `%image%` (the character sheet), `%prompt%`, `%seed%` |
| `workflows/general-text-to-image-moss.workflow.json` | Drawings, places and things, with no character in them. You give a short idea, a prompt helper (Qwen 3.5) writes the long prompt, and MOSS-Image draws it. | `%prompt%` (the idea), `%seed%`, `%width%`, `%height%` |

**To use them:** press **Import** beside one in WorldKit's Content menu. It is saved in your profile's workflow folder, `data/<your user>/user/workflows/`; then pick it from the drop-down in the Phone settings, under ComfyUI. By hand instead: in the Phone settings, under ComfyUI, press **Load a workflow file** for the slot you want (**Selfie workflow** or **Your own workflow**) and pick the file. It is kept in SillyTavern's own workflow folder, `data/<your user>/user/workflows/`, so you can pick it again from the drop-down, and your phone sees it too. Give each contact a character sheet in their Gallery page for the selfie workflow.

Things to know:

- Ask for a **selfie** when you want the character in the picture; anything else uses the general workflow.
- The model file names are the ones on the author's computer. The Phone corrects a name when the same file sits in a different folder on yours; a file you do not have still has to be downloaded.
- Any other workflow saved with **Save (API Format)** works too: the Phone finds the prompt, the picture and the seed and adds the placeholders itself.
- The MiniMax H3 selfie workflow needs **ComfyUI 0.45.0 or newer** (the node it uses, *MiniMax H3 Image Conditioning*, is not in older versions) and three model files: `minimax_h3_image_pruned_int8_convrot.safetensors` (about 19.5 GB, in `models/diffusion_models/h3`), `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` (about 14.6 GB, in `models/text_encoders`) and `minimax_h3_image_vae_fp16.safetensors` (about 1 GB, in `models/vae`). The model has its own licence, the MiniMax-H3-Image Community License; read it, as some countries need permission first. The node's name was restored from ComfyUI's source because the file was exported from a ComfyUI that did not have it yet, so open the workflow once after updating and check no node is red.
- That workflow's result size comes from its **Number Pick** node in megapixels (16 is the author's default, about 4096 pixels on a side; 4 and 8 are faster), not from the Phone's picture size. The Phone's **Selfie shape** setting still sets the shape.
- These are built on example workflows by Pixaroma and use their nodes and notes, so check their terms before sharing the files further.

## 6. Sounds (optional)

`sounds/common/` is a pack of 99 AI-generated sound effects (about 10 MB): ambience loops (rain, wind, fire, crowds and so on) and one-shot effects (doors, footsteps, blades, magic and so on). `map.json` names each sound and lists its file, volume, loop flag and fade; `sounds.source.json` holds the prompts used to make them; `audition.html` lets you listen to all of them in a browser. The Sound module reads the map; nothing else depends on it. The Content Kit lists the pack as a `sounds` item.

The audio was generated with ElevenLabs Sound Effects v3 under the author's own paid plan; see `sounds/common/LICENSE-SOUNDS.md` before reusing the files elsewhere.

`sounds/effects/` is a library of 200 one-shot sounds (300 files, about 15 MB) in categories: Animals, Bleach, Cloth, Combat and Impacts, Doors, Fire Emblem, Guns, Human, Kitchen, Phones and Shops, Resident Evil, Vehicles, Weather and Nature. When you press Import on it in the Content Kit you pick all of them or only some categories; they are added on top of your current sound map, and the story model is told the names you picked. More sounds cost more tokens per reply. See `sounds/effects/LICENSE-SOUNDS.md`.

## 7. Tools (optional)

`tools/expression-animator/` makes a character's expression pictures breathe, blink and, if you like, talk. It makes the moving portraits for WorldKit's Tea Time and Share a Meal screens, and animated sprites for SillyTavern's own expressions. Its portrait maker shows every face on a page with buttons, where you can mend what looks wrong. It runs on a computer with Python, not on a phone. In the Content Kit, open **Tools** and press **Download**, unzip it, and double-click `setup.bat` once. Its [README](tools/expression-animator/README.md) has the rest.

To add a tool, make a folder under `tools/` with a `README.md` and a `tool.json` (`{ "name": "...", "description": "..." }`), then run `node tools/build-catalog.mjs`. It packs the zip.

## Sharing your own

- **A world:** Combat, Settings, World types, **Export** on a custom world gives a `.json` file anyone can import with **Import a world type file**.
- **Characters:** the character export now includes combat sheets. Importing a file from somebody else adds the people next to yours; names already in use are renamed unless you choose otherwise.

## Battle effects

`sprites/battle-effects/` has a hit, a critical hit and something that flies for fire, thunder, ice, water, wind, earth, plant, light, dark and anti-magic, simpler ones for blood, poison, space and illusion, and plain weapon hits, healing, wards and releases. It also has what happens to giants and other bodies with a weak spot: the change, heavy blows, a hand that seizes, a bite, cuts, the weak spot opening and struck, and steam. It is original pixel art from the same script as below. The files are named `Battle Fire` and so on, so they never replace your own `fire.effect.webp`. The battle map's sounds come from `sounds/effects/` and `sounds/common/`.

## Adding maps, figures, combat art or sounds

WorldKit finds these by itself once somebody has the kit. There is nothing to switch on.

| Put it in | Named |
| --- | --- |
| `maps/<pack>/` | `Old Bridge.map.webp` (6 by 8 tiles, 540 by 720), `Old Bridge.scene.webp`, and `ground.json`: `{ "old_bridge": [eight rows of six] }`, `f` forest, `m` mountain, `w` water, `#` wall, `.` open |
| `sprites/<pack>/` | `Name.idle.webp`, `ready`, `attack`, `hurt`; `Name.effect.webp`, `shot`, `beam` |
| `combat-art/<pack>/` | `Name.What.webp`, as WorldKit names combat art |
| `backdrops/<pack>/` | `Name.back.webp`, a wide picture with no people in it |
| `explore/<pack>/` | square pictures seen from above, named after the place: `Fishing Pond.webp`. See below |
| `sounds/<pack>/` | audio files and a `map.json`; names such as `battle_fire` or `battle_victory` are used by the battle map |

To give an ability an effect that is here under another name, write it in `sprites/names.json` (`{ "My spell": "Battle Fire" }`) instead of copying the picture. `local/sprites/names.json` does the same for yourself.

Then run `node tools/build-catalog.mjs` and commit everything, `packs.json` included. Only add work you made or may share.

## World maps

`world-maps/` holds one overview picture per world, kept apart from `explore/` so a pack does not read it as a place: `fire-emblem-mountain-monastery-academy.webp` (Garreg Mach from above), `bleach-karakura-town.webp` (Karakura Town), `attack-on-titan-three-walls.webp` (the land inside the three walls) and `black-clover-kingdom.webp` (the Clover Kingdom and its neighbours). `bleach-three-worlds.webp` shows Karakura Town, Soul Society and Hueco Mundo together, and is the one a Bleach world gets first. `fire-emblem-fodlan.webp` (the continent of Fódlan) and `attack-on-titan-world.webp` (Marley, Paradis and the sea between) are the wider worlds: choose **Use here** in the Content Kit. `brindlemoor.webp` and `lantern-coast.webp` belong to the worlds of those names. `world-maps.json` says which rules each is for (`type`: `fe`, `bleach`, `bc` or `aot`) and where its places are: `pins` with a `name` and `x` and `y` in per cent. A pin finds the place of the same name; one without a room map works too. A pin with `"map": "Garreg Mach"` opens the map of that name from this list when it is tapped. `worlds` lists the worlds a map is only for.

## Explore maps

Make a folder in `explore/` for each world and put square pictures in it (1024 by 1024 is good). That is all: each picture becomes a place named after its file, and a name such as "Library" or "Fishing Pond" already offers what is done there. A folder whose name starts with `fire-emblem`, `bleach`, `black-clover` or `attack-on-titan` shows in every world with those rules, any other in all worlds.

`explore.json` in the folder is optional and says more: `{ "id": "garreg-mach", "name": "Garreg Mach", "type": "fe", "places": [ { "name": "Library", "picture": "library.webp", "about": "A quiet library.", "aliases": ["reading room"], "people": ["Linhardt"] } ] }`. Walls, doors, seats and things to do are easiest to draw in WorldKit (Activities, Explore, **Edit maps**); **Share** saves them as a file whose `set` holds the same places. `type` is `fe`, `bleach`, `bc` or `aot`.

## Your own maps, shared by every profile

Put battle map pictures in `local/maps/`, and optionally their ground in `local/maps/ground.json`, then run `node tools/build-local.mjs`. `local/sprites/`, `local/combat-art/` and `local/sounds/<pack>/` work the same way. Git ignores `local/`, so nothing in it is published. To share something later, move it from `local/maps/` to `maps/<pack>/`. Updating keeps it; removing the kit deletes it, so keep a copy.

## Spirit energy effects

`sprites/spirit-effects/` is original pixel art, drawn from formulas by `tools/draw-spirit-effects.py`. Nothing in it is taken or traced from a game. Run the script to draw it again (needs Python with numpy and Pillow).

A file is named after the ability it belongs to, then what it is: `NAME.shot.webp` flies to the target, `NAME.beam.webp` reaches from one to the other, `NAME.effect.webp` lands on somebody. To use one for your own ability, name it in `sprites/names.json` (see above).
