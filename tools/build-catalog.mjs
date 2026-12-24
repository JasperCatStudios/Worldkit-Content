/**
 * Writes catalog.json: the list of everything importable in this repository, which the Worldkit extension's Content Kit
 * screen reads after it has fetched the repository with git.
 *
 *   node tools/build-catalog.mjs
 *
 * Run it after adding or renaming a file, then commit catalog.json with the change. Art is listed for information only.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { readPacks } from './packs.mjs';
import { zipFolder } from './zip.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const items = [];
const read = (rel) => fs.readFileSync(path.join(root, rel), 'utf8');
const json = (rel) => JSON.parse(read(rel));
const list = (dir, test) => (fs.existsSync(path.join(root, dir)) ? fs.readdirSync(path.join(root, dir)).filter(test).sort() : []);
const titleCase = (s) => s.replace(/[-_.]+/g, ' ').replace(/\b\w/g, c => c.toUpperCase()).trim();

// Worlds
for (const f of list('worlds', n => n.endsWith('.world.json'))) {
    let name = titleCase(f.replace('.world.json', ''));
    let description = '';
    try {
        const data = json(`worlds/${f}`);
        const first = Array.isArray(data.types) ? data.types[0] : (data.type || data);
        if (first?.name) name = first.name;
        if (first?.description) description = String(first.description);
    } catch { /* keep the file name */ }
    items.push({ type: 'world', name, file: `worlds/${f}`, description: description || 'A world type: the rules of a fight.' });
}

// Whole worlds: people, and the rules switched on (a System)
for (const f of list('worlds', n => n.endsWith('_system.json'))) {
    const d = json(`worlds/${f}`);
    if (!d.config || !d.metadata?.name) throw new Error(`worlds/${f} is not a world file.`);
    const n = (d.world?.characters || []).length;
    items.push({ type: 'system', name: String(d.metadata.name), file: `worlds/${f}`, description: String(d.metadata.description || `A whole world with ${n} characters.`) });
}

// Character packs
for (const f of list('characters', n => n.endsWith('.characters.json'))) {
    let count = 0;
    try { count = json(`characters/${f}`).characters.length; } catch { /* unreadable */ }
    items.push({ type: 'characters', name: titleCase(f.replace('.characters.json', '')), file: `characters/${f}`, description: count ? `${count} characters with combat sheets filled in. No portraits or lore.` : '' });
}

// Family trees and circles on their own, for people who have the characters already
for (const f of list('families', n => n.endsWith('.families.json'))) {
    const d = json(`families/${f}`);
    if (d.format !== 'worldkit-families') throw new Error(`families/${f} is not a families file.`);
    items.push({ type: 'families', name: String(d.name || titleCase(f.replace('.families.json', ''))), file: `families/${f}`, description: `${d.parents.length + d.partners.length} family links and ${d.circles.length} circles. Import the characters first. Holds spoilers.` });
}

// Lorebooks
for (const f of list('lorebooks', n => n.endsWith('.json'))) {
    items.push({ type: 'lorebook', name: titleCase(f.replace(/\.lorebook\.json$|\.json$/g, '')), file: `lorebooks/${f}`, description: 'A SillyTavern lorebook (World Info).' });
}

// Item databases (items and presets for the Inventory's Item Database)
for (const f of list('items', n => n.endsWith('.items.json'))) {
    let name = titleCase(f.replace('.items.json', ''));
    let description = 'Items and presets for the Item Database.';
    try {
        const d = json(`items/${f}`);
        if (d.name) name = String(d.name);
        description = `${(d.items || []).length} items and ${(d.presets || []).length} presets for the Item Database.`;
    } catch { /* keep the file name */ }
    items.push({ type: 'items', name, file: `items/${f}`, description });
}

// Scene maps (places, aliases and which background each uses, for the Scene module)
for (const f of list('scenes', n => n.endsWith('.locations.json'))) {
    let name = titleCase(f.replace('.locations.json', ''));
    let description = 'A map of places for the Scene module.';
    try {
        const d = json(`scenes/${f}`);
        const places = Array.isArray(d) ? d : (d.locations || d.places || d.entries || []);
        if (d.name) name = String(d.name);
        description = `${places.length} places with their aliases and backgrounds.`;
    } catch { /* keep the file name */ }
    items.push({ type: 'scenes', name, file: `scenes/${f}`, description });
}

// Sound packs (a map.json beside its audio files, for the Sound module)
for (const dir of list('sounds', n => fs.statSync(path.join(root, 'sounds', n)).isDirectory())) {
    const mapFile = `sounds/${dir}/map.json`;
    if (!fs.existsSync(path.join(root, mapFile))) continue;
    let name = titleCase(dir);
    let description = 'A sound map and its audio files.';
    try {
        const d = json(mapFile);
        if (d.name) name = String(d.name);
        const sounds = Object.values(d.sounds || {});
        description = `${sounds.length} sounds (${sounds.filter(s => s.loop).length} loops), with a map for the Sound module. Optional.`;
    } catch { /* keep the folder name */ }
    items.push({ type: 'sounds', name, file: mapFile, description });
}

