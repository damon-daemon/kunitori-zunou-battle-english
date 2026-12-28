"""Battle maps (res.bin 671-699, odd): the province names painted on the ground, Japanese -> English.
maps.py [ENTRY...]: before / after pictures work/gfx/maps/NNN.png (2x).  put(E) is called by build.py; finished maps are kept in work/gfx/cache.
Per name: boxes of the Japanese letters (one per letter); the English goes to the free spot nearest to them (AT overrides: centre x, y, size, text; None = erase only).
Every map has 4 palettes for the same pixels: colours are chosen by the distance in all four."""
import hashlib, os, sys
import fonts
import numpy as np
import gfx
from PIL import Image, ImageDraw, ImageFont
ITAL = fonts.find('NimbusRoman-BoldItalic.otf')
W = {671: 1080, 673: 800, 675: 840, 677: 560, 679: 560, 681: 560, 683: 680, 685: 656, 687: 544, 689: 400, 691: 448, 693: 472, 695: 488, 697: 1000, 699: 568}
N = {
    671: {'Izumo': [(340, 6, 362, 34), (355, 26, 380, 54)], 'Aki': [(218, 134, 248, 166), (236, 150, 262, 176)], 'Bungo': [(54, 176, 80, 208), (66, 206, 86, 228)], 'Tanba': [(508, 138, 542, 170), (506, 166, 530, 186)],
          'Bizen': [(377, 187, 392, 204), (382, 201, 401, 219)], 'Settsu': [(460, 242, 484, 280)], 'Yamashiro': [(530, 186, 558, 222)], 'Omi': [(602, 140, 628, 162)], 'Echizen': [(686, 102, 722, 154)], 'Mino': [(710, 152, 758, 192)],
          'Echigo': [(950, 82, 1000, 142)], 'Mutsu': [(1044, 118, 1080, 156)], 'Shinano': [(836, 200, 882, 262)], 'Ise': [(610, 242, 656, 290)], 'Owari': [(672, 274, 702, 306)], 'Mikawa': [(710, 322, 752, 372)],
          'Kai': [(900, 306, 944, 352)], 'Suruga': [(804, 344, 834, 380)], 'Sagami': [(914, 364, 958, 394)], 'Hitachi': [(1056, 324, 1080, 368)], 'Tosa': [(144, 334, 194, 372)]},
    673: {'Echizen': [(254, 124, 292, 176)], 'Echigo': [(568, 78, 628, 132)], 'Mutsu': [(606, 136, 654, 182)], 'Tanba': [(54, 198, 94, 230)], 'Yamashiro': [(106, 216, 132, 254)], 'Omi': [(142, 180, 174, 216)],
          'Settsu': [(38, 236, 76, 274)], 'Ise': [(174, 272, 208, 320)], 'Mino': [(280, 280, 332, 324)], 'Owari': [(236, 312, 272, 346)], 'Mikawa': [(280, 362, 320, 402)], 'Suruga': [(314, 426, 352, 450)],
          'Kai': [(416, 340, 458, 384)], 'Sagami': [(474, 388, 518, 418)], 'Shinano': [(394, 234, 440, 282)], 'Hitachi': [(624, 362, 668, 400)]},
    675: {'Hizen': [(42, 126, 82, 162)], 'Bungo': [(186, 196, 224, 232)], 'Satsuma': [(38, 280, 60, 314)], 'Aki': [(336, 154, 378, 192)], 'Izumo': [(466, 36, 510, 68)], 'Bizen': [(514, 208, 538, 254)],
          'Tanba': [(622, 166, 662, 212)], 'Omi': [(722, 164, 752, 202)], 'Yamashiro': [(678, 214, 702, 254)], 'Settsu': [(578, 256, 606, 294)], 'Mino': [(802, 194, 840, 246)], 'Ise': [(714, 326, 760, 370)],
          'Owari': [(792, 298, 840, 342)], 'Tosa': [(258, 354, 308, 394)]},
    677: {'Echigo': [(180, 206, 250, 272)], 'Mutsu': [(480, 196, 532, 262)], 'Shinano': [(64, 286, 122, 364)], 'Kai': [(74, 438, 122, 486)], 'Hitachi': [(308, 462, 352, 510)], 'Sagami': [(170, 542, 218, 580)]},
    679: {'Echigo': [(330, 128, 400, 194)], 'Shinano': [(192, 204, 248, 282)], 'Mino': [(4, 334, 66, 396)], 'Kai': [(194, 352, 248, 402)], 'Suruga': [(144, 428, 178, 480)], 'Sagami': [(290, 474, 322, 520)]},
    681: {'Echizen': [(170, 166, 208, 218)], 'Omi': [(60, 204, 104, 232)], 'Mino': [(168, 232, 224, 282)], 'Shinano': [(386, 202, 444, 282)], 'Echigo': [(506, 124, 560, 192)], 'Owari': [(90, 368, 124, 414)],
          'Ise': [(40, 412, 70, 462)], 'Mikawa': [(174, 402, 216, 452)], 'Kai': [(422, 414, 466, 468)], 'Suruga': [(338, 442, 368, 478)], 'Sagami': [(486, 484, 520, 532)]},
    683: {'Tanba': [(258, 110, 302, 174)], 'Omi': [(344, 136, 380, 174)], 'Bizen': [(64, 198, 94, 240)], 'Settsu': [(178, 220, 214, 262)], 'Yamashiro': [(282, 208, 306, 246)], 'Ise': [(366, 262, 406, 324)],
          'Mino': [(468, 156, 522, 224)], 'Owari': [(450, 304, 496, 340)], 'Mikawa': [(524, 376, 556, 418)], 'Shinano': [(640, 198, 680, 282)]},
    685: {'Aki': [(328, 184, 384, 242)], 'Bizen': [(528, 254, 560, 298)], 'Izumo': [(480, 64, 518, 104)], 'Bungo': [(138, 254, 184, 292)], 'Tosa': [(206, 412, 268, 462)]},
    687: {'Hizen': [(92, 142, 140, 188)], 'Bungo': [(224, 190, 274, 242)], 'Satsuma': [(66, 338, 110, 374)], 'Aki': [(440, 158, 476, 212)], 'Tosa': [(394, 396, 456, 446)]},
    689: {'Omi': [(0, 54, 44, 108)], 'Mino': [(248, 100, 310, 182)], 'Ise': [(0, 198, 40, 248)], 'Owari': [(130, 186, 176, 242)], 'Mikawa': [(216, 238, 252, 272), (232, 282, 262, 312)], 'Shinano': [(342, 214, 400, 282)]},
    691: {'Echigo': [(388, 0, 448, 62)], 'Shinano': [(302, 134, 370, 214)], 'Mino': [(18, 302, 86, 384)], 'Kai': [(296, 340, 352, 408)], 'Mikawa': [(10, 478, 60, 534)], 'Suruga': [(264, 490, 304, 546)]},
    693: {'Echigo': [(270, 200, 330, 274)], 'Mutsu': [(406, 266, 458, 338)], 'Shinano': [(0, 342, 68, 410)], 'Kai': [(68, 598, 120, 640)], 'Hitachi': [(424, 586, 468, 638)]},
    695: {'Echigo': [(30, 90, 104, 174)], 'Mutsu': [(212, 186, 278, 250)], 'Hitachi': [(258, 442, 308, 510)]},
    697: {'Hizen': [(56, 158, 88, 176)], 'Satsuma': [(28, 266, 54, 304)], 'Bungo': [(126, 194, 154, 232)], 'Aki': [(264, 138, 302, 176)], 'Izumo': [(316, 114, 352, 144)], 'Bizen': [(358, 198, 390, 228)],
          'Tanba': [(440, 190, 474, 226)], 'Yamashiro': [(490, 206, 512, 242)], 'Omi': [(520, 180, 546, 212)], 'Echizen': [(592, 140, 626, 170)], 'Settsu': [(418, 252, 454, 282)], 'Ise': [(530, 268, 560, 308)],
          'Owari': [(584, 280, 614, 312)], 'Mikawa': [(588, 326, 618, 364)], 'Mino': [(626, 262, 654, 306)], 'Shinano': [(714, 220, 754, 266)], 'Kai': [(742, 304, 778, 342)], 'Suruga': [(722, 350, 754, 374)],
          'Sagami': [(792, 344, 824, 374)], 'Echigo': [(806, 118, 854, 164)], 'Mutsu': [(872, 138, 912, 190)], 'Hitachi': [(874, 278, 908, 320)], 'Tosa': [(274, 318, 302, 358)]},
    699: {'Hizen': [(146, 138, 202, 184)], 'Bungo': [(354, 206, 404, 266)], 'Satsuma': [(110, 454, 156, 512)]},
}
Y2 = 'Yama-\nshiro'
AT = {(671, 'Yamashiro'): (544, 205, 12, Y2), (671, 'Hitachi'): None, (697, 'Yamashiro'): (504, 222, 12, Y2), (697, 'Bungo'): (137, 203, 12), (697, 'Satsuma'): (39, 284, 12, 'Sat-\nsuma'),
      (697, 'Sagami'): (806, 356, 12), (697, 'Hizen'): (66, 164, 12), (673, 'Yamashiro'): (127, 240, 12, Y2), (673, 'Hitachi'): (640, 379, 12), (673, 'Omi'): (157, 196, 12), (675, 'Satsuma'): (49, 291, 12, 'Sat-\nsuma'),
      (675, 'Yamashiro'): (691, 238, 12, Y2), (683, 'Yamashiro'): (294, 228, 12, Y2), (683, 'Shinano'): (660, 243, 15, 'Shi-\nnano')}

