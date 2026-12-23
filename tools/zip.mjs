/**
 * Packs a folder into a zip file, for the tools people download from the Content Kit. The same files always give the same
 * bytes, so building the catalog again changes nothing in git.
 */
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';

/** @param {string} dir the folder @param {string} top the folder's name inside the zip @param {(rel: string) => boolean} take */
export function zipFolder(dir, top, take = () => true) {
    const files = [];
    const walk = (at) => {
        for (const e of fs.readdirSync(path.join(dir, at), { withFileTypes: true }).sort((a, b) => (a.name < b.name ? -1 : 1))) {
            const rel = at ? `${at}/${e.name}` : e.name;
            if (e.isDirectory()) walk(rel);
            else if (take(rel)) files.push(rel);
        }
    };
    walk('');
    const parts = [], index = [];
    let at = 0;
    for (const rel of files) {
        let data = fs.readFileSync(path.join(dir, rel));
        // Line ends as Windows wants them for .bat and as everything else wants them for the rest, whatever git left here.
        if (/\.(bat|py|md|json|txt)$/i.test(rel)) data = Buffer.from(data.toString('utf8').replace(/\r\n/g, '\n').replace(/\n/g, /\.bat$/i.test(rel) ? '\r\n' : '\n'));
        const name = Buffer.from(`${top}/${rel}`);
        const head = Buffer.alloc(26);
        head.writeUInt16LE(20, 0); head.writeUInt16LE(0x800, 2);            // version, names in UTF-8, stored as they are
        head.writeUInt16LE(0x21, 8);                                        // 1 January 1980
        head.writeUInt32LE(zlib.crc32(data), 10); head.writeUInt32LE(data.length, 14); head.writeUInt32LE(data.length, 18);
        head.writeUInt16LE(name.length, 22);
        parts.push(Buffer.from('PK\x03\x04', 'latin1'), head, name, data);
        const tail = Buffer.alloc(14);
        tail.writeUInt32LE(at, 10);
        index.push(Buffer.from('PK\x01\x02\x14\x00', 'latin1'), head, tail, name);
        at += 4 + head.length + name.length + data.length;
    }
    const list = Buffer.concat(index);
    const end = Buffer.alloc(22);
    end.write('PK\x05\x06', 0, 'latin1');
    end.writeUInt16LE(files.length, 8); end.writeUInt16LE(files.length, 10);
    end.writeUInt32LE(list.length, 12); end.writeUInt32LE(at, 16);
    return Buffer.concat([...parts, list, end]);
}
