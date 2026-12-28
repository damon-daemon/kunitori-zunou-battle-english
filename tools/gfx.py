"""Pictures of the game -> work/gfx.  gfx.py dump (one PNG per raw bitmap of res.bin / revlink, guessed bpp / width / layout) | sheet (numbered contact sheets)
guess(): the layout whose neighbouring pixels are most alike. FIX overrides a wrong guess: entry -> (palette entry, bpp, width, tiled)."""
import os, struct, sys
import link
from multiprocessing import Pool
from PIL import Image, ImageDraw
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); M = R + '/work/fs/media_m/'; O = R + '/work/gfx/'
FIX = {3: (4, 8, 256, 0), 5: (4, 8, 128, 0), 13: (13, 8, 48, 0), 64: (63, 8, 256, 0), 225: (224, 8, 128, 0), 231: (230, 8, 128, 0), 233: (232, 8, 256, 0), 19: (26, 4, 256, 0), 196: (197, 4, 256, 0), 219: (218, 8, 128, 0), 223: (222, 8, 72, 0), 229: (228, 8, 104, 0), 221: (220, 8, 128, 0), 237: (236, 8, 128, 0), 276: (275, 8, 256, 0), 278: (277, 8, 256, 0),
    280: (279, 8, 256, 0), 314: (313, 8, 128, 0), 315: (316, 8, 128, 1), 402: (403, 4, 128, 0), 408: (407, 8, 256, 0), 320: (319, 8, 256, 0), 322: (321, 8, 256, 0), 325: (326, 8, 256, 1), 380: (379, 8, 256, 0), 404: (405, 4, 128, 0), 602: (603, 4, 256, 0), 604: (605, 4, 512, 0),
    8: (7, 8, 256, 0), 10: (9, 8, 256, 0), **{i: (i + 1, 8, 256, 1) for i in (273, 301, 305, 307, 309, 332, 416, 479)}, 433: (434, 8, 256, 1),
    12: (11, 8, 256, 0), 20: (15, 4, 128, 1), 21: (15, 4, 16, 1), 22: (15, 4, 128, 1), 23: (15, 4, 16, 1), 186: (185, 8, 128, 0), 206: (205, 8, 256, 0),
    213: (212, 8, 128, 0), 227: (226, 8, 128, 0), 235: (234, 8, 128, 0), 410: (409, 8, 256, 0), 419: (418, 4, 256, 0), 448: (447, 4, 256, 0), 474: (475, 4, 32, 0), 492: (491, 8, 256, 0),
    **{i: (185, 4, 64, 1) for i in range(80, 133)}, **{i: (185, 4, 32, 1) for i in range(133, 185)}}  # 80-184: stage titles, see notes/graphics.md

