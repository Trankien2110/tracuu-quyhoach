// Cắt ô vector QHTT T4: ô đất (fills) z7–16, nét chia theo mức zoom bắt đầu hiển thị.
// node --max-old-space-size=6000 tile.js out tiles.bin
const fs = require('fs'), zlib = require('zlib');
const geojsonvt = require('geojson-vt'), vtpbf = require('vt-pbf');
const [, , dir, outFile] = process.argv;
const meta = JSON.parse(fs.readFileSync(dir + '/meta.json', 'utf8'));
const L = meta.layers;
const fills = JSON.parse(fs.readFileSync(dir + '/fills.geojson', 'utf8'));
const lines = JSON.parse(fs.readFileSync(dir + '/lines.geojson', 'utf8'));
const MAXZ = +(process.env.MAXZ || 16), MINZ = 7;

// điểm của mỗi lớp nét, để chọn mức zoom bắt đầu
const pts = new Map();
for (const f of lines.features) pts.set(f.properties.l, (pts.get(f.properties.l) || 0) + f.geometry.coordinates.length);
function lineMinZ(l) {
  const k = L[l].k;
  if (k === 'kh') return 14;
  if (k === 'dat') return 14;
  return (pts.get(l) || 0) <= 6000 ? 10 : 12;
}
const groups = { 10: [], 12: [], 14: [] };
for (const f of lines.features) { const mz = lineMinZ(f.properties.l); if (process.env.NODAT && mz === 13) continue; groups[mz].push(f); }
for (const k in groups) console.log('lines from z' + k, groups[k].length);

const opt = { maxZoom: MAXZ, indexMaxZoom: 4, indexMaxPoints: 100000, tolerance: 2, extent: 4096, buffer: 48 };
const IDX = [{ name: 'fills', min: MINZ, idx: geojsonvt(fills, opt) }];
for (const k in groups) IDX.push({ name: 'lines', min: +k, idx: geojsonvt({ type: 'FeatureCollection', features: groups[k] }, opt) });
console.log('indexed');

const out = fs.openSync(outFile, 'w');
let n = 0, bytes = 0; const perZ = {};
const toID = (z, x, y) => (((1 << z) * y + x) * 32) + z;
function walk(z, x, y) {
  const layers = {}; let any = false;
  for (const it of IDX) {
    const t = it.idx.getTile(z, x, y);
    if (!t) continue;
    any = true; if (!t.features.length) continue;
    if (z < it.min) continue;
    if (layers[it.name]) layers[it.name].features.push(...t.features); else layers[it.name] = { features: t.features.slice() };
  }
  if (!any) return;
  if (z >= MINZ && Object.keys(layers).length) {
    const buf = Buffer.from(vtpbf.fromGeojsonVt(layers, { version: 2, extent: 4096 }));
    const gz = zlib.gzipSync(buf, { level: 9 });
    const h = Buffer.alloc(13); h.writeUInt8(z, 0); h.writeUInt32LE(x, 1); h.writeUInt32LE(y, 5); h.writeUInt32LE(gz.length, 9);
    fs.writeSync(out, h); fs.writeSync(out, gz);
    n++; bytes += gz.length; perZ[z] = perZ[z] || [0, 0, 0]; perZ[z][0]++; perZ[z][1] += gz.length; perZ[z][2] = Math.max(perZ[z][2], gz.length);
  }
  if (z < MAXZ) for (let dy = 0; dy < 2; dy++) for (let dx = 0; dx < 2; dx++) walk(z + 1, x * 2 + dx, y * 2 + dy);
  for (const it of IDX) delete it.idx.tiles[toID(z, x, y)];
}
walk(0, 0, 0);
fs.closeSync(out);
console.log('tiles', n, 'MB', (bytes / 1e6).toFixed(1));
for (const z in perZ) console.log('z' + z, 'n=' + perZ[z][0], 'MB=' + (perZ[z][1] / 1e6).toFixed(2), 'max KB=' + (perZ[z][2] / 1e3).toFixed(0));
