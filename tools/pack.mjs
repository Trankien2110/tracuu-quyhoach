// Đóng gói ô (vector hoặc ảnh) thành gói JSON theo vùng; khóa AES-GCM nếu có khóa.
// node pack.mjs IN.bin OUTDIR [LIMIT_MB] ; khóa lấy từ QH_KEYFILE (khóa thô base64) nếu có
import fs from 'fs'; import { encode as b122 } from './b122.mjs';
const { subtle } = globalThis.crypto; const getRandomValues = a => globalThis.crypto.getRandomValues(a);
const [, , inF, outDir, limS] = process.argv; const LIMIT = (+limS || 1.5) * 1e6;
const key = process.env.QH_KEYFILE ? await subtle.importKey('raw', Buffer.from(fs.readFileSync(process.env.QH_KEYFILE, 'utf8').trim(), 'base64'), 'AES-GCM', false, ['encrypt']) : null;
const buf = fs.readFileSync(inF); const T = []; let o = 0;
while (o < buf.length) { const z = buf.readUInt8(o), x = buf.readUInt32LE(o + 1), y = buf.readUInt32LE(o + 5), n = buf.readUInt32LE(o + 9); T.push({ z, x, y, d: buf.subarray(o + 13, o + 13 + n) }); o += 13 + n; }
const byZ = {}; for (const t of T) (byZ[t.z] = byZ[t.z] || []).push(t);
const zs = Object.keys(byZ).map(Number).sort((a, b) => a - b);
const groupMax = (tiles, p) => { const m = new Map(); for (const t of tiles) { const k = (t.x >> (t.z - p)) + '_' + (t.y >> (t.z - p)); m.set(k, (m.get(k) || 0) + t.d.length); } return Math.max(...m.values()); };
// chọn mức cha cho từng zoom, rồi gộp các zoom liền nhau cùng mức cha nếu gói vẫn nhỏ
const pz = {}; let band = null;
for (const z of zs) {
  let p = Math.min(z, 7); while (p < z && groupMax(byZ[z], p) > LIMIT) p++;
  if (band && band.p === p && groupMax([...band.tiles, ...byZ[z]], p) <= LIMIT) { band.tiles.push(...byZ[z]); band.zs.push(z); }
  else { band = { p, tag: 'z' + z, tiles: [...byZ[z]], zs: [z] }; }
  pz[z] = [p, band.tag];
}
const packs = new Map();
for (const t of T) { const [p, tag] = pz[t.z], k = tag + '_' + (t.x >> (t.z - p)) + '_' + (t.y >> (t.z - p)); if (!packs.has(k)) packs.set(k, []); packs.get(k).push(t); }
fs.mkdirSync(outDir, { recursive: true }); for (const f of fs.readdirSync(outDir)) fs.unlinkSync(outDir + '/' + f);
let tot = 0, mx = 0;
for (const [k, ts] of packs) {
  const head = Buffer.alloc(8 + ts.length * 16); head.write('QHP1', 0); head.writeUInt32LE(ts.length, 4);
  ts.forEach((t, i) => { head.writeUInt32LE(t.z, 8 + i * 16); head.writeUInt32LE(t.x, 12 + i * 16); head.writeUInt32LE(t.y, 16 + i * 16); head.writeUInt32LE(t.d.length, 20 + i * 16); });
  let plain = Buffer.concat([head, ...ts.map(t => t.d)]), body = plain, fl = 'b';
  if (key) { const iv = getRandomValues(new Uint8Array(12)); const ct = new Uint8Array(await subtle.encrypt({ name: 'AES-GCM', iv }, key, plain)); body = Buffer.concat([Buffer.from(iv), Buffer.from(ct)]); fl = 'e'; }
  const json = Buffer.concat([Buffer.from('QH1 ' + fl + '\n'), Buffer.from(b122(body))]);
  fs.writeFileSync(`${outDir}/${k}.txt`, json); tot += json.length; mx = Math.max(mx, json.length);
}
const info = { pz, packs: [...packs.keys()].sort(), z0: zs[0], z1: zs.at(-1) };
fs.writeFileSync(outDir + '.index.json', JSON.stringify(info));
console.log(inF.split('/').pop(), 'packs', packs.size, 'MB', (tot / 1e6).toFixed(1), 'max MB', (mx / 1e6).toFixed(2), 'pz', JSON.stringify(pz));
