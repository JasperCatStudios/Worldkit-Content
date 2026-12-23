# Worldkit regex scripts

Regex scripts that dress the blocks Worldkit's trackers write under each reply, and keep them out of old prompts. They are one file per script, in one folder per tracker, so you import only what you want. The quickest way is Worldkit's **Content Kit** tab, which lists them in groups with an **Import all** button per group; or import files by hand in SillyTavern (Extensions, Regex, the import arrow) and keep them enabled. Importing a script that is already there (same id) updates it instead of adding a copy.

Every script here is named `Worldkit - ...`. They are display-only (Markdown only, AI output) unless they are a context saver.

## The default look, by tracker

This is the look chosen by **Default - Freaky Frankenstein** in a tracker's Look menu: dark menu rows with a tinted bar and a coloured edge, collapsed until clicked, under a navy header with a blue rule. **Worldkit draws it itself, so nothing here has to be imported into SillyTavern's Regex menu.** If you have imported regexes of your own that style the block, theirs are used instead and the built-in look stays out of the way. The files below are the same scripts, for anyone who wants them in the Regex menu or wants to change them.

| Folder | Scripts | What they do |
| --- | --- | --- |
| `bonds/` | Bonds Frame, Bond Bars (Positive), Bond Bars (Negative), Bond Tracker Context Saver | The menu row, then bars for Affection, Trust, Respect and the optional Desire, red when affection is negative |
| `vitals/` | Vitals Frame, Vitals Bars, Vitals Context Saver | The menu row, then health, hunger, energy and mood bars |
| `inventory/` | Inventory Frame (Menu Gold), Inventory Person, Inventory Item, Inventory Context Saver | The panel, a header with money and item count per person, and a row per item |
| `internal-states/` | Frame, four section menus, Collapse Spacing, six Tidy scripts, Context Saver | The navy header, the collapsed menu rows (teal agendas, locations, factions and bonds; purple quests, Chekhov, thoughts and the GM notebook; orange world sim and physics; pink body scale), a tidy-up of the gaps between rows, and the Tidy scripts that put each line in its own row (see below) |
| `cognition/` | Cognition Frame, Closed, Opened, Groups, Standings, Row, Note, Standing Good, Standing Even, Standing Poor, Cognition Context Saver | The Cognition tracker under a reply: a purple card, a coloured line per group (green for loops closed that turn, gold for loops opened, teal for reputations and standings, blue for the rest), a row per thing kept, and for a reputation or a standing a pill with its word and a bar with a mark |

The lines they match, for reference:

    - <b>Kaito</b> → <b>Mira</b> | AFFECTION: +34 | TRUST: 20 | RESPECT: 15 | DESIRE: 40 | LEVEL: Friend
    - <b>Ana</b> | HEALTH: 55 | HUNGER: 20 | MOOD: Anxious | MOODLEVEL: 60 | ENERGY: 70 | NOTE: health -25
    - <b>Ana</b> | MONEY: 230 | UNIT: Gold | ITEMS: 2 | NOTE: +30 Gold, +Healing Potion
    - ITEM: Iron Sword | QTY: 1 | KIND: Weapon | NOTE: Chipped near the hilt
    <details><summary>COGNITION</summary>
    - COGGROUP: Closed this turn | KIND: closed | COUNT: 1
    - COGROW: Ichigo | called Orihime on speaker | REF: 0
    - COGNOTE: Seraphina asked Ichigo to call Orihime: kept | REF: 1
    - COGSTAND: Byleth with Blue Lions | MOOD: good | BAND: Liked | AT: 65 | Up a lot: pulled Dimitri out of the fire | REF: 2

The Cognition block is drawn by the extension, never written by the story model. `KIND` is one of closed, loop, memory, event, knowledge, views, moment, story, reputation, standing or now (where things stand). A `COGSTAND` is a reputation or a standing: `MOOD` is good, even or poor, and `AT` is its place on the bar, 0 to 100 with neutral at 50. A row with no one in front is a `COGNOTE`. `REF` is the row's number; the Row and Note scripts leave an empty `<span class="snpc-cog-undo" data-cog-ref="...">` where the extension puts that row's undo button, so a script of your own keeps the undo buttons if it keeps that span. The extension draws the Cognition block under the reply and never puts it in the message text, so its context saver only matters if a Cognition block ends up in a message's text some other way. The Cognition tracker and its Look choice are on the extension's cognition branch for now.

`DESIRE` is optional and its bar hides when it is missing. `MONEY` is `--` when money tracking is off. A vital that is switched off shows `--` and an empty bar.

