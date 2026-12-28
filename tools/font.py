"""The game's text font: res.bin entry 17 = glyphs (2 bits/pixel, no header), entry 18 = index.
Index: (u16 code, u32 byte offset) sorted by code. Half width 6x12 = 18 bytes, full width 12x12 = 36 bytes.
Codes: single bytes as is; 0x81xx-0x9Fxx -> code - 0x8000 (function 0x02013d18)."""
import struct
def load(glyphs, index):
    t = [struct.unpack_from('<HI', index, 6 * i) for i in range(len(index) // 6)]
    return {c: (o, (t[i + 1][1] if i + 1 < len(t) else len(glyphs)) - o) for i, (c, o) in enumerate(t)}
def pixels(b, w, h=12, msb=False):
    """2bpp, packed without row padding"""
    out = []
    for i in range(w * h):
        s = (6 - 2 * (i % 4)) if msb else 2 * (i % 4)
        out.append(b[i // 4] >> s & 3)
    return [out[y * w:(y + 1) * w] for y in range(h)]
if __name__ == '__main__':
    import os, sys, link
    from collections import Counter
    from PIL import Image
    R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    E = link.unpack(open(R + '/work/fs/media_m/res.bin', 'rb').read()); f = load(E[17], E[18])
    print(len(f), 'glyphs', Counter(s for _, s in f.values()))
    print('ASCII missing:', [chr(c) for c in range(0x20, 0x7f) if c not in f], 'max code', hex(max(f)))
    im = Image.new('L', (32 * 13 + 2, 2 * 12 * 14 + 4), 40)
    codes = list(range(0x20, 0x100)) + [c for c in f if c > 0xff][:6 * 32] 
    for msb in (0, 1):
        for k, c in enumerate(codes[:12 * 32]):
            if c not in f: continue
            o, s = f[c]; w = 6 if s == 18 else 12
            for y, r in enumerate(pixels(E[17][o:o + s], w, msb=msb)):
                for x, v in enumerate(r): im.putpixel((k % 32 * 13 + 1 + x, msb * 12 * 14 + k // 32 * 14 + 1 + y), v * 85)
    im.resize((im.width * 2, im.height * 2), 0).save(R + '/work/font.png')
