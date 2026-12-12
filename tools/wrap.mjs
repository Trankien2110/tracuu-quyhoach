// Bọc một tệp thành JSON {e|b, gz}: node wrap.mjs IN OUT [gz]; khóa từ QH_KEYFILE nếu có
import fs from 'fs'; import zlib from 'zlib'; import { encode as b122 } from './b122.mjs';
const { subtle } = globalThis.crypto;
const [, , inF, outF, gz] = process.argv;
let plain = fs.readFileSync(inF); if (gz) plain = zlib.gzipSync(plain, { level: 9 });
let fl = 'b';
if (process.env.QH_KEYFILE) {
  const key = await subtle.importKey('raw', Buffer.from(fs.readFileSync(process.env.QH_KEYFILE, 'utf8').trim(), 'base64'), 'AES-GCM', false, ['encrypt']);
  const iv = globalThis.crypto.getRandomValues(new Uint8Array(12)); const ct = new Uint8Array(await subtle.encrypt({ name: 'AES-GCM', iv }, key, plain));
  plain = Buffer.concat([Buffer.from(iv), Buffer.from(ct)]); fl = 'e';
}
// tệp .txt: dòng đầu "QH1 <cờ>", sau là nhị phân mã base-122
fs.writeFileSync(outF, Buffer.concat([Buffer.from('QH1 ' + fl + (gz ? 'z' : '') + '\n'), Buffer.from(b122(plain))]));
console.log(outF.split('/').slice(-2).join('/'), (fs.statSync(outF).size / 1e3).toFixed(0) + ' KB');
