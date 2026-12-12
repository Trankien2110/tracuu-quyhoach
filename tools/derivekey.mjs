// Suy khóa từ mật khẩu (biến QH_PW) theo tham số trong data/layers.json; ghi khóa thô ra tệp (xóa sau khi dùng).
// node derivekey.mjs ../data/layers.json OUTFILE
import fs from 'fs';
const { subtle } = globalThis.crypto;
const cat = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), k = cat.kdf;
if (!process.env.QH_PW) { console.error('Cần đặt biến QH_PW (mật khẩu).'); process.exit(1); }
const base = await subtle.importKey('raw', new TextEncoder().encode(process.env.QH_PW.trim()), 'PBKDF2', false, ['deriveKey']);
const key = await subtle.deriveKey({ name: 'PBKDF2', salt: Buffer.from(k.salt, 'base64'), iterations: k.iter, hash: 'SHA-256' }, base, { name: 'AES-GCM', length: 256 }, true, ['encrypt', 'decrypt']);
const c = Buffer.from(k.check, 'base64');
try { const t = new TextDecoder().decode(await subtle.decrypt({ name: 'AES-GCM', iv: c.subarray(0, 12) }, key, c.subarray(12))); if (t !== 'qh-ok') throw 0; }
catch (e) { console.error('Mật khẩu không đúng.'); process.exit(1); }
fs.writeFileSync(process.argv[3], Buffer.from(await subtle.exportKey('raw', key)).toString('base64'));
