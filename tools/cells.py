"""Nitro pictures (NCLR + NCGR [+ NCER cells | NSCR screens]) -> work/gfx/nitro.  cells.py"""
import os, struct
import link
from gfx import M, O, pal, pixels
from PIL import Image, ImageDraw
def blocks(d):
    p = struct.unpack_from('<H', d, 12)[0]; out = {}
    for _ in range(struct.unpack_from('<H', d, 14)[0]):
        n = struct.unpack_from('<I', d, p + 4)[0]; out[d[p:p + 4]] = d[p + 8:p + n]; p += n
    return out
def nclr(d):
    b = blocks(d)[b'TTLP']; n, o = struct.unpack_from('<2I', b, 8); return pal(b[o:o + (n if n <= len(b) - o else len(b) - o)])
def ncgr(d):
    """-> bpp, tile data, header (h, w in tiles, mapping, linear)"""
    b = blocks(d)[b'RAHC']; h, w, dep, m, lin, n, o = struct.unpack_from('<HHIIIII', b, 0); return (8 if dep == 4 else 4), b[o:o + n], (h, w, m, lin)
SZ = {(0,0):(8,8),(0,1):(16,16),(0,2):(32,32),(0,3):(64,64),(1,0):(16,8),(1,1):(32,8),(1,2):(32,16),(1,3):(64,32),(2,0):(8,16),(2,1):(8,32),(2,2):(16,32),(2,3):(32,64)}
def ncer(d):
    b = blocks(d)[b'KBEC']; n, attr, o, m = struct.unpack_from('<HHII', b, 0); st = 16 if attr & 1 else 8; base = o + n * st; out = []
    for i in range(n):
        k, _, q = struct.unpack_from('<HHI', b, o + i * st); obs = []
        for j in range(k):
            a0, a1, a2 = struct.unpack_from('<3H', b, base + q + 6 * j)
            y = a0 & 255; x = a1 & 511; y -= 256 * (y > 127); x -= 512 * (x > 255); obs.append((x, y, *SZ[a0 >> 14, a1 >> 14], a2 & 1023, a2 >> 12, a1 >> 12 & 1 if not a0 & 256 else 0, a1 >> 13 & 1 if not a0 & 256 else 0))
        out.append(obs)
    return out, m
def paste(im, src, P, x, y, trans=True):
    for v in range(src[1]):
        for u in range(src[0]):
            c = src[2][v * src[0] + u]
            if c or not trans: im.putpixel((x + u, y + v), P[(c + src[3]) % len(P)])
def draw_cells(cer, cgr, clr):
    cells, m = ncer(cer); bpp, data, (h, w, mp, lin) = ncgr(cgr); P = nclr(clr); ims = []
    print('   cells', len(cells), 'bpp', bpp, 'data', len(data), 'h,w,map,lin', h, w, hex(mp), lin, 'mapmode', m)
    for obs in cells:
        if not obs: ims.append(None); continue
        x0 = min(o[0] for o in obs); y0 = min(o[1] for o in obs); x1 = max(o[0] + o[2] for o in obs); y1 = max(o[1] + o[3] for o in obs)
        im = Image.new('RGB', (x1 - x0, y1 - y0), (90, 90, 160))
        for x, y, ow, oh, t, pn, hf, vf in reversed(obs):
            n = ow * oh * bpp // 8; a = t * (32 << m if m < 4 else 32)
            if lin & 1 and w != 0xffff: # linear bitmap: tile number -> position
                tw = w; px = t * (32 << (m if m < 4 else 0)) // (bpp * 8); tx, ty = px % tw * 8, px // tw * 8; W = w * 8; row = data if bpp == 8 else bytes(q for b in data for q in (b & 15, b >> 4))
                pix = b''.join(row[(ty + r) * W + tx:(ty + r) * W + tx + ow].ljust(ow, b'\0') for r in range(oh))
            else: pix = pixels(data[a:a + n].ljust(n, b'\0'), bpp, ow, 1)
            if hf: pix = b''.join(pix[r * ow:r * ow + ow][::-1] for r in range(oh))
            if vf: pix = b''.join(pix[r * ow:r * ow + ow] for r in range(oh - 1, -1, -1))
            paste(im, (ow, oh, pix, 0 if bpp == 8 else pn * 16), P, x - x0, y - y0)
        ims.append(im)
    return ims
def sheet(ims, out, W=1000):
    x = y = rh = 0; pos = []
    for i, im in enumerate(ims):
        if im is None: continue
        if x + im.width > W and x: x = 0; y += rh + 13; rh = 0
        pos.append((i, im, x, y)); x += max(im.width, 18) + 4; rh = max(rh, im.height)
    S = Image.new('RGB', (W, y + rh + 13), (60, 0, 60)); D = ImageDraw.Draw(S)
    for i, im, x, y in pos: D.text((x, y), str(i), fill=(255, 255, 0)); S.paste(im, (x, y + 11))
    S.save(out)
def tiles(cgr, clr, w=None):
    bpp, data, (h, tw, mp, lin) = ncgr(cgr); P = nclr(clr); w = w or (tw * 8 if tw != 0xffff else 256)
    p = pixels(data, bpp, w, not lin & 1); im = Image.new('RGB', (w, len(p) // w)); im.putdata([P[c % len(P)] for c in p[:w * im.height]]); return im
if __name__ == '__main__':
    os.makedirs(O + 'nitro', exist_ok=True); E = link.unpack(open(M + 'res.bin', 'rb').read())
    for i, e in enumerate(E[:703]):
        if e[:4] != b'RGCN': continue
        print(i, ncgr(e)[0], ncgr(e)[2], len(ncgr(e)[1]))
        tiles(e, E[i + 1]).save(f'{O}nitro/{i:04d}_tiles.png')
        if E[i - 1][:4] == b'RECN': sheet(draw_cells(E[i - 1], e, E[i + 1]), f'{O}nitro/{i:04d}_cells.png')
