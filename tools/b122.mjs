// Base-122: mã hóa nhị phân thành văn bản UTF-8 hợp lệ, phụ phí ~14% (base64 là 33%)
const ILL = [0, 10, 13, 34, 38, 92], SHORT = 7;
export function encode(raw) {
  let i = 0, bit = 0; const out = new Uint8Array(Math.ceil(raw.length * 8 / 7) * 2 + 4); let o = 0;
  const get7 = () => {
    if (i >= raw.length) return -1;
    let first = ((0b11111110 >>> bit) & raw[i]) << bit; first >>= 1; bit += 7;
    if (bit < 8) return first;
    bit -= 8; i++;
    if (i >= raw.length) return first;
    let second = ((0xff00 >>> bit) & raw[i]) & 0xff; second >>= 8 - bit;
    return first | second;
  };
  for (;;) {
    const b = get7(); if (b < 0) break;
    const k = ILL.indexOf(b);
    if (k >= 0) {
      let n = get7(), b1 = 0b11000010, b2 = 0b10000000;
      if (n < 0) { b1 |= SHORT << 2; n = b; } else b1 |= k << 2;
      b1 |= (n & 0b01000000) ? 1 : 0; b2 |= n & 0b00111111;
      out[o++] = b1; out[o++] = b2;
    } else out[o++] = b;
  }
  return out.subarray(0, o);
}
export function decode(u, start = 0) {
  const out = new Uint8Array(Math.floor((u.length - start) * 7 / 8) + 2); let o = 0, cur = 0, bob = 0;
  const push7 = v => { v <<= 1; cur |= v >>> bob; bob += 7; if (bob >= 8) { out[o++] = cur & 255; bob -= 8; cur = (v << (7 - bob)) & 255; } };
  for (let i = start; i < u.length; i++) {
    const b = u[i];
    if (b < 128) push7(b);
    else { const c = ((b & 0x1f) << 6) | (u[++i] & 0x3f), k = (c >>> 8) & 7; if (k !== SHORT) push7(ILL[k]); push7(c & 127); }
  }
  return out.subarray(0, o);
}
