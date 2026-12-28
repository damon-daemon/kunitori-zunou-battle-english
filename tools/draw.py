"""English pictures, drawn from tl/pictures.txt-like tables below into the game's own bitmaps (same size, same palette).
draw.py test        round trip of every raw bitmap and NCGR (decode + encode = same bytes)
draw.py [ENTRY...]  draw, write work/gfx/en/NNNN.png and before / after sheet work/gfx/en_sheet.png
put(E) is called by build.py. New colours are chosen only among the palette indices the Japanese label itself used (box), so recoloured palettes stay right.
A label: T(box, text, style, ...); boxes are x0, y0, x1, y1 in the picture. "\\n" = new line."""
import os, re, struct, sys
import cells, fonts, gfx, json, link
from PIL import Image, ImageChops, ImageDraw, ImageFont
SERIF = fonts.find('NotoSerifCJK-Black.ttc'); ITAL = fonts.find('NimbusRoman-BoldItalic.otf')
K = 4  # supersampling
# style: gradient top, gradient bottom, edge colour, edge width
WHITE = ((255, 255, 255), (205, 205, 212), (6, 6, 8), 1.5); GREEN = ((222, 240, 150), (128, 200, 0), (6, 10, 0), 1.5)
ICON = ((72, 116, 240), (24, 18, 140), (242, 242, 250), 1.6); MENU = ((14, 20, 44), (16, 44, 140), (250, 250, 250), 1.7); MENU2 = MENU[:2] + ((172, 172, 172), 1.7)
BLUE = ((18, 40, 120), (18, 26, 96), (232, 226, 214), 1.2)

# ---------------------------------------------------------------- bitmaps
def nitro(e): return e[:4] == b'RGCN'
def ncgr_at(e):
    """offset and length of the tile data in an NCGR"""
    p = struct.unpack_from('<H', e, 12)[0]
    while e[p:p + 4] != b'RAHC': p += struct.unpack_from('<I', e, p + 4)[0]
    n, o = struct.unpack_from('<2I', e, p + 8 + 16); return p + 8 + o, n
