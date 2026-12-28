"""Japanese strings in arm9.  arm9.py list [--all]  -> address, room (bytes incl. NUL), references, text
tl/arm9.txt: "@ADDRESS" + English lines (same style as tl/msg; %s / %d stay). put(arm9) writes them in place (build.py)."""
import os, re, struct, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = 0x02000000
SJ = re.compile(rb'(?:[\x81-\x9f\xe0-\xea\xf0][\x40-\x7e\x80-\xfc]|[\x20-\x7e\n]|[\xa6-\xdf]|\x01[\x02-\x09\xff])+\0')
def scan(d):
    """-> {address: (room, bytes)}: NUL-terminated strings with at least one double-byte character or 4 half-width kana (session 14), 4-byte aligned"""
    out = {}; o = 0xf0000
    while o < len(d) - 3:
        m = SJ.match(d, o)
        if m:
            s = m.group()[:-1]; e = m.end()
            while e < len(d) and e % 4 and d[e] == 0: e += 1
            if e % 4 == 0:
                if re.search(rb'[\x81-\x9f\xe0-\xea\xf0]|[\xa6-\xdf]{4}', s) or b'%s' in s: out[B + o] = (e - o, s)
                o = m.end() + 3 & ~3; continue
        o += 4
    return out
def refs(d):
    r = {}
    for o in range(0, len(d) - 3, 4):
        v = struct.unpack_from('<I', d, o)[0]
        if B + 0xf0000 <= v < B + len(d): r.setdefault(v, []).append(B + o)
    return r
def load():
    out = {}; k = None
    for l in open(R + '/tl/arm9.txt', encoding='utf8').read().rstrip('\n').split('\n'):
        if re.fullmatch(r'@[0-9a-f]{8}', l): k = int(l[1:], 16); assert k not in out, l; out[k] = []
        else: out[k].append(l)
    return {k: re.sub(rb'\{c(..)?\}', lambda m: b'\x01' + (bytes.fromhex(m[1].decode()) if m[1] else b'\xff'), '\n'.join(v).encode('ascii')) for k, v in out.items()}
# (address, old word, new word): code changes. 0201b270 = full name builder (surname + given name): rewritten, puts a space between the two
CODE = [(0x0201b270 + 4 * i, None, w) for i, w in enumerate((
    0xe280200c,  # add r2, r0, #12
    0xe1a03001,  # mov r3, r1
    0xe4d2c001,  # 1: ldrb ip, [r2], #1
    0xe35c0000,  # cmp ip, #0
    0x14c3c001,  # strbne ip, [r3], #1
    0x1afffffb,  # bne 1b
    0xe1530001,  # cmp r3, r1
    0x13a0c020,  # movne ip, #' '
    0x14c3c001,  # strbne ip, [r3], #1
    0xe4d0c001,  # 2: ldrb ip, [r0], #1
    0xe4c3c001,  # strb ip, [r3], #1
    0xe35c0000,  # cmp ip, #0
    0x1afffffb,  # bne 2b
    0xe0430001,  # sub r0, r3, r1
    0xe2400001,  # sub r0, r0, #1
    0xe12fff1e))] + [
    (0x0202e69c, 0xe3a00001, 0xe3a00000),      # speech bars: name left-aligned (was centred, long names covered the crest)
    (0x0202eac4, 0xe3a00001, 0xe3a00000),      # the same for the thin bars during the march (session 14)
    (0x020eb2d8, 0xe3a02010, 0xe3a02018), (0x020eb304, 0xe3a01010, 0xe3a01018),    # recruit screen: name buffer 16 -> 24 bytes (the next field is only used when there is no name)
    (0x02067ec0, 0x0a000032, 0xea000032),      # Organise screen: draw the skill text in one piece (it cut a 2-byte label out of "Atk:" -> "At::")
    (0x02023ad0, 0xe3a0b080, 0xe3a0b05c),      # campaign battle, top screen: the four goal lines start at x 92 (was 128; "Defeat Imagawa Yoshimoto" left the screen, 27 letters fit now)
    (0x02075dbc, 0xe3a01003, 0xe3a01000), (0x02075dcc, 0xe3a01034, 0xe3a01002),    # user name entry: opens on the ABC page (was hiragana), first key selected
    (0x020efee0, 0xebfd83e3, 0xe1a00000)]     # encyclopedia: do not show the kana reading (it stays in 703:256-511: the list sorts its tabs by it)
