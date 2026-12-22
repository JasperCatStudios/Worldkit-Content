/**
 * Lists the pictures and sounds you keep in this folder for yourself, so that every SillyTavern profile can use one copy.
 *
 *   node tools/build-local.mjs
 *
 * local/ is arranged like the kit itself: local/maps/, local/sprites/, local/combat-art/, and local/sounds/NAME/map.json.
 * Run this again after adding or renaming something. Git ignores the whole local/ folder: nothing in it is ever published.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { readPacks } from './packs.mjs';

const local = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'local');
fs.mkdirSync(path.join(local, 'maps'), { recursive: true });
const packs = readPacks(local, 'local/');
fs.writeFileSync(path.join(local, 'packs.json'), `${JSON.stringify(packs)}\n`);
const count = (kind) => packs[kind].reduce((n, p) => n + p.files.length, 0);
console.log(`local/packs.json: ${count('maps')} map pictures, ${count('sprites')} figures and effects, ${count('combat-art')} combat art, ${packs.sounds.length} sound packs`);
