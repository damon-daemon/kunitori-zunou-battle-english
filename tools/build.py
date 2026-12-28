"""Build build/kunitori_en.nds + .xdelta from tl/.  build.py [--pseudo | --ruler]
--pseudo: every untranslated Japanese block becomes Latin filler of the same width (layout / engine test).
--ruler : UI and bios (703, 704) become "MESSAGE>789012345..." rulers that are too long on purpose: read off how much a box shows.
          Story text: messages of 909 not yet translated get all their lines in ONE string (engine test)."""
import hashlib, os, re, struct, subprocess, sys
import arm9, draw, icons, link, maps, msg, names, tl
import ndspy.rom
R = tl.R; SHA1 = '49688a085a0c1591b3c650ee65e7b6dcd122016e'
RULER = ''.join(str(i % 10) for i in range(1, 60))
TITLE = "Kunitori Brain Battle\nNobunaga's Ambition\nKOEI"  # DS menu, all six languages
def crc16(d):
    c = 0xffff
    for b in d:
        c ^= b
        for _ in range(8): c = c >> 1 ^ (0xa001 if c & 1 else 0)
    return c
def banner(b):
    b = bytearray(b); assert b[:2] == b'\1\0' and struct.unpack_from('<H', b, 2)[0] == crc16(b[0x20:0x840]), 'unexpected banner'
    b[0x240:0x840] = TITLE.encode('utf-16le').ljust(256, b'\0') * 6; struct.pack_into('<H', b, 2, crc16(b[0x20:0x840])); return bytes(b)
def filler(jp, tag, ruler):
    out = []; t = tag + 'abcdefghijklmnopqrstuvwxyz' * 9
    for i, l in enumerate(jp.split('\n')):
        toks = [x[0] for x in tl.TOK.finditer(l)]; w = tl.width(re.sub(r'\{v....\}', '', l))
        if ruler: h = tag if i == 0 else f'{i}>'; w = 44 if '\n' in jp else max(24, w + 8); s = h + RULER[len(h):w]
        else: s = t[:w]
        out.append(''.join(x for x in toks if x[1] == 'v') + ''.join(x for x in toks if x[1:3] == 'c0') + (s if l else '') + ('{c}' if '{c}' in toks else ''))
    return '\n'.join(out)
def main():
    mode = 'pseudo' if '--pseudo' in sys.argv else 'ruler' if '--ruler' in sys.argv else 'en'
    raw = open(R + '/kunitori.nds', 'rb').read(); assert hashlib.sha1(raw).hexdigest() == SHA1, 'unexpected ROM'
    rom = ndspy.rom.NintendoDSRom(raw); fid = rom.filenames.idOf('media_m/res.bin'); res = rom.files[fid]
    E = link.unpack(res); assert link.pack(res, E) == res, 'LINK round trip'
    g = tl.game(E); en = tl.load(); bad = [(k, p) for k, v in en.items() for p in tl.problems(g, k, v)]
    if bad: sys.exit('\n'.join(f'{k}: {p}' for k, p in bad))
    done = 0
    for e, ms in g.msgs.items():
        out = []
        for m, d in enumerate(ms):
            try: code, strs = msg.parse(d)
            except msg.Bad: out.append(d); continue
            bl = tl.blocks(code); new = {}
            for b, r in enumerate(bl):
                k = f'{e}:{m}' + (f'/{b}' if len(bl) > 1 else '')
                if k not in g.jp: continue
                jp = g.jp[k]; t = en.get(k, en.get(g.lead(k)))
                if t is not None: t = tl.finish(jp, t); done += 1
                elif mode == 'pseudo' or mode == 'ruler' and e < 705: t = filler(jp, f'{e % 1000 if e > 704 else ""}{m}>', mode == 'ruler')
                elif mode == 'ruler' and e == 909: new[b] = [(2, f'{m} one\ntwo\nthree\nfour\nfive'.encode())] + [(2, b'')] * (r[1] - r[0] - 1); continue
                else: continue
                try: new[b] = tl.fit(t, r[1] - r[0])
                except ValueError as x: sys.exit(f'{k}: {x}')
            if new:
                ns = []; nc = []; at = {a: b for b, (a, _) in enumerate(bl)}; i = 0
                while i < len(code):
                    if i in at and at[i] in new: ops = new[at[i]]; i = bl[at[i]][1]
                    else: ops = [(2, strs[code[i][1]])] if code[i][0] == 2 else [code[i]]; i += 1
                    for o, a in ops:
                        if o == 2: nc.append((2, len(ns))); ns.append(a)
                        else: nc.append((o, a))
                n = msg.build(nc, ns); assert len(nc) == len(code); d = n
            out.append(d)
        E[e] = msg.join(out)
    names.put(E); draw.put(E); icons.put(E); maps.put(E); rom.arm9 = arm9.put(rom.arm9); rom.iconBanner = banner(rom.iconBanner)
    rom.files[fid] = link.pack(res, E); os.makedirs(R + '/build', exist_ok=True)
    o = R + '/build/kunitori_' + mode; open(o + '.nds', 'wb').write(rom.save())
    if mode == 'en': subprocess.run(['xdelta3', '-f', '-e', '-9', '-s', R + '/kunitori.nds', o + '.nds', o + '.xdelta'], check=True)
    print(done, 'blocks translated; res.bin', len(res), '->', len(rom.files[fid]), ';', o + '.nds', os.path.getsize(o + '.nds'))
if __name__ == '__main__': main()  # guard: draw.py starts worker processes