# VS banner (020390ac: snprintf "%s %s"; 28 letters for both names together): 02067ec4 (0x020390c4 jumps here, r0 = length) turns "Yamanaka Shikanosuke" into "Yamanaka S.":
# up to 14 letters never, over 17 always, between them only if both names have more than 28. 02067f60 (called at 0x020395d0) stores the battle object in 02067f6c, so that the first part finds the other officer.
# Both live in the Organise code that 02067ec0 now jumps over (02067ec4-02067f8c, 51 words, 43 used).
# Speech bar layouts: 24-byte records, x0 y0 x1 y1 first (0 name plate, 1 crest, 2 name, 3 portrait, 4 text band, 5 text, 6 pen, 7 all). 020f62c0 = one-line march bar, 020f6380 = two-line bar.
# English needs two lines in about 500 of the march lines: the march bar gets the two-line shape, 12 px lower so that it ends at the same place; name plates of both reach x 192 (20 letters).
def bar(d):
    for t, y, old in ((0x020f62c0, 12, 142), (0x020f6380, 0, 116)):
        assert struct.unpack_from('<4h', d, t - B) [1] == old, hex(t)
        for k, (x0, y0, x1, y1) in enumerate(((-8, 116, 192, 132), (48, 116, 64, 132), (64, 118, 184, 130), (8, 120, 40, 160), (0, 132, 256, 166), (48, 136, 228, 162), (236, 144, 252, 160), (0, 116, 256, 166))):
            struct.pack_into('<4h', d, t - B + 24 * k, x0, y0 + y, x1, y1 + y)
    # Speech on the battlefield (0203845c lower, 0203850c upper speaker; portraits 40 px high at y 104 / 4): band, text. One line -> two lines, growing towards the middle of the portrait.
    for t, old, r in ((0x020f65a0, (0, 124, 256, 144), (0, 112, 256, 144)), (0x020f65b8, (48, 128, 227, 140), (48, 116, 228, 140)), (0x020f65d0, (0, 4, 256, 24), (0, 4, 256, 36)), (0x020f65e8, (28, 8, 208, 20), (28, 8, 208, 32))):
        assert struct.unpack_from('<4h', d, t - B) == old, hex(t)
        struct.pack_into('<4h', d, t - B, *r)
CODE += [(0x020390c4, 0xe3a02000, 0xeb00bb7e), (0x020395d0, 0xe3a08000, 0xeb00ba62)] + [(0x02067ec4 + 4 * i, None, w) for i, w in enumerate((
    0xe350000e, 0xda000022, 0xe3500011, 0xca000018, 0xe59f3090, 0xe5932b68, 0xe2833a01, 0xe5933494,
    0xe592200c, 0xe1520004, 0x1a000002, 0xe3530000, 0x0a000017, 0xe593200c, 0xe3a03000, 0xe7d2c003,
    0xe35c0000, 0x12800001, 0x12833001, 0x1afffffa, 0xe282200c, 0xe3a03000, 0xe7d2c003, 0xe35c0000,
    0x12800001, 0x12833001, 0x1afffffa, 0xe350001b, 0xda000007, 0xe28d10d0, 0xe4d12001, 0xe3520020,
    0x1afffffc, 0xe3a0202e, 0xe5c12001, 0xe3a02000, 0xe5c12002, 0xe3a02000, 0xe12fff1e, 0xe58f5004,
    0xe3a08000, 0xe12fff1e, 0x00000000))]