// Regex scripts
const regexItem = (rel, group) => {
    let names = [];
    try { const d = json(rel); names = (Array.isArray(d) ? d : [d]).map(s => s.scriptName).filter(Boolean); } catch { /* unreadable */ }
    items.push({
        type: 'regex',
        name: names.length === 1 ? names[0] : titleCase(path.basename(rel, '.json')),
        file: rel,
        group,
        description: names.length > 1 ? `${names.length} scripts: ${names.join(', ')}` : '',
    });
};
// the default look: one folder per tracker, one file per script
const TRACKERS = { bonds: 'Bonds', vitals: 'Vitals', inventory: 'Inventory', 'internal-states': 'Internal States', cognition: 'Cognition' };
for (const [dir, label] of Object.entries(TRACKERS)) {
    for (const f of list(`regex/${dir}`, n => n.endsWith('.json'))) regexItem(`regex/${dir}/${f}`, `${label} (default look)`);
}
const LOOKS = { parchment: 'Cozy Parchment look', persona: 'Persona HUD look', tactical: 'Tactical Glass Telemetry look' };
for (const [dir, group] of Object.entries(LOOKS)) {
    for (const f of list(`regex/themes/${dir}`, n => n.endsWith('.json'))) regexItem(`regex/themes/${dir}/${f}`, group);
}

// Presets (SillyTavern Chat Completion presets, imported into the user's preset list)
for (const f of list('presets', n => n.endsWith('.preset.json'))) {
    let description = 'A Chat Completion preset.';
    try { const d = json(`presets/${f}`); description = `A Chat Completion preset with ${(d.prompts || []).length} prompt slots. Import it, then pick it under Chat Completion presets.`; } catch { /* unreadable */ }
    items.push({ type: 'preset', name: titleCase(f.replace('.preset.json', '')), file: `presets/${f}`, description });
}

// Workflows
for (const f of list('workflows', n => n.endsWith('.json'))) {
    items.push({ type: 'workflow', name: titleCase(f.replace('.workflow.json', '')), file: `workflows/${f}`, description: 'A ComfyUI workflow for the Phone. Import saves it in your profile\'s workflows folder (user/workflows).' });
}

// LoRAs are too big for a git repository. loras/<name>.lora.json says what one is and where it can be downloaded:
// { "name": "...", "description": "...", "link": "https://..." }
for (const f of list('loras', n => n.endsWith('.lora.json'))) {
    const d = json(`loras/${f}`);
    if (!/^https:\/\//.test(String(d.link || ''))) throw new Error(`loras/${f} needs a "link" that starts with https://`);
    items.push({ type: 'lora', name: String(d.name || titleCase(f.replace('.lora.json', ''))), file: `loras/${f}`, link: d.link, description: String(d.description || '') });
}

// Animation data: files for making figures outside SillyTavern
for (const f of list('animation', n => /\.(json|zip)$/i.test(n))) {
    items.push({ type: 'animation', name: titleCase(f.replace(/\.(json|zip)$/i, '')), file: `animation/${f}`, description: 'Movement data for making battle figures.' });
}

// Tools: programs people run on their own computer. A folder under tools/ with a tool.json is one; it is packed into a zip beside
// it, because a browser downloads one file. The loose files in tools/ look after this repository and are not listed.
for (const dir of list('tools', n => fs.existsSync(path.join(root, 'tools', n, 'tool.json')))) {
    const d = json(`tools/${dir}/tool.json`);
    if (!d.name || !d.description) throw new Error(`tools/${dir}/tool.json needs a name and a description.`);
    const zip = `tools/${dir}.zip`;
    fs.writeFileSync(path.join(root, zip), zipFolder(path.join(root, 'tools', dir), dir, rel => rel !== 'tool.json' && !/(^|\/)(__pycache__|models)\//.test(rel)));
    items.push({ type: 'tool', name: String(d.name), file: zip, guide: `tools/${dir}/README.md`, description: String(d.description) });
}

// What a pack of Explore maps is called and holds. The pictures themselves are found like those of every other pack.
for (const dir of list('explore', n => fs.existsSync(path.join(root, 'explore', n, 'explore.json')))) {
    const d = json(`explore/${dir}/explore.json`);
    items.push({ type: 'explore', name: `${titleCase(dir)}: ${d.name}`, file: `explore/${dir}/explore.json`, description: `${(d.places || []).length} places seen from above to walk around in.` });
}

// Folders under art/, sprites/, maps/, explore/ and combat-art/ are not listed here: the Content Kit finds them by itself. The one entry below is
// for versions of Worldkit that do not.
if (fs.existsSync(path.join(root, 'art', 'fire-emblem'))) {
    items.push({ type: 'art', name: 'Fire Emblem artwork', file: 'art/fire-emblem/banners/neutral.png', description: 'House banners. Used straight from the download.' });
}

// packs.json: what WorldKit uses by itself from a kit that was downloaded whole (maps, figures, effects, combat art, sounds).
fs.writeFileSync(path.join(root, 'packs.json'), `${JSON.stringify(readPacks(root), null, 1)}\n`);

// Sizes, in bytes, so the extension can show what a download weighs before anyone presses it. An item is its file;
// artwork is its whole folder; a sound pack (when there is one) is the sum of its map and every audio file.
const dirSize = (dir) => {
    let total = 0;
    if (!fs.existsSync(dir)) return 0;
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
        const full = path.join(dir, entry.name);
        total += entry.isDirectory() ? dirSize(full) : fs.statSync(full).size;
    }
    return total;
};
for (const it of items) {
    const file = path.join(root, it.file);
    if (it.type === 'art') it.size = dirSize(path.join(root, 'art', 'fire-emblem'));
    else if (it.type === 'sounds' || it.type === 'explore') it.size = dirSize(path.dirname(file));
    else if (fs.existsSync(file)) it.size = fs.statSync(file).size;
}

fs.writeFileSync(path.join(root, 'catalog.json'), `${JSON.stringify({ format: 'worldkit-content', version: 1, items }, null, 2)}\n`);
console.log(`catalog.json: ${items.length} items`);