def blur(a, s):
    """gaussian blur of a 2-D or 3-D float array"""
    r = max(1, int(s * 3)); k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * s * s)); k /= k.sum()
    for ax in (0, 1):
        q = np.pad(a, [(r, r) if i == ax else (0, 0) for i in range(a.ndim)], mode='constant'); o = np.zeros_like(a)
        for i, v in enumerate(k): o += v * (q[i:i + a.shape[0]] if ax == 0 else q[:, i:i + a.shape[1]])
        a = o
    return a
def grow(m, r):
    o = m.copy(); H, W_ = m.shape
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + 1:
                o[max(0, dy):H + min(0, dy), max(0, dx):W_ + min(0, dx)] |= m[max(0, -dy):H - max(0, dy), max(0, -dx):W_ - max(0, dx)]
    return o
def box(f, t): return tuple(map(int, ImageDraw.Draw(Image.new('L', (8, 8))).multiline_textbbox((0, 0), t, font=f, spacing=-2, align='center')))
class Map:
    def __init__(s, E, i):
        s.i, s.w = i, W[i]; s.src = np.frombuffer(bytes(E[i]), np.uint8).reshape(-1, s.w); s.h = s.src.shape[0]; s.d = s.src.copy()
        s.P = np.array(gfx.pal(E[i - 1]), float).reshape(4, 256, 3); s.p4 = s.P.transpose(1, 0, 2).reshape(256, 12)  # index -> the colours of all palettes
        c = s.P[0][s.src]; r, g, b = c[..., 0], c[..., 1], c[..., 2]; s.lum = c.mean(-1)
        s.road = (r > 210) & (g > 196) & (r - g < 24) | (g > r + 60) & (g > 190); s.water = (b > r + 8) & (b >= g - 12); s.dark = dark = (s.lum < 82) & (c.max(-1) - c.min(-1) < 26)
        s.red = (r > g) & ~s.water; s.bad = grow(s.road, 5) | grow(s.water | dark, 2); s.log = []
    def erase(s, boxes, t):
        s.log.append((t,)); n = [((s.red[b[1]:b[3], b[0]:b[2]] == k) & ~s.bad[b[1]:b[3], b[0]:b[2]]).sum() for k in (False, True) for b in boxes]; n = sum(n[:len(boxes)]), sum(n[len(boxes):])
        for k in (0, 1):
            if n[k] > .12 * sum(n): s.erase1(boxes, k == 1)  # letters may lie on a green and a red province
    def erase1(s, boxes, side):
        X0 = max(0, min(b[0] for b in boxes) - 45); Y0 = max(0, min(b[1] for b in boxes) - 45); X1 = min(s.w, max(b[2] for b in boxes) + 45); Y1 = min(s.h, max(b[3] for b in boxes) + 45)
        v = np.s_[Y0:Y1, X0:X1]; src = s.src[v]; lum = s.lum[v]; inb = np.zeros(src.shape, bool)
        for b in boxes: inb[b[1] - Y0:b[3] - Y0, b[0] - X0:b[2] - X0] = True
        red = s.red[v]; free = ~s.bad[v]; same = (blur((red == side).astype(float), 1) > .6) & free
        f = same.astype(float); sm = blur(lum * f, .7) / np.maximum(blur(f, .7), 1e-3)
        ok = same & ~inb; base = None
        for _ in range(4):  # ground = same province outside the letters; then again with the clean pixels between the strokes
            q = ok.astype(float); base = blur(lum * q, 9) / np.maximum(blur(q, 9), 1e-4); ink = inb & same & (sm < base - 6); ok = same & ~grow(ink, 2)
        ink = (grow(ink, 1) | grow(ink, 3) & (sm < base - 3)) & same & grow(inb, 2)
        good = same & ~grow(ink, 1); q = good.astype(float)[..., None]; col = s.p4[src]; low = blur(col * q, 5) / np.maximum(blur(q, 5), 1e-4); far = blur(col * q, 14) / np.maximum(blur(q, 14), 1e-4)
        low = np.where(blur(q, 5) > .03, low, far); hi = col - low
        cand = np.unique(src[good]); C = s.p4[cand]; out = s.d[v]; H, V = src.shape
        shifts = sorted(((dx, dy) for dx in range(-44, 45, 4) for dy in range(-44, 45, 4) if dx or dy), key=lambda q: q[0] ** 2 + q[1] ** 2)
        def cover(q): return sum(1 for y, x in pts if 0 <= y + q[1] < H and 0 <= x + q[0] < V and good[y + q[1], x + q[0]])
        pts = [tuple(a) for a in np.argwhere(ink)]; shifts.sort(key=lambda q: -cover(q) + (abs(q[0]) + abs(q[1])) * .3)
        for y, x in pts:
            z = low[y, x]
            for dx, dy in shifts:
                if 0 <= y + dy < H and 0 <= x + dx < V and good[y + dy, x + dx]: z = z + np.clip(hi[y + dy, x + dx], -14, 14); break
            out[y, x] = cand[((C - z) ** 2).sum(-1).argmin()]
    def write(s, boxes, t):
        if AT.get((s.i, t), 1) is None: return  # erased only
        side = s.red[boxes[0][1]:boxes[0][3], boxes[0][0]:boxes[0][2]].mean() > .5; now = s.P[0][s.d]; lum = now.mean(-1)
        cx = sum((b[0] + b[2]) / 2 for b in boxes) / len(boxes); cy = sum((b[1] + b[3]) / 2 for b in boxes) / len(boxes); area = max(max(b[3] - b[1], b[2] - b[0]) for b in boxes)
        top = min(24, max(15, round(area * .36))); at = AT.get((s.i, t)); t = at[3] if at and len(at) > 3 else t; hard = s.bad | (s.taken if hasattr(s, 'taken') else np.zeros_like(s.bad))
        edge = np.abs(blur((now[..., 0] - now[..., 1]), 1) ) < 3  # line between a red and a green province
        cost = hard * 6. + (s.red != side) * 3. + edge * .5; I = np.pad(cost.cumsum(0).cumsum(1), ((1, 0), (1, 0))); best = None
        for z in [at[2]] if at else range(top, 11, -1):
            f = ImageFont.truetype(ITAL, z * 4); b = box(f, t); tw, th = (b[2] - b[0]) // 4 + 2, (b[3] - b[1]) // 4 + 2
            R = [(min(s.w - tw, round(at[0] - tw / 2)), min(s.h - th, round(at[1] - th / 2)))] if at else [(x, y) for x in range(max(2, int(cx - tw / 2 - 34)), min(s.w - tw - 2, int(cx - tw / 2 + 35))) for y in range(max(2, int(cy - th / 2 - 34)), min(s.h - th - 2, int(cy - th / 2 + 35)))]
            for x, y in R:
                k = I[y + th, x + tw] - I[y, x + tw] - I[y + th, x] + I[y, x]; k = k * 1.5 + ((x + tw / 2 - cx) ** 2 + (y + th / 2 - cy) ** 2) ** .5 + (top - z) * 7
                if best is None or k < best[0]: best = (k, x, y, z, tw, th)
        k, x, y, z, tw, th = best; f = ImageFont.truetype(ITAL, z * 4); b = box(f, t); m = Image.new('L', ((tw + 4) * 4, (th + 4) * 4)); ImageDraw.Draw(m).multiline_text((8 - b[0], 8 - b[1]), t, 255, font=f, spacing=-2, align='center')
        m = np.asarray(m.resize((tw + 4, th + 4), Image.BOX), float) / 255; m = np.minimum(1, m * 1.15); near = np.s_[max(0, y - 60):y + 80, max(0, x - 60):x + tw + 60]; cands = [np.unique(s.src[near][~s.bad[near] & (s.red[near] == k)]) for k in (False, True)]
        for (j, i), a in np.ndenumerate(m):
            X, Y = x + i - 1, y + j - 1
            if a > .12 and 0 <= X < s.w and 0 <= Y < s.h and not (s.road[Y, X] or s.water[Y, X] or s.dark[Y, X]):
                cand = cands[int(s.red[Y, X])]; cand = cand if len(cand) else np.arange(256); C = s.p4[cand]
                s.d[Y, X] = cand[((C - s.p4[s.d[Y, X]] * (1 - a * .32)) ** 2).sum(-1).argmin()]
        if not hasattr(s, 'taken'): s.taken = np.zeros_like(s.bad)
        s.taken[max(0, y - 2):y + th + 2, max(0, x - 3):x + tw + 3] = True; s.log[-1] += (z, x + tw // 2, y + th // 2, round(k))
def draw(E, i):
    m = Map(E, i)
    for t, b in N[i].items(): m.erase(b, t)
    log = m.log; m.log = []
    for (t, b), l in zip(N[i].items(), log): m.log.append(l); m.write(b, t)
    return m
def init(E): global ENT; ENT = E
def job(i): m = draw(ENT, i); return i, m.d.tobytes(), m.log
def run(E, ids):
    from multiprocessing import Pool
    C = gfx.O + 'cache'; os.makedirs(C, exist_ok=True); me = open(os.path.abspath(__file__), 'rb').read(); name = {i: f'{C}/{i:04d}_{hashlib.sha1(me + E[i - 1] + E[i]).hexdigest()}' for i in ids}
    todo = [i for i in ids if not os.path.exists(name[i])]
    if todo:
        with Pool(max(1, min(6, (os.cpu_count() or 2) // 2)), init, (E,)) as pool:
            for i, d, log in pool.imap_unordered(job, todo):
                print(i, *log)
                with open(name[i] + '.tmp', 'wb') as f: f.write(d)
                os.replace(name[i] + '.tmp', name[i])
    return [(i, open(name[i], 'rb').read()) for i in ids]
def put(E):
    for i, d in run([bytes(e) for e in E], list(N)): assert len(d) == len(E[i]); E[i] = d
if __name__ == '__main__':
    E = gfx.load(); ids = [int(a) for a in sys.argv[1:]] or list(N); os.makedirs(gfx.O + 'maps', exist_ok=True); crops = []
    for i, d in run(E, ids):
        two = []
        for q in (E[i], d): im = Image.frombytes('P', (W[i], len(d) // W[i]), bytes(q)); im.putpalette([v for c in gfx.pal(E[i - 1])[:256] for v in c]); two.append(im.convert('RGB'))
        im.convert('RGB').resize((im.width * 2, im.height * 2), 0).save(f'{gfx.O}maps/{i}.png')
        for t, b in N[i].items():
            x = min(max(0, sum(q[0] + q[2] for q in b) // len(b) // 2 - 48), W[i] - 96); y = min(max(0, sum(q[1] + q[3] for q in b) // len(b) // 2 - 40), im.height - 80)
            c = Image.new('RGB', (388, 172)); [c.paste(q.crop((x, y, x + 96, y + 80)).resize((192, 160), 0), (k * 194, 12)) for k, q in enumerate(two)]; ImageDraw.Draw(c).text((2, 0), f'{i} {t}  x{x} y{y}', fill=(255, 255, 0)); crops.append(c)
    for n in range(0, len(crops), 36):  # sheet: every name, before | after
        S = Image.new('RGB', (4 * 392, 9 * 174)); [S.paste(c, (k % 4 * 392, k // 4 * 174)) for k, c in enumerate(crops[n:n + 36])]; S.save(f'{gfx.O}maps/sheet{n // 36}.png')
