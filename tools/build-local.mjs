/**
 * Lists the battle maps you keep in this folder for yourself, so that every SillyTavern profile can use one copy.
 *
 *   node tools/build-local.mjs
 *
 * Put NAME.map.webp (6 tiles wide, 8 tall), NAME.scene.webp and any.scene.webp in local/maps/, and if you like the ground
 * under them in local/ground.json ({ "map-name": eight rows }). Run this again after adding or renaming one. Git ignores
 * the whole local/ folder: nothing in it is ever published.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const local = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'local');
const folder = path.join(local, 'maps');
fs.mkdirSync(folder, { recursive: true });
const maps = fs.readdirSync(folder).filter(f => /\.(map|scene)(\.\d+)?\.(webp|png|jpe?g|gif|avif)$/i.test(f)).sort();
const groundFile = path.join(local, 'ground.json');
const ground = fs.existsSync(groundFile) ? JSON.parse(fs.readFileSync(groundFile, 'utf8')) : {};
fs.writeFileSync(path.join(local, 'index.json'), `${JSON.stringify({ maps, ground })}\n`);
console.log(`local/index.json: ${maps.length} pictures, ground for ${Object.keys(ground).length} maps`);