# Message buffers too small for English (tools/bufcheck.py): new sizes inside the same stack frames (session 17).
CODE += [
    (0x02047a54, 0xe3a03010, 0xe3a03014),      # court rank (the last 4 bytes are the pushed r3)
    (0x02051410, 0xe3a03006, 0xe3a03008),      # "Neutral" (frame 8)
    (0x0206824c, 0xe28d0094, 0xe28d0034),
    (0x02068254, 0xe3a0200c, 0xe3a02020),      # card name: the 32-byte buffer at sp+0x34, cleared again right after the drawing
    (0x02068260, 0xe28d2094, 0xe28d2034),
    (0x02068268, 0xe3a0300c, 0xe3a03020),
    (0x02068278, 0xe28d0094, 0xe28d0034),
    (0x0206b21c, 0xe3a03018, 0xe3a0301c),      # army organised by the adviser (the last 4 bytes are the pushed r3)
    (0x0206eed4, 0xe3a0301d, 0xe3a03020),      # "Choose a castle to strengthen"
]
# Labels: draw call (its "ldr r2/r3, =pair") -> new (x, y). Originals: tools/labelpos.py 2023a78 2025400.
# The pairs live in the words of the removed "Str." draw call (02024fcc-02024fe8); the game's own tables are refilled at run time.
MOVE = [  # officer window: 48 + 20 letters = 168 for the full name; skill names end at 150 (13 letters)
    (0x020252b4, 2, 160, 130),                              # space window: Yield
    (0x020250a0, 3, 170, 122), (0x02025024, 2, 190, 124), (0x02025044, 2, 204, 124), (0x0202507c, 2, 212, 124),     # troop icon, strength, "/", max
    (0x02024f5c, 2, 153, 148)]                              # Cl
def adr(at, reg, to):
    n = to - at - 8; op = 0xe28f0000 if n >= 0 else 0xe24f0000; n = abs(n)
    for rot in range(16):
        v = (n << 2 * rot | n >> 32 - 2 * rot) & 0xffffffff if rot else n
        if v < 256: return op | reg << 12 | rot << 8 | v
    raise ValueError(hex(at))
def put(d):
    """arm9 bytes -> arm9 bytes. A string that fits stays where it was; longer ones move into the slots those left free, all pointers follow."""
    d = bytearray(d); S = scan(bytes(d)); r = refs(d); en = load(); move = []; free = []; home = {}
    conv = re.compile(rb'%[0-9]*l*[a-z]')
    for a, t in en.items():
        if a not in S: sys.exit(f'arm9.txt @{a:08x}: no string there')
        room, old = S[a]
        if conv.findall(old) != conv.findall(t): sys.exit(f'arm9.txt @{a:08x}: %-codes differ')
        d[a - B:a - B + room] = bytes(room)
        if t in home and a in r: free.append([a, room]); move.append((a, t))      # identical strings are stored once
        elif len(t) < room: home[t] = a; d[a - B:a - B + len(t)] = t; u = len(t) + 4 & ~3; free.append([a + u, room - u])
        else:
            if a not in r: sys.exit(f'arm9.txt @{a:08x}: too long and no pointer to move')
            move.append((a, t)); free.append([a, room])
    free.sort(); j = []
    for a, n in free:
        if j and j[-1][0] + j[-1][1] == a: j[-1][1] += n
        elif n: j.append([a, n])
    for a, t in sorted(move, key=lambda x: -len(x[1])):
        if t in home:
            for x in r[a]: struct.pack_into('<I', d, x - B, home[t])
            continue
        n = len(t) + 4 & ~3; f = min((x for x in j if x[1] >= n), key=lambda x: x[1], default=None)
        if not f: sys.exit(f'arm9.txt @{a:08x}: no free room for {n} bytes')
        d[f[0] - B:f[0] - B + len(t)] = t
        for x in r[a]: struct.pack_into('<I', d, x - B, f[0])
        home[t] = f[0]; f[0] += n; f[1] -= n
    struct.pack_into('<I', d, 0x02024fc8 - B, 0xea000007)      # b 02024fec
    for i, (at, reg, x, y) in enumerate(MOVE):
        to = 0x02024fcc + 4 * i; struct.pack_into('<2h', d, to - B, x, y); struct.pack_into('<I', d, at - B, adr(at, reg, to))
    bar(d)
    for a, old, new in CODE:
        assert old is None or struct.unpack_from('<I', d, a - B)[0] == old, hex(a)
        struct.pack_into('<I', d, a - B, new)
    print(f'arm9: {len(en)} strings, {len(move)} moved, {sum(x[1] for x in j)} bytes still free'); return bytes(d)
if __name__ == '__main__':
    d = open(R + '/work/arm9.bin', 'rb').read(); r = refs(d); n = 0
    for a, (room, s) in scan(d).items():
        try: t = s.decode('cp932')
        except UnicodeDecodeError: continue
        if a not in r and '--all' not in sys.argv: continue
        n += 1; print(f'{a:07x} {room:3} {len(r.get(a, []))} {t!r}')
    print(n)