def load(f='res.bin'): return link.unpack(open(M + f, 'rb').read())
def ispal(e): return len(e) in (32, 512) and all(x < 0x8000 for x in struct.unpack(f'<{len(e)//2}H', e))
def pal(e):
    return [((c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31) for c in struct.unpack(f'<{len(e)//2}H', e)]
def pixels(d, bpp, w, tiled):
    p = d if bpp == 8 else bytes(x for b in d for x in (b & 15, b >> 4))
    if not tiled: return p
    h = len(p) // w; out = bytearray(w * h)
    for t in range(len(p) // 64):
        x, y = t % (w // 8) * 8, t // (w // 8) * 8
        for r in range(8):
            if y + r < h: out[(y + r) * w + x:(y + r) * w + x + 8] = p[t * 64 + r * 8:t * 64 + r * 8 + 8]
    return bytes(out)
def score(p, w, P):
    """mean colour step to the pixel below and to the right, on a sample, relative to the contrast of the picture"""
    n = len(p) // w * w - w; s = 0; k = 0; step = max(1, n // 3000) | 1; L = len(P); lum = []
    for i in range(0, n, step):
        a = P[p[i] % L]; b = P[p[i + w] % L]; s += abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2]); k += 1; lum.append(sum(a))
        if (i + 1) % w: c = P[p[i + 1] % L]; s += abs(a[0] - c[0]) + abs(a[1] - c[1]) + abs(a[2] - c[2])
    m = sum(lum) / max(k, 1); v = (sum((x - m) ** 2 for x in lum) / max(k, 1)) ** .5
    return s / max(k, 1) / (v + 8)
def guess(d, bpp, P):
    n = len(d) * 8 // bpp; best = None
    for w in (256, 128, 64, 32, 16, 512, 48, 96, 192, 24, 40, 80, 160):
        if n % w or n // w < 8 or n // w > 4096: continue
        for t in (0, 1):
            if t and (n // w) % 8: continue
            s = score(pixels(d, bpp, w, t), w, P) * (1 if w == 256 else 1.03)
            if best is None or s < best[0]: best = (s, w, t)
    return best
def decode(E, i):
    if i in FIX: q, b, w, t = FIX[i]
    else:
        pre = [j for j in range(i - 1, max(-1, i - 60), -1) if ispal(E[j])]; post = [j for j in range(i + 1, min(len(E), i + 60)) if ispal(E[j])]; best = None
        for n in (32, 512):
            b = 4 if n == 32 else 8
            for L in (pre, post):
                for r, j in enumerate([j for j in L if len(E[j]) == n][:2]):
                    if abs(j - i) > 8 and len(E[i]) > 4096: continue
                    if b == 8 and max(E[i]) < 16: continue
                    g = guess(E[i], b, pal(E[j]))
                    if g:
                        c = g[0] * (1 + .15 * r + .004 * abs(j - i))
                        if best is None or c < best[0]: best = (c, j, b, g[1], g[2])
        if not best: return None
        q, b, w, t = best[1:]
    P = pal(E[q]); p = pixels(E[i], b, w, t); h = len(p) // w
    im = Image.new('P', (w, h)); im.putdata(p[:w * h]); im.putpalette([c for x in P for c in x] + [0] * (768 - 3 * len(P)))
    return im, (q, b, w, t)
def items(f):
    E = load(f)
    for i, e in enumerate(E):
        if f == 'res.bin' and not 3 <= i < 703: continue
        if ispal(e) or len(e) < 384 or e[:4] == b'LINK' or e[1:4] in (b'GCN', b'LCN', b'ECN', b'INK') or f == 'res.bin' and (i in (17, 18) or 669 < i < 700): continue
        yield E, i
def init(E): global ENT; ENT = E
def work(i): return decode(ENT, i)
if __name__ == '__main__':
    f = {'rev': 'graphics/common/revlink.bin'}.get(sys.argv[2] if len(sys.argv) > 2 else '', 'res.bin'); tag = 'rev' if 'rev' in f else 'res'
    os.makedirs(O + tag, exist_ok=True); ims = []; E = load(f); ids = [i for _, i in items(f)]
    with Pool(max(1, min(6, (os.cpu_count() or 2) // 2)), init, (E,)) as pool: res = pool.map(work, ids, 4)
    for i, r in zip(ids, res):
        if not r: print(i, 'not decoded'); continue
        im, g = r; print(f'{i}: pal {g[0]} {g[1]}bpp {im.width}x{im.height}{" tiled" if g[3] else ""}'); im.save(f'{O}{tag}/{i:04d}.png'); ims.append((i, im.convert('RGB')))
    n = 0; x = y = rowh = 0; S = Image.new('RGB', (1560, 1500), (60, 0, 60)); D = ImageDraw.Draw(S)
    for i, im in ims + [(-1, Image.new('RGB', (9999, 9999)))]:
        if i >= 0 and im.height > 512: im = im.crop((0, 0, im.width, 512))
        if x + im.width > S.width and x: x = 0; y += rowh + 14; rowh = 0
        if y + im.height + 12 > S.height:
            S.save(f'{O}{tag}_sheet{n:02d}.png'); n += 1; x = y = rowh = 0; S = Image.new('RGB', (1560, 1500), (60, 0, 60)); D = ImageDraw.Draw(S)
        if i < 0: break
        D.text((x, y), str(i), fill=(255, 255, 0)); S.paste(im, (x, y + 11)); x += im.width + 4; rowh = max(rowh, im.height)
    print(n, 'sheets')