The `Worldkit - Menu Gold (Inventory)` frame is the owner's own script. The older `Worldkit - Inventory Owner` script (a `CARRY` and `GOLD` header) no longer matches the Inventory block; `Inventory Person` replaces it, so delete the old one.

## Tidy lines (Internal States)

The six `Worldkit - Internal States Tidy ...` scripts put every NPC agenda field (Agenda, Aware, Fibs, Circle, Goal, Plan) on its own line with the step count kept beside its agenda, every Chekhov bullet on its own line, every Body/Mood, Thought and Stance Lock field on its own line, and split entries a model ran together. They are the same rules as the **Tidy Lines** switch in Trackers, Internal States (`src/internal-states-format.js` in the extension), so the two cannot drift apart.

You only need them when Internal States writes its block **inside the reply** (In The Reply mode), because SillyTavern's regexes draw that block. When it writes after the reply, Worldkit tidies the block itself with Tidy Lines and nothing has to be imported. Each rule leaves an already tidy block unchanged, so running the scripts and Tidy Lines together does no harm. They only change what is shown; the message text is left as written. Each look in `themes/` has its own copy (for example `Worldkit - Internal States Persona Tidy Thoughts`), so import the set that matches the look you use.

## Context savers

A context saver removes a block from older messages in the prompt that goes to the story model (prompt only, depth 2 and older), so the block does not cost tokens every turn. There is one for each tracker: Bonds, Vitals, Inventory, Internal States and Cognition. They are adapted, with permission, from the context saver of the Freaky Frankenstein preset, and each does the same job for its own tracker. The Internal States one is the same script as that preset's, so you only need one of them; Advanced in Worldkit lists ours.

They only matter when that tracker's block is written **inside the reply** (Bonds set to "With the reply", Internal States set to write in the reply, or a preset that asks for the block). When a tracker writes its block after the reply, the block is kept on the message's metadata and never in its text, so it never reaches the prompt and its saver does nothing. They are harmless to leave on.

The Freaky Frankenstein menu scripts (`FF5 UI - ...`) are that preset's own and are not in this repository. The `internal-states/` scripts here are Worldkit's own menus, drawn to look similar, and need no FF5 script.

## Your own look (Custom)

The Look menu has **Custom (my own regexes)** for people who write their own. It runs only the scripts in SillyTavern's Regex menu whose name starts with `Custom - ` (the prefix can be changed in the Look menu), **even if they are switched off there**. Keep them switched off and they cannot touch the Default look or your chats, while Worldkit still draws them. With Custom picked, SillyTavern's other regexes (the Freaky Frankenstein set) and the built-in default stay out of the way, so it is only yours. Every `Custom - ` script runs on every tracker's block, in list order, so write each find regex to match only the block you mean (the line formats are above). Picking Custom picks it for Internal States, Bonds, Vitals, Inventory and Cognition together; pick Default again to go back, nothing is lost.

## Looks (`themes/`)

Three complete looks for the Bond, Vitals, Inventory and Cognition blocks, and for Internal States: **Cozy Parchment**, **Persona HUD** and **Tactical Glass Telemetry**. Each has its own folder:

- `themes/<look>/Worldkit-<Tracker>-<Look>-*.json` regex scripts. Import every file in the look's folder and keep them enabled. Each tracker has a *Frame* script that turns the block's `<details>` into the card, and line scripts that turn each line into a row (Bonds has a Positive and a Negative one; Inventory has Person and Item; Cognition has Closed, Opened and Groups for the group lines and Row and Note for the rows; Internal States has the six Tidy scripts described above). Use one look at a time, and do not run it together with the default scripts above.
- `themes/<look>/Worldkit-Internal-States-<look>-template.html` the Internal States template for that look. It is inline-styled HTML, so it needs no regex: paste it over the template part of the Internal States instructions (Prompts, Tracker prompts). Every entry (each NPC under Agendas, Locations and Internal Thoughts, each character under Body Scale) is its own line ending in `<br>`, repeating the example line once per entry.

You do not have to import anything to use these: in the extension, the **Look** choice at the top of the Internal States, Bonds, Vitals and Inventory menus, and in Cognition's Reading the story box, applies the same looks itself, and picking one picks it for all of them so they match. The files are for people who prefer regexes, or use the blocks outside the extension. They are generated from the extension's own definitions (`tools/export-theme-regexes.mjs` in the extension), so the two cannot drift apart.

The looks use the Anton, Crimson Pro, Inter and JetBrains Mono fonts from Google Fonts and fall back to system fonts without them. The Bonds looks keep Worldkit's own bond lines (Affection, Trust, Respect, Desire, Level); only the visual style was taken from the mock-ups.
