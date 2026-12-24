/** Lists the packs under a folder, for WorldKit: a browser cannot list a folder by itself. Used by the two build tools. */
import fs from 'node:fs';
import path from 'node:path';

const PICTURE = /\.(webp|png|jpe?g|gif|avif)$/i;

/**
 * @param {string} root the folder that holds sprites/, maps/, combat-art/, backdrops/, explore/ and sounds/
 * @param {string} before what goes before each path, seen from the kit's own folder ('' or 'local/')
 * A pack is a folder in one of those. Pictures that lie loose in one are a pack too.
 */
export function readPacks(root, before = '') {
    const names = (dir) => (fs.existsSync(dir) ? fs.readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name)) : []);
    const out = { format: 'worldkit-packs', version: 1 };
    for (const kind of ['sprites', 'maps', 'combat-art', 'backdrops', 'explore']) {
        const folders = ['', ...names(path.join(root, kind)).filter(e => e.isDirectory()).map(e => `/${e.name}`)];
        out[kind] = [];
        for (const f of folders) {
            const dir = path.join(root, kind + f);
            const files = names(dir).filter(e => e.isFile() && PICTURE.test(e.name)).map(e => e.name);
            if (!files.length) continue;
            const ground = path.join(dir, 'ground.json');
            // explore/<pack>/explore.json says what is in the places. Without one, every picture is still a place.
            const set = path.join(dir, 'explore.json');
            out[kind].push({ path: `${before}${kind}${f}`, files, ...(kind === 'maps' && fs.existsSync(ground) ? { ground: JSON.parse(fs.readFileSync(ground, 'utf8')) } : {}), ...(kind === 'explore' && fs.existsSync(set) ? { set: JSON.parse(fs.readFileSync(set, 'utf8')) } : {}) });
        }
    }
    // sprites/names.json: { "My spell": "Battle Fire" } gives an ability the effect of another name, without a second file.
    const same = path.join(root, 'sprites', 'names.json');
    if (fs.existsSync(same)) out.names = JSON.parse(fs.readFileSync(same, 'utf8'));
    out.sounds = names(path.join(root, 'sounds')).filter(e => e.isDirectory() && fs.existsSync(path.join(root, 'sounds', e.name, 'map.json'))).map(e => `${before}sounds/${e.name}`);
    return out;
}