def encode(p, bpp, w, tiled):
    """inverse of gfx.pixels"""
    if tiled:
        out = bytearray()
        for t in range(len(p) // 64):
            x, y = t % (w // 8) * 8, t // (w // 8) * 8
            for r in range(8): out += p[(y + r) * w + x:(y + r) * w + x + 8]
        p = bytes(out)
    return p if bpp == 8 else bytes(p[i] | p[i + 1] << 4 for i in range(0, len(p), 2))
def layout(E, i):
    """-> palette, bpp, width, tiled, offset, length"""
    e = E[i]
    if nitro(e):
        bpp, _, (h, w, _, lin) = cells.ncgr(e); return cells.nclr(E[i + 1]), bpp, w * 8, not lin & 1, *ncgr_at(e)
    if i == 13: return gfx.pal(link.unpack(e)[0]), 8, 48, 0, link.parse(e)[1][1][0], 31 * 768  # skill names: 31 pictures in a row
    q, bpp, w, t = gfx.FIX.get(i) or gfx.decode(E, i)[1]; return gfx.pal(E[q]), bpp, w, t, 0, len(e)

class Pic:
    def __init__(s, E, i):
        if i in CELLS: return s.cells(E, i)
        s.i = i; s.e = E[i]; s.P, s.bpp, s.w, s.t, s.o, s.n = layout(E, i)
        if i in GRAY: s.P = [(17 * k,) * 3 for k in range(16)]  # recoloured by the game: draw in palette indices (1 = edge ... 15 = brightest)
        s.p = gfx.pixels(s.e[s.o:s.o + s.n], s.bpp, s.w, s.t); s.h = len(s.p) // s.w; s.P += [(0, 0, 0)] * (256 - len(s.P))
        s.clear = i not in OPAQUE
        s.im = Image.new('RGBA', (s.w, s.h)); s.im.putdata([(*s.P[c], 0 if c == 0 and s.clear else 255) for c in s.p]); s.old = s.im.copy(); s.sets = []
    def cells(s, E, i):
        """sprites cut into tiles: every cell of CELLS[i] on its own row, 40 lines apart; s.at = place of each pixel in the 4-bit tile data"""
        s.i = i; s.e = E[i]; s.o, s.n = ncgr_at(s.e); s.bpp = 4; s.t = 0; s.w = 128; s.h = 40 * len(CELLS[i]); s.clear = True; s.sets = []; s.at = {}
        assert cells.ncgr(s.e)[0] == 4 and cells.ncer(E[i - 1])[1] == 0; s.P = cells.nclr(E[i + 1]); s.P += [(0, 0, 0)] * (256 - len(s.P)); s.p = bytearray(s.w * s.h); d = s.e[s.o:s.o + s.n]
        for r, c in enumerate(CELLS[i]):
            for x, y, w, h, t, pn, hf, vf in cells.ncer(E[i - 1])[0][c]:
                assert not hf and not vf and x >= 0 and y >= 0
                for v in range(h):
                    for u in range(w):
                        k = t * 64 + (v // 8 * (w // 8) + u // 8) * 64 + v % 8 * 8 + u % 8; q = (40 * r + y + v) * s.w + x + u; n = d[k // 2] >> 4 * (k & 1) & 15
                        s.at[q] = k; s.p[q] = n and pn * 16 + n
        s.p = bytes(s.p); assert len(set(s.at.values())) == len(s.at), 'tile used twice'
        s.im = Image.new('RGBA', (s.w, s.h)); s.im.putdata([(*s.P[c], 255 if c else 0) for c in s.p]); s.old = s.im.copy()
    def pack(s, p):
        if s.i not in CELLS: return encode(p, s.bpp, s.w, s.t)
        d = bytearray(s.e[s.o:s.o + s.n])
        for q, k in s.at.items(): d[k // 2] = d[k // 2] & (15 << 4 * (~k & 1)) | (p[q] & 15) << 4 * (k & 1)
        return bytes(d)
    def allow(s, box, src=None):
        """pixels changed in box take indices used in src (default: the box itself)"""
        x0, y0, x1, y1 = src or box; s.sets.append((box, sorted({c for y in range(y0, y1) for c in s.p[y * s.w + x0:y * s.w + x1]} - ({0} if s.clear else set()))))
    def bytes(s):
        out = bytearray(s.p); a = s.im.load(); b = s.old.load(); every = sorted(set(s.p) - ({0} if s.clear else set())); memo = {}
        for y in range(s.h):
            row = None
            for x in range(s.w):
                c = a[x, y]
                if c == b[x, y]: continue
                if c[3] < 128: out[y * s.w + x] = 0; continue
                if row is None: row = [(n, bx, u) for n, (bx, u) in enumerate(s.sets) if bx[1] <= y < bx[3]][::-1]
                n, u = next(((n, u) for n, bx, u in row if bx[0] <= x < bx[2]), (-1, every)); k = (n, c[:3])
                if k not in memo: memo[k] = min(u, key=lambda j: 2 * (s.P[j][0] - c[0]) ** 2 + 4 * (s.P[j][1] - c[1]) ** 2 + 3 * (s.P[j][2] - c[2]) ** 2)
                out[y * s.w + x] = memo[k]
        d = s.pack(bytes(out)); assert len(d) == s.n, s.i
        return s.e[:s.o] + d + s.e[s.o + s.n:]

# ---------------------------------------------------------------- erase
def lum(c): return (c[0] * 3 + c[1] * 6 + c[2]) / 10
SEED = {'blue': lambda c: c[2] > c[0] + 45 and c[2] > c[1] + 25 and c[2] > 90, 'green': lambda c: c[1] > c[2] + 45 and c[1] > 100, 'white': lambda c: min(c[:3]) > 175,
    'ink': lambda c: min(c[:3]) > 165 or max(c[:3]) < 45, 'navy': lambda c: c[2] > c[0] + 30 and lum(c) < 95, 'dark': lambda c: lum(c) < 110, 'all': lambda c: True}
def across(im, box):
    """fill a box on a horizontal bar: each row from its left and right neighbours only"""
    x0, y0, x1, y1 = box; a = im.load()
    for y in range(y0, min(y1, im.height)):
        def side(xs): c = [a[x, y] for x in xs if 0 <= x < im.width]; return c and [sum(q[k] for q in c) / len(c) for k in range(3)]
        l, q = side(range(x0 - 3, x0)), side(range(x1, x1 + 3)); l = l or q; q = q or l
        for x in range(x0, x1): t = (x - x0 + .5) / (x1 - x0); a[x, y] = tuple(round(u + (v - u) * t) for u, v in zip(l, q)) + (255,)
def fill(im, box, seed='all', grow=0, keep=None):
    """take out the pixels found by SEED (grown) and fill the hole from its rim; transparency is filled in the same way"""
    if seed == 'across': return across(im, box)
    x0, y0, x1, y1 = box; a = im.load(); m = Image.new('L', (x1 - x0, y1 - y0)); f = SEED[seed]
    m.putdata([255 if a[x, y][3] and f(a[x, y]) else 0 for y in range(y0, y1) for x in range(x0, x1)]) if seed != 'all' else m.paste(255, (0, 0, *m.size))
    for _ in range(grow): m = ImageChops.lighter(m, ImageChops.lighter(ImageChops.lighter(ImageChops.offset(m, 1, 0), ImageChops.offset(m, -1, 0)), ImageChops.lighter(ImageChops.offset(m, 0, 1), ImageChops.offset(m, 0, -1))))
    q = m.load(); hole = {(x + x0, y + y0) for y in range(m.height) for x in range(m.width) if q[x, y]}; todo = set(hole); v = {}
    def near(x, y, r): return [(x + i, y + j) for j in range(-r, r + 1) for i in range(-r, r + 1) if (i or j) and 0 <= x + i < im.width and 0 <= y + j < im.height]
    def get(p): return v.get(p) or tuple(a[p][k] * (a[p][3] / 255 if k < 3 else 1) for k in range(4))
    while todo:  # rings from the rim inwards
        ring = {}
        for p in todo:
            n = [get(q) for q in near(*p, 1) if q not in todo]
            if n: ring[p] = tuple(sum(c[k] for c in n) / len(n) for k in range(4))
        if not ring: break
        v.update(ring); todo -= set(ring)
    for _ in range(24):
        for x, y in hole:
            n = [get(q) for q in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)) if 0 <= q[0] < im.width and 0 <= q[1] < im.height]; v[x, y] = tuple(sum(c[k] for c in n) / len(n) for k in range(4))
    for p, c in v.items(): a[p] = tuple(min(255, round(c[k] * 255 / c[3])) for k in range(3)) + (255,) if c[3] >= 128 else (0, 0, 0, 0)

# ---------------------------------------------------------------- lettering
def masks(size, s, font, o, maxs=99, squeeze=.74, align='c', gap=1, bold=0):
    """fill mask and edge mask (o px wider) of the text at the largest size that fits; narrow letters down to `squeeze` before making them smaller"""
    w, h = size; L = s.split('\n'); lh = (h - gap * (len(L) - 1)) / len(L); best = None
    for z in range(int(min(maxs, h * 1.6) * K), 5 * K, -1):
        f = ImageFont.truetype(font, z); b = [f.getbbox(l, anchor='ls') for l in L]
        top = min(x[1] for x in b); bot = max(x[3] for x in b); sq = min(1, (w - 2 * o) * K / max(x[2] - x[0] for x in b))
        if bot - top <= (lh - 2 * o + .5) * K and sq >= squeeze: best = f, b, top, bot, sq; break
    if not best: raise ValueError(f'{s!r} does not fit {size}')
    f, b, top, bot, sq = best; out = [Image.new('L', (w * K, h * K)) for _ in (0, 1)]
    for n, (l, x) in enumerate(zip(L, b)):
        pad = int(o * K) + 4; W = x[2] - x[0] + 2 * pad; H = bot - top + 2 * pad
        X = {'c': (w * K - (W - 2 * pad) * sq) / 2 - pad * sq, 'l': o * K - pad * sq, 'r': (w - o) * K - (W - pad) * sq}[align]; Y = n * (lh + gap) * K + (lh * K - H) / 2
        for k in (0, 1):
            m = Image.new('L', (W, H)); ImageDraw.Draw(m).text((pad - x[0], pad - top), l, 255, font=f, anchor='ls')
            m = m.resize((max(1, round(W * sq)), H), Image.LANCZOS)
            if k and o:  # edge: a round brush of o px over the squeezed letters
                g = m; r = o * K
                for i in range(-int(r), int(r) + 1):
                    j = int((r * r - i * i) ** .5); c = ImageChops.offset(m, i, 0); t = c
                    d = 1
                    while d <= j: t = ImageChops.lighter(t, ImageChops.lighter(ImageChops.offset(c, 0, d), ImageChops.offset(c, 0, -d))); d += 1
                    g = ImageChops.lighter(g, t)
                m = g
            q = Image.new('L', out[k].size); q.paste(m, (round(X), round(Y))); out[k] = ImageChops.lighter(out[k], q)
    out = [m.resize((w, h), Image.BOX) for m in out]
    if bold: out[0] = out[0].point(lambda v: min(255, int(v * bold)))
    return out
def grad(size, a, b, rows=1):
    im = Image.new('RGB', size); h = size[1] / rows
    if isinstance(a, list):  # one colour per row of the Japanese label
        for y in range(size[1]): im.paste(a[min(len(a) - 1, int((y % h) / h * len(a)))], (0, y, size[0], y + 1))
        return im
    for y in range(size[1]): t = min(1, max(0, ((y % h) / h - .15) / .7)); im.paste(tuple(round(p + (q - p) * t) for p, q in zip(a, b)), (0, y, size[0], y + 1))
    return im
def over(im, xy, colour, m):
    """colour (tuple or image) through mask m; on transparent ground the edge is hard"""
    r = im.crop((*xy, xy[0] + m.width, xy[1] + m.height)); src = colour if isinstance(colour, Image.Image) else Image.new('RGB', m.size, colour)
    A, B, M = r.load(), src.load(), m.load()
    for y in range(m.height):
        for x in range(m.width):
            t = M[x, y]
            if A[x, y][3]: A[x, y] = tuple((p * (255 - t) + q * t) // 255 for p, q in zip(A[x, y], B[x, y])) + (255,) if t else A[x, y]
            elif t >= 110: A[x, y] = B[x, y] + (255,)
    im.paste(r, xy)
def text(im, box, s, st, font=SERIF, **kw):
    if not isinstance(st[0], list) and lum(st[0]) < lum(st[2]): kw.setdefault('bold', 1.45)  # dark letters on a light edge look thin
    x0, y0, x1, y1 = box; f, e = masks((x1 - x0, y1 - y0), s, font, st[3], **kw)
    over(im, (x0, y0), st[2], e); over(im, (x0, y0), grad(f.size, st[0], st[1], s.count('\n') + 1), f)
def T(box, s, st, rub=None, src=None, wipe=None, **kw):
    """label: rub = None (clear to transparent), or (seed, grow[, box]) for fill()"""
    def go(p):
        p.allow(box, src)
        if rub: fill(p.im, rub[2] if len(rub) > 2 else box, *rub[:2])
        elif rub is None: p.im.paste((0, 0, 0, 0), wipe or box)
        text(p.im, box, s, st, **kw)
    return go
def sample(p, box):
    """colour of the inside of the Japanese letters, row by row"""
    x0, y0, x1, y1 = box; a = p.old.load(); out = []
    for y in range(y0, y1):
        c = sorted((a[x, y][:3] for x in range(x0 + 1, x1 - 1) if all(0 <= v < p.h and a[u, v][3] for u, v in ((x, y), (x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))), key=lum)
        out.append(c[int(len(c) * .8)] if len(c) > 3 else None)
    k = [i for i, c in enumerate(out) if c and lum(c) > max(lum(c) for c in out if c) * .35]
    return [out[i] for i in range(k[0], k[-1] + 1) if i in k]
def A(box, s, edge=(17, 17, 17), o=1, font=SERIF, src=None, wipe=None, **kw):
    """label on transparent ground in the row colours of the Japanese one; src = where to read those; wipe = larger box to clear"""
    def go(p): st = (sample(p, src or box), None, edge, o); p.allow(box, src or wipe); p.im.paste((0, 0, 0, 0), wipe or box); text(p.im, box, s, st, font, **kw)
    return go
def turned(box, s, st, rub=None, font=SERIF, **kw):
    """label read from bottom to top (vertical Japanese)"""
    def go(p):
        x0, y0, x1, y1 = box; p.allow(box); q = Image.new('RGBA', (y1 - y0, x1 - x0))
        if rub: fill(p.im, box, *rub)
        else: p.im.paste((0, 0, 0, 0), box)
        q = p.im.crop(box).transpose(Image.ROTATE_270); text(q, (0, 0, *q.size), s, st, font, **kw); p.im.paste(q.transpose(Image.ROTATE_90), (x0, y0))
    return go
def tick(box, disc, ink):
    def go(p):
        x0, y0, x1, y1 = box; p.allow(box); fill(p.im, (x0 + 1, y0 + 2, x1 - 1, y1 - 2), 'dark', 1); m = Image.new('L', ((x1 - x0) * K, (y1 - y0) * K))
        ImageDraw.Draw(m).line([(5 * K, 10 * K), (9 * K, 14 * K), (15 * K, 5 * K)], 255, 3 * K, 'curve'); over(p.im, (x0, y0), ink, m.resize((x1 - x0, y1 - y0), Image.BOX))
    return go
def title(n, calli):
    """stage title: drawn on one canvas, then cut into the sprites it is stored as"""
    def go(p):
        s = TITLES[n]; W, H = (128, 24) if calli else (128, 32); c = Image.new('RGBA', (W, H)); st = ([(17 * k,) * 3 for k in (10, 10, 10, 11, 11, 11, 12, 13, 14, 15, 15, 15, 14, 13, 11, 10)], None, (17, 17, 17), 1.3)
        text(c, (1, 1, 127, 23) if calli else (1, 5, 127, 28), s, st, ITAL if calli else SERIF, maxs=20, squeeze=.6); p.im.paste((0, 0, 0, 0), (0, 0, p.w, p.h)); p.allow((0, 0, p.w, p.h))
        if calli:
            for k in range(4): p.im.paste(c.crop((32 * k, 0, 32 * k + 32, 16)), (0, 16 * k)); p.im.paste(c.crop((32 * k, 16, 32 * k + 32, 24)), (0, 64 + 8 * k))
        else:
            for k in (0, 1): p.im.paste(c.crop((64 * k, 0, 64 * k + 64, 32)), (0, 32 * k))
    return go
TITLES = {t['id']: re.sub(r'^(Ch\.\d+|Pro\.|Ex\.|Sp\.|End\.) ', '', t['en']) for t in json.load(open(gfx.R + '/tl/names/titles.json'))}
def diamond(box, s, left, right, rim, st, shadow=None):
    """the slanted OK / Back plates: drawn anew, the Japanese hid most of them"""
    def go(p):
        x0, y0, x1, y1 = box; p.allow(box); p.im.paste((0, 0, 0, 0), box); w, h = x1 - x0 - (3 if shadow else 0), y1 - y0 - (3 if shadow else 0)
        def plate(dx, dy, inset):
            m = Image.new('L', ((x1 - x0) * K, (y1 - y0) * K)); ImageDraw.Draw(m).polygon([(X * K, Y * K) for X, Y in ((dx + 2 * inset, dy + h / 2), (dx + w / 2, dy + inset), (dx + w - 2 * inset, dy + h / 2), (dx + w / 2, dy + h - inset))], fill=255)
            return m.resize((x1 - x0, y1 - y0), Image.BOX)
        if shadow: over(p.im, (x0, y0), shadow, plate(3, 3, 0))
        over(p.im, (x0, y0), rim, plate(0, 0, 0)); g = Image.new('RGB', (x1 - x0, y1 - y0))
        for x in range(g.width): t = min(1, x / w); g.paste(tuple(round(a + (b - a) * t) for a, b in zip(left, right)), (x, 0, x + 1, g.height))
        over(p.im, (x0, y0), g, plate(0, 0, 1)); text(p.im, (x0 + 1, y0 + 5, x0 + w - 1, y0 + h - 4), s, st)
    return go
def copy(src, dst):
    def go(p): p.allow((*dst, dst[0] + src[2] - src[0], dst[1] + src[3] - src[1]), src); p.im.paste(p.im.crop(src), dst)
    return go
def pixel(box, dx, dy, rows, edge):
    """tiny label placed pixel by pixel (white with an edge)"""
    def go(p):
        p.allow(box); p.im.paste((0, 0, 0, 0), box); on = {(box[0] + dx + x, box[1] + dy + y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == '#'}
        for x, y in on:
            for u in (-1, 0, 1):
                for v in (-1, 0, 1): p.im.putpixel((x + u, y + v), edge + (255,))
        for q in on: p.im.putpixel(q, (255, 255, 255, 255))
    return go
def face(x0, y, x1, to):
    """copy the cleaned button face y + 7 .. y + 30 to another button"""
    return lambda p: p.im.paste(p.im.crop((x0, y + 7, x1, y + 30)), (x0, to + 7))
def tidy(n=24):
    """remove specks: opaque islands smaller than n pixels that were not there before"""
    def go(p):
        a = p.im.load(); o = p.old.load(); seen = set()
        for y in range(p.h):
            for x in range(p.w):
                if (x, y) in seen or not a[x, y][3]: continue
                q = [(x, y)]; seen.add((x, y))
                for u, v in q:
                    for t in ((u - 1, v), (u + 1, v), (u, v - 1), (u, v + 1)):
                        if 0 <= t[0] < p.w and 0 <= t[1] < p.h and t not in seen and a[t][3]: seen.add(t); q.append(t)
                if len(q) < n and any(a[t] != o[t] for t in q) or len(q) < 6:
                    for t in q: a[t] = (0, 0, 0, 0)
    return go
def rub(box, seed, grow): return lambda p: fill(p.im, box, seed, grow)

# ---------------------------------------------------------------- the pictures
GRAY = {13, 196, 604, *range(80, 131), *range(133, 184)}
CELLS = {210: (14, 15), 239: (25, 27, 28, 29, 30, 79, 80, 81, 82), 328: tuple(range(16))}  # NCGR with sprites: the cells to draw
OPAQUE = {273, 307, 309, 325, 332, 380, 381, 410, 416, 479, 66, 68, 384, 399, 438, *range(241, 269, 2), 60, 72, 74, 305, 386, 433, 439, 441, 443, 445, 498}
LOGO = None
def logo():
    """"Kunitori Brain Battle" over a large "Nobunaga's Ambition", transparent 256x128"""
    global LOGO
    if LOGO is None:
        im = Image.new('RGBA', (256, 128)); ink = ((70, 88, 190), (4, 4, 12), (250, 250, 255), 1.3)
        text(im, (22, 1, 234, 33), 'Kunitori Brain Battle', ((40, 40, 48), (0, 0, 0), (250, 250, 255), 1.3))
        text(im, (14, 32, 214, 81), "Nobunaga's", ink, ITAL); text(im, (56, 76, 240, 126), 'Ambition', ink, ITAL)
        LOGO = im
    return LOGO
def logo_on(dy, rub_old=None):
    def go(p):
        p.allow((0, dy, 256, dy + 128)); old = None
        if rub_old: rub_old(p)
        else: p.im.paste((0, 0, 0, 0), (0, 0, 256, 128))
        l = logo(); p.im.paste(l, (0, dy), l)
    return go
def rub498(p):
    """hole = the pixels of 493 (same logo, 32 lines higher), grown by 2"""
    o = REF[493]; a = p.im.load(); keep = {}
    m = Image.new('L', (256, 192)); m.paste(o.old.getchannel('A'), (0, 32))
    from PIL import ImageFilter
    m = m.filter(ImageFilter.MaxFilter(5)); q = m.load(); mark = (255, 0, 254, 255)
    SEED['mark'] = lambda c: c == mark
    p.im.paste(mark, (0, 0), m); fill(p.im, (0, 28, 256, 164), 'mark', 0)
REF = {}
def head(s, x1, box=None): return T((2, 2, x1, 28), s, WHITE, ('ink', 1), maxs=17, align='l')
def pair(x, y, w, h, s, dx=0, dy=24, **kw):
    """white label and its green twin at + dx, dy"""
    return [T((x, y, x + w, y + h), s, WHITE, **kw), T((x + dx, y + dy, x + dx + w, y + dy + h), s, GREEN, **kw)]
def strokes(names, boxes):
    """276 / 278: clean the brush strokes in the green rows, copy them to the white rows, write both"""
    out = []
    for n, (s, b) in enumerate(zip(names, boxes)):
        y = 32 * n; r = (0, y + 64, 166, y + 96); st = b
        out += [rub(r, 'green', 3), lambda p, y=y, r=r: p.im.paste(p.im.crop(r), (0, y))]
        for yy, c in ((y, WHITE), (y + 64, GREEN)): out.append(T((b[0], yy + 3, b[1], yy + 29), s, c, False, (0, yy, 166, yy + 32), maxs=20))
    return out
RED = ((214, 60, 30), (110, 20, 10), (255, 255, 255), 1.5)
def back(x, y): return diamond((x, y, x + 56, y + 32), 'Back', (250, 238, 214), (232, 96, 56), (40, 30, 30), RED, (0, 34, 96))
BR = ((120, 48, 24), (84, 28, 10), (255, 255, 255), 1.3); BN = ((20, 60, 120), (8, 20, 50), (255, 255, 255), 1.3)
def stat(x, y, s, w=33, h=17, seed=('navy', 3)): return T((x, y, x + w, y + h), s, BLUE, seed, maxs=13, align='l', squeeze=.62)
GRN = ((20, 110, 70), (4, 50, 30), (255, 255, 255), 1.5); GRND = ((10, 60, 40), (4, 40, 24), (130, 170, 150), 1.5); REDD = ((100, 30, 14), (70, 14, 6), (180, 140, 136), 1.5); LNK = ((40, 60, 150), (16, 20, 90), (255, 255, 255), 1.5); LNKD = ((24, 40, 100), (14, 20, 70), (120, 150, 190), 1.5)
INK = ((14, 20, 40), (10, 14, 30), (255, 255, 255), 1.5); INKD = ((10, 14, 30), (6, 10, 24), (130, 140, 190), 1.5); GLOW = ((250, 255, 240), (225, 250, 235), (20, 140, 160), 1.5)
D1 = ((34,) * 3, (17,) * 3, (153,) * 3, 1.3); D2 = ((170,) * 3, (170,) * 3, (255,) * 3, 1.3); SANS = fonts.find('NotoSans-CondensedBlack.ttf')
SKILLS = ['Triple Volley', 'Unity', 'Wheel Attack', 'Horse Archery', 'Foresight', 'Body Double', 'Mutual Kill', 'Ambush', 'Spear Wall', 'Empty Fort', 'Flood', 'Snipe', 'Unlock', 'Pitfall', 'Heal', 'Fire Bombs', 'Arson', 'Instant Fort', 'Confuse', 'Rearguard', 'Cannon',
    'Lone Charge', 'Link', 'Disguise', 'Repairs', 'Negotiate', 'Last Stand', 'Shout', 'Volunteers', 'Levy', 'Provoke']
CREAM = ((250, 250, 205), (250, 250, 205), (20, 24, 24), 1.2); NAVY = ((255, 255, 255), (235, 240, 250), (24, 44, 110), 1.3); PUR = ((130, 20, 90), (70, 6, 50), (255, 255, 255), 1.5)
GOLD = ((255, 240, 150), (200, 130, 20), (90, 50, 0), 2); FIRE = ((255, 240, 200), (240, 90, 10), (110, 30, 0), 2)
def dim(c): return tuple(tuple(int(v * .7) for v in k) for k in c[:2]) + ((160, 175, 170), 1.5)
def bar(x, y, w, s, more=0): return T((x - more, y, x + w + more, y + 17), s, BLUE, ('across', 0, (x - 1, y, x + w + 1, y + 17)), maxs=14, squeeze=.62)
def wins(y): return [T((x, y, x + w, y + 16), s, CREAM, ('across', 0, (a, y, a + 15, y + 16)), font=SANS, squeeze=.6, maxs=12) for x, w, s, a in ((108, 32, 'battles', 108), (159, 30, 'wins', 159))]
def rival(x, *ys): return [T((x, y, x + 63, y + 16), 'Add Rival', c, None, maxs=14) for y, c in zip(ys, (((255, 225, 170), (225, 150, 60), (20, 16, 24), 1.4), ((170, 130, 80), (130, 90, 50), (20, 16, 24), 1.4)))]
OK_ = ('.##..#...', '#..#.#...', '#..#.#..#', '#..#.#.#.', '#..#.##..', '#..#.#.#.', '.##..#..#'); CS = ('.##......', '#..#.....', '#.....###', '#....#...', '#.....##.', '#..#....#', '.##..###.')
DRAW = {
    490: [T((4, 40, 78, 62), 'Game', ICON, ('blue', 3)), T((84, 32, 158, 63), 'Player\nInfo', ICON, ('blue', 3)), T((176, 47, 240, 67), 'Officers', ICON, ('all', 0, (178, 51, 240, 67)), maxs=15),
        T((10, 99, 72, 118), 'Settings', ICON, ('blue', 3)), T((84, 106, 158, 143), 'Single\nPlayer', ICON, ('all', 0, (84, 110, 156, 143))), T((162, 106, 236, 143), 'Multi-\nplayer', ICON, ('blue', 3)),
        T((140, 183, 198, 201), 'Recruit', ICON, ('blue', 3), maxs=15), T((0, 216, 136, 240), 'Wireless Battle', MENU), T((136, 200, 224, 224), 'War Record', MENU), T((136, 224, 224, 248), 'War Record', MENU2), tidy()],
    492: [T((0, 0, 136, 24), 'Edit Favourites', MENU), T((0, 24, 136, 48), 'Edit Favourites', MENU2), T((0, 48, 152, 72), 'Download Battle', MENU), T((0, 72, 152, 96), 'Download Battle', MENU2), T((0, 96, 136, 120), 'Wireless Battle', MENU2)],
    493: [logo_on(0), lambda p: p.im.paste(p.old.crop((174, 118, 186, 128)), (241, 117))], 498: [logo_on(32, rub498)],
    276: strokes(('Scenario', 'Age of War'), ((22, 146), (22, 146))) + [back(168, 0), back(168, 32), tidy()],
    278: strokes(('Large Maps', 'Regional Maps'), ((14, 154), (10, 156))) + [back(168, 0), back(168, 32), tidy()],
    280: [l for x, s in ((0, 'Tohoku'), (40, 'Chubu'), (80, 'Kanto'), (120, 'Kinki'), (160, 'Kyushu')) for l in pair(x, 0, 40, 23, s, squeeze=.6, maxs=14)]
        + pair(200, 0, 40, 47, 'Chugoku\nShikoku', 8, 48, squeeze=.6, maxs=13, gap=3)
        + [l for x, w, s in ((0, 40, 'Japan'), (40, 40, 'Versus'), (81, 63, 'East Japan'), (145, 63, 'West Japan')) for l in pair(x, 48, w, 23, s, squeeze=.6, maxs=14)] + pair(0, 96, 40, 23, 'Supre-\nmacy', 40, 0, squeeze=.6, gap=0)
        + [l for x, w, s in ((0, 40, 'Normal'), (40, 80, 'Random'), (120, 80, 'Challenge'), (200, 40, 'History')) for l in pair(x, 120, w, 23, s, squeeze=.6, maxs=15)] + pair(2, 168, 62, 23, 'Quick', 64, 0, maxs=15)
        + [T((144, 169, 240, 191), 'Rules', WHITE, maxs=17), T((144, 193, 256, 215), 'Regional Maps', WHITE, maxs=15), T((144, 217, 256, 239), 'Large Maps', WHITE, maxs=15),
        T((4, 192, 68, 207), 'Victory', WHITE, align='l'), T((4, 208, 68, 223), 'Turn Limit', WHITE, align='l'), T((4, 224, 68, 239), 'Time Limit', WHITE, align='l'),
        T((72, 192, 104, 207), 'x10k', WHITE, maxs=11), T((72, 208, 104, 223), 'turns', WHITE, maxs=11), T((72, 224, 104, 239), 'sec', WHITE, maxs=11), T((104, 192, 144, 214), 'Setup', BLUE, maxs=13), T((104, 216, 144, 240), 'Limits', BLUE, maxs=13)],
    301: [head('Mode Select', 112)], 305: [head('Age of War', 112)], 433: [head('Scenario Select', 122)], **{i: [head('Stage Select', 118)] for i in (439, 441, 443, 445)},
    315: [T((2, 2, 86, 30), 'Settings', WHITE, ('ink', 1), maxs=17, align='l')],
    19: [T((43, 3, 79, 20), 'No', BR, ('all', 0)), T((88, 3, 124, 20), 'No', BR, ('all', 0)), T((43, 27, 79, 44), 'Yes', BN, ('all', 0)), T((88, 27, 124, 44), 'Yes', BN, ('all', 0)),
        T((19, 71, 67, 92), 'Back', BR, ('all', 0)), T((75, 72, 124, 93), 'Back', BR, ('all', 0)), T((19, 103, 67, 124), 'OK', BN, ('all', 0)), T((75, 104, 124, 125), 'OK', BN, ('all', 0))],
    57: [T((66, 7, 116, 28), 'Close', ((8, 8, 10), (8, 8, 10), (240, 240, 245), 1.4), ('all', 0)), T((67, 40, 118, 61), 'Close', ((4, 4, 6), (4, 4, 6), (140, 150, 165), 1.4), ('all', 0))],
    314: [diamond((x, y, x + 56, y + 32), t, l, d, (20, 24, 24), st, (0, 24, 80) if x == 0 else None) for x in (0, 58) for y, t, l, d, st in ((32, 'Back', (250, 238, 214), (236, 104, 64), RED), (64, 'OK', (226, 246, 230), (84, 150, 120), ((20, 110, 70), (4, 30, 20), (255, 255, 255), 1.5)))],
    419: [diamond((x, 0, x + 56, 32), t, (80, 170, 235), (60, 150, 215), (0, 80, 150), ((0, 92, 170), (20, 110, 190), (104, 188, 250), 1.5)) for x, t in ((0, 'OK'), (56, 'OK'), (112, 'Back'), (168, 'Back'))] + [T((x - 1, y + n, x + 95, y + n + 24), s, ((104, 188, 250), (70, 160, 226), (0, 92, 170), 1.5), squeeze=.66, bold=1.3) for n in (0, 48) for x, y, s in ((1, 32, 'Oda Nobunaga'), (97, 32, 'Takeda Shingen'), (1, 56, 'Uesugi Kenshin'), (97, 56, 'Date Masamune'))],
    60: [T((3, 2, 84, 24), 'Officers', WHITE, ('ink', 2), maxs=17, align='l'), stat(4, 38, 'Str.'), stat(87, 38, 'Fief'), stat(4, 56, 'Skill'), stat(4, 73, 'Trump')],
    72: [T((3, 2, 84, 25), 'Organise', WHITE, ('ink', 2), maxs=17, align='l'), stat(10, 30, 'Trump', 40, 18), stat(10, 84, 'Skill', 40, 18)],
    74: [T((3, 2, 136, 25), 'Edit Favourites', WHITE, ('ink', 2), maxs=17, align='l'), stat(10, 30, 'Trump', 40, 18), stat(10, 84, 'Skill', 40, 18)],
    386: [stat(78, 25, 'Str.'), stat(154, 25, 'Fief'), stat(78, 41, 'Skill'), stat(154, 41, 'Trump')],
    # 5c: leftovers
    438: [T((130, 3, 199, 20), 'Difficulty', WHITE, ('all', 0, (159, 4, 197, 19)), maxs=16)], 66: [T((149, 148, 208, 165), 'Total Fief', BLUE, ('all', 0))], 68: [T((1, 148, 61, 165), 'Total Fief', BLUE, ('all', 0))],
    399: [T((5, 4, 82, 27), 'Recruit', WHITE, ('ink', 2))], 436: [tick((16, 44, 36, 64), None, (10, 6, 6))],
    384: [T((2, 3, 40, 21), 'Fame', WHITE, ('all', 0), align='l'), T((3, 123, 42, 136), 'Gained', WHITE, ('all', 0), align='l')] + [f for x, d in ((63, 16), (143, 16), (223, -16)) for f in (rub((x, 138, x + 15, 150), 'all', 0), copy((x + d, 148, x + d + 15, 150), (x, 148)))],
    388: [T((1, 227, 33, 246), 'Fame', ((214, 180, 160), (190, 140, 120), (36, 32, 44), 1.3), ('all', 0, (0, 226, 34, 248)))],
    397: [T(b, s, c, ('all', 0)) for b, s, c in (((4, 2, 38, 20), 'OK', GRN), ((49, 3, 83, 21), 'OK', GRND), ((92, 2, 126, 20), 'Cancel', RED), ((93, 27, 127, 45), 'Cancel', REDD), ((149, 7, 194, 28), 'OK', GRN), ((206, 8, 251, 29), 'OK', GRND), ((155, 38, 194, 60), 'Link', LNK), ((212, 39, 251, 61), 'Link', LNKD))],
    # 5c: battle
    **{i: [A((0, y + 68, 73, y + 98), 'Captured!', (20, 14, 14), 1.6, wipe=(0, y + 66, 74, y + 99), squeeze=.6), A((0, y + 101, 73, y + 128), 'Routed!', (20, 14, 14), 1.6, wipe=(0, y + 99, 74, y + 128), squeeze=.6), A((87, y + 68, 127, y + 107), 'VS', (14, 8, 8), 2, wipe=(87, y + 65, 128, y + 107))] for i, y in ((3, 128), (5, 0))},
    13: [A((0, 16 * n, 48, 16 * n + 16), s.upper().replace(' ', '\n'), (17, 17, 17), 1, SANS, src=(0, 0, 48, 16), squeeze=.6, gap=0, maxs=12) for n, s in enumerate(SKILLS)],
    64: [T((x, 40, x + 34, 60), s, c, ('all', 0), squeeze=.55) for x, s, c in ((58, 'Auto', INK), (107, 'Auto', INKD), (154, 'Disband', INK), (203, 'Disband', INKD))],
    196: [A((2, 14, 52, 44), 'Reinforce', wipe=(0, 0, 56, 56), squeeze=.5), A((58, 10, 108, 48), 'Strengthen\nCastle', wipe=(56, 0, 110, 56), squeeze=.55, maxs=20), A((115, 13, 165, 43), 'Alliance', squeeze=.55), A((2, 71, 52, 101), 'Reinforce', wipe=(0, 57, 56, 114), squeeze=.5), A((58, 67, 108, 105), 'Strengthen\nCastle', wipe=(56, 57, 110, 114), squeeze=.55, maxs=20), A((115, 71, 165, 101), 'Alliance', squeeze=.55)]
        + [T(b, s, c, ('all', 0), squeeze=.6, maxs=17) for b, s, c in (((4, 125, 50, 146), 'Done', D1), ((60, 126, 108, 146), 'Done', D2), ((115, 126, 163, 146), 'Next', D1), ((171, 126, 220, 146), 'Next', D2))]
        + [A(b, s, maxs=13, squeeze=.6) for b, s in (((144, 151, 192, 168), 'Gold'), ((193, 153, 218, 168), 'Str.'), ((227, 153, 253, 168), 'Yield'), ((178, 168, 192, 184), 'G'), ((227, 169, 253, 184), 'Ally'), ((227, 186, 253, 201), 'x10k'))],
    219: [A((2, 6, 126, 60), 'March', (16, 24, 32), 2, ITAL)], 221: [A((2, 6, 126, 60), 'Command', (16, 24, 32), 2, ITAL)], 225: [A((2, 6, 126, 60), 'Defeat', (10, 24, 34), 2, ITAL)], 231: [A((2, 6, 126, 60), 'Victory', (50, 24, 6), 2, ITAL)],
    223: [A((0, 0, 72, 24), 'Victory', (50, 24, 6), 1.8)], 229: [A((0, 0, 104, 32), 'To Battle!', (50, 24, 6), 2)],
    227: [A((80, 0, 128, 16), 'Turns', (50, 32, 4), 1.4), A((0, 19, 26, 40), 'Left', (50, 32, 4), 1.4, wipe=(0, 14, 26, 64), squeeze=.6)],
    233: [A((0, 0, 128, 66), 'March', (30, 26, 26), 2, ITAL), A((0, 66, 142, 134), 'Command', (6, 6, 10), 2, ITAL)],
    235: [T((50, 114, 79, 127), 'Skip', ((40, 52, 60), (40, 52, 60), (240, 240, 240), 1), ('all', 0))], 237: [T((3, 109, 41, 126), 'Castle', WHITE, ('all', 0, (6, 111, 38, 125)), squeeze=.6)],
    **{i: [T((4, 69, 48, 86), 'Goal', GLOW, ('all', 0, (4, 71, 48, 85)))] for i in range(241, 259, 2)}, **{i: [T((28, 2, 90, 21), 'Victory', GLOW, ('all', 0, (66, 2, 124, 20)))] for i in range(261, 269, 2)},
    259: [T((4, 2, 84, 20), 'Spaces Held', WHITE, ('ink', 1, (4, 2, 76, 24)), align='l'), T((82, 25, 116, 41), 'Yield', BLUE, ('all', 0)), T((146, 26, 163, 40), '0k', ((250, 246, 225), (250, 246, 225), (130, 96, 30), 1.2), ('across', 0, (146, 25, 173, 41)), src=(147, 26, 172, 40), align='l'), T((167, 25, 193, 41), 'Gold', BLUE, ('across', 0, (178, 25, 204, 41)), src=(178, 25, 204, 41))],  # 0k as in the list above (239); 4-digit gold starts at x 196
    604: [A(b, s, squeeze=.6, **k) for b, s, k in (((264, 83, 299, 102), 'Attack', {'wipe': (263, 82, 304, 103)}), ((264, 103, 298, 121), 'Defend', {'wipe': (264, 103, 304, 122)}), ((255, 130, 281, 144), 'Str.', {'wipe': (254, 128, 282, 144)}), ((255, 145, 283, 159), 'Yield', {}), ((284, 145, 298, 159), 'G', {}), ((255, 161, 295, 175), 'Defence', {}), ((206, 156, 255, 180), 'Attack', {}), ((208, 180, 255, 205), 'Defend', {}))],
    # 5d: battle sprites, free play, multiplayer
    239: [T((1, 1, 15, 15), 'V', ((20, 50, 80), (20, 50, 80), (190, 225, 232), 0), ('all', 0, (2, 2, 14, 13)), font=SANS, maxs=11)]
        + [A((0, 40 * n, 21, 40 * n + 24), s, (32, 32, 72), 1.4, squeeze=.5, wipe=(0, 40 * n, 24, 40 * n + 24)) for n, s in enumerate(('Spr', 'Sum', 'Aut', 'Win'), 1)]
        + [pixel((0, 40 * n, 16, 40 * n + 16), 5, 5, g, c) for n, g, c in ((5, CS, (140, 110, 60)), (6, OK_, (140, 110, 60)), (7, CS, (24, 140, 160)), (8, OK_, (24, 140, 160)))],
    210: [T((3, 40 * n + 5, x, 40 * n + 25), s, WHITE, ('ink', 2), maxs=17, align='l') for n, x, s in ((0, 60, 'Council'), (1, 82, 'Reinforce'))],
    328: [T((0, 40 * n, w, 40 * n + 24), s, WHITE, squeeze=.6, maxs=14, align='l') for n, (w, s) in enumerate(((40, 'History'), (80, 'Random'), (40, 'Versus'), (40, 'Kyushu'), (40, 'Chubu'), (88, 'Chugoku-Shikoku'), (64, 'East Japan'), (40, 'Tohoku'), (64, 'West Japan'),
        (40, 'Kinki'), (40, 'Kanto'), (40, 'Normal'), (64, 'Quick'), (80, 'Challenge'), (40, 'Japan'), (40, 'Supre-\nmacy')))],
    273: [T((5, 2, 170, 27), 'Download Play', WHITE, ('ink', 2), maxs=17, align='l')],
    307: [T((5, 5, 154, 28), 'Available Clans', BLUE, ('navy', 3), maxs=17, align='l')],
    **{i: [T((5, y, 116, y + 24), 'Choose a Daimyo', WHITE, ('ink', 2), maxs=16, align='l'), T((5, g, 48, g + 18), 'Goal', GLOW, ('across', 0, (4, g, 48, g + 18)))] for i, y, g in ((309, 5, 69), (479, 3, 69))},
    320: [rub((x + max(d + 1, 3), 32 * k + 7, x + 48, 32 * k + 30), 'across', 0) for k, d in ((0, 9), (2, 9), (5, 0), (7, 0)) for x in (146, 203)]  # clean faces, then copied to the buttons with two lines
        + [face(x + a, 32 * k, x + 50, 32 * n) for k, n, a in ((0, 4, 9), (5, 6, 0), (7, 3, 10)) for x in (146, 203)]
        + [T((x + d, 32 * k + 7 + e, x + 50, 32 * k + 28 + e), s, dim(c) if e else c, False, squeeze=.6, maxs=16, gap=0) for k, s, d, c in ((0, 'Start', 9, GRN), (2, 'Delete', 9, PUR), (3, 'Create\nGame', 9, LNK), (4, 'Join\nGame', 9, GRN), (5, 'Continue', 0, GRN), (6, 'End\nMatch', 0, GRN), (7, 'Record', 0, LNK)) for x, e in ((146, 0), (203, 1))]
        + [T((92, 104, 138, 125), 'Cancel', RED, ('all', 0), maxs=16), T((93, 136, 139, 157), 'Cancel', REDD, ('all', 0), maxs=16)]
        + [T((0, 161, 102, 185), 'Free Match', MENU, wipe=(0, 160, 106, 185)), T((0, 185, 102, 209), 'Free Match', MENU2, wipe=(0, 185, 106, 209)), T((0, 209, 106, 233), 'Ranking', MENU), T((0, 233, 106, 256), 'Ranking', MENU2)] + rival(0, 96, 113),
    408: [T(b, s, c, ('all', 0), maxs=16, squeeze=.6) for b, s, c in (((4, 40, 50, 60), 'OK', GRN), ((62, 41, 106, 61), 'OK', GRND), ((116, 40, 162, 60), 'Record', LNK), ((174, 41, 218, 61), 'Record', LNKD))] + rival(96, 0, 17),
    322: [T((x, y, x + w, y + 24), s, c, maxs=17) for x, y, w, s, c in ((0, 0, 105, 'Wi-Fi Battle', MENU), (106, 0, 104, 'Wi-Fi Battle', MENU2), (0, 24, 140, 'Friend Code', MENU), (146, 24, 102, 'Wi-Fi Setup', MENU), (0, 48, 140, 'Friend Code', MENU2), (146, 48, 102, 'Wi-Fi Setup', MENU2),
        (0, 72, 170, 'View Friend Code', MENU), (0, 96, 170, 'View Friend Code', MENU2), (0, 120, 112, 'Add Friend', MENU), (113, 120, 112, 'Add Friend', MENU2), (39, 144, 130, 'Friend List', MENU), (39, 168, 130, 'Friend List', MENU2), (31, 192, 131, 'Play a Friend', MENU), (31, 216, 131, 'Play a Friend', MENU2))],
    325: [T((5, 32 * n + 4, 140, 32 * n + 28), s, WHITE, ('ink', 2, (5, 32 * n + 4, 140, 32 * n + 31)), maxs=17, align='l') for n, s in ((1, 'Wi-Fi Battle'), (2, 'Ranking'), (3, 'Friend Code'))],
    332: [bar(77, 46, 103, 'Player Data'), *wins(64), bar(28, 85, 30, 'Might', 6), bar(113, 85, 32, 'Court Rank', 14), bar(200, 85, 30, 'Post', 4), bar(63, 128, 130, 'Friends Online')],
    380: [bar(80, 5, 98, 'Vassals Taken'), rub((137, 24, 153, 39), 'across', 0), bar(86, 45, 86, 'Times a Vassal', 4), rub((137, 64, 153, 79), 'across', 0), bar(94, 85, 70, 'Best Clan'), bar(113, 125, 32, 'Rank')],
    381: [T((3, 3, 96, 26), 'War Record', WHITE, ('ink', 2), maxs=17, align='l'), bar(100, 39, 57, 'Total'), *wins(58), bar(84, 85, 85, 'Last 10 Battles', 8)]
        + [T((c - 17, y, c + 17, y + 15), s, CREAM, ('across', 0, (a, y, b, y + 15)), maxs=13, squeeze=.6) for y, r in ((104, ((8, 35, 'Last'), (55, 93, '2 ago'), (108, 141, '3 ago'), (157, 191, '4 ago'), (212, 246, '5 ago'))), (145, ((4, 38, '6 ago'), (56, 91, '7 ago'), (108, 141, '8 ago'), (159, 192, '9 ago'), (209, 250, '10 ago')))) for a, b, s in r for c in ((a + b) // 2,)],
    402: [T((0, 6, 128, 38), 'EXP Up!', GOLD, None, font=ITAL, maxs=30)], 404: [T((8, 6, 120, 38), 'Fame Gained!', FIRE, None, font=ITAL, maxs=30)],
    410: [turned((3, 68, 18, 142), 'Score', NAVY, ('all', 0), maxs=15), T((34, 151, 83, 168), 'Turns', NAVY, ('all', 0), maxs=15)],
    416: [T((5, 3, 80, 26), 'Record', WHITE, ('ink', 2), maxs=17, align='l')] + [T((0, 65 + 18 * n, 28, 81 + 18 * n), s, NAVY, ('across', 0, (0, 65 + 18 * n, 27, 82 + 18 * n)), font=SANS, squeeze=.6, maxs=12) for n, s in enumerate(('Daimyo', 'Castles', 'Yield', 'Beaten', 'Routed', 'Fallen', 'Rating'))],
    448: [turned((24 * n, 64 * r, 24 * n + 24, 64 * r + 64), s, (((250,) * 3, (190,) * 3) if r == 0 else ((225,) * 3, (150,) * 3)) + ((17,) * 3, 1.3), squeeze=.6, gap=0, maxs=13) for r in (0, 1) for n, s in enumerate(('Oda\nNobunaga', 'Takeda\nShingen', 'Uesugi\nKenshin', 'Mori\nMotonari', 'Hojo\nUjiyasu', 'Date\nMasamune', 'Shimazu\nYoshihisa', 'Chosokabe\nMotochika'))],
    213: [diamond((0, y, 54, y + 32), 'Send', (120, 210, 160), (190, 240, 210), (30, 80, 60), ((10, 60, 40), (4, 20, 12), (255, 255, 255), 1.5), (0, 30, 90)) for y in (0, 32)],
    **{80 + n: [title(n, False)] for n in range(51)}, **{133 + n: [title(n, True)] for n in range(51)},
}
def draw(E, i):
    if i == 498 and 493 not in REF: REF[493] = Pic(E, 493)
    p = Pic(E, i)
    for f in DRAW[i]: f(p)
    return p
def job(i): return i, draw(ENT, i).bytes()
def init(E): global ENT; ENT = E
def run(E, ids):
    """[(entry, bytes)]; finished pictures are kept in work/gfx/cache, named by a hash of the tools and of the original data"""
    import hashlib; from multiprocessing import Pool
    here = os.path.dirname(os.path.abspath(__file__)); C = gfx.O + 'cache'; os.makedirs(C, exist_ok=True)
    tools = b''.join(open(f'{here}/{f}.py', 'rb').read() for f in ('draw', 'gfx', 'cells'))
    def name(i):
        q = gfx.FIX.get(i, (i - 1 if i in (386, 490) else i + 1,))[0]
        return f'{C}/{i:04d}_{hashlib.sha1(tools + E[i] + E[q] + E[493] + repr(TITLES.get(i - 80, TITLES.get(i - 133))).encode()).hexdigest()}'
    todo = [i for i in ids if not os.path.exists(name(i))]
    todo.sort(key=lambda i: i not in (493, 498))  # the logo is the slowest: first
    if todo:
        with Pool(max(1, min(6, (os.cpu_count() or 2) // 2)), init, (E,)) as pool:
            for i, d in pool.imap_unordered(job, todo):
                with open(name(i) + '.tmp', 'wb') as f: f.write(d)
                os.replace(name(i) + '.tmp', name(i))
    return [(i, open(name(i), 'rb').read()) for i in ids]
def put(E):
    """English pictures into the entries of res.bin (called by build.py)"""
    for i, d in run([bytes(e) for e in E], list(DRAW)): assert len(d) == len(E[i]); E[i] = d
def test(E):
    n = 0
    for i in CELLS: p = Pic(E, i); assert p.pack(p.p) == p.e[p.o:p.o + p.n], i; n += 1
    for i in list(gfx.FIX) + [i for i in range(3, 703) if nitro(E[i]) and cells.ncgr(E[i])[2][1] != 0xffff]:
        P, b, w, t, o, l = layout(E, i); raw = E[i][o:o + l]
        if len(raw) * 8 // b % w or t and len(raw) * 8 // b // w % 8: print(i, 'odd size, skipped'); continue
        assert encode(gfx.pixels(raw, b, w, t), b, w, t) == raw, i; n += 1
    print(n, 'pictures: round trip fine')
if __name__ == '__main__':
    E = gfx.load()
    if sys.argv[1:] == ['test']: test(E); sys.exit()
    ids = [int(a) for a in sys.argv[1:]] or list(DRAW); O = gfx.O + 'en'; os.makedirs(O, exist_ok=True); N = list(E); ims = []
    for i, d in run(E, ids): N[i] = d
    for i in ids:
        a, b = Pic(E, i), Pic(N, i); im = Image.new('RGB', (a.w * 2 + 4, a.h), (60, 0, 60)); im.paste(a.im.convert('RGB'), (0, 0)); im.paste(b.im.convert('RGB'), (a.w + 4, 0)); b.im.convert('RGB').save(f'{O}/{i:04d}.png'); ims.append(im)
    cells.sheet([im.resize((im.width * 2, im.height * 2), 0) for im in ims], gfx.O + 'en_sheet.png', 1040)
