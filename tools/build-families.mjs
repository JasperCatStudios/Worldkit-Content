/**
 * Writes families/<name>.families.json from the family trees and circles in worlds/<name>_system.json, so both always say
 * the same. Needs a copy of the WorldKit extension:
 *
 *   node tools/build-families.mjs <path to WorldKit>
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
if (!process.argv[2]) throw new Error('Say where WorldKit is: node tools/build-families.mjs <path to WorldKit>');
const { normalizeWorld, worldToFile, kinNames } = await import(pathToFileURL(path.join(process.argv[2], 'src/cognition-kin-core.js')).href);
fs.mkdirSync(path.join(root, 'families'), { recursive: true });
for (const f of fs.readdirSync(path.join(root, 'worlds')).filter(n => n.endsWith('_system.json')).sort()) {
    const d = JSON.parse(fs.readFileSync(path.join(root, 'worlds', f), 'utf8'));
    const raw = Object.values(d.config.worldKin || {})[0];
    if (!raw) continue;
    const kin = normalizeWorld(raw);
    const file = { format: 'worldkit-families', version: 1, name: d.metadata.name, world: '', ...worldToFile(kin, kinNames(kin, d.world.characters).nameOf) };
    fs.writeFileSync(path.join(root, 'families', f.replace('_system.json', '.families.json')), `${JSON.stringify(file, null, 1)}\n`);
    console.log(f, file.parents.length + file.partners.length, 'links', file.circles.length, 'circles');
}
