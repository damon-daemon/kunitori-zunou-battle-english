"""Skill icons with Japanese in them (res.bin entry 20: 4 bpp, 32 icons of 288 bytes, icon n = skill n), redrawn in the icon's own palette indices. Chosen by the user (session 20).
28 Shout (was a kanji) -> "HA!"; 10 Empty Fort (small kanji) -> open gate.   put(E) is called by build.py; mock-up of the choices: work/gfx/skill_icon_mockup.png"""
POS = [(0, 0), (8, 0), (0, 8), (8, 8), (16, 0), (16, 8), (0, 16), (8, 16), (16, 16)]  # 9 tiles = sprites 16x16, 8x16, 16x8, 8x8; the picture is 18 x 20
def get(e, n):
    d = e[n * 288:n * 288 + 288]; g = [[0] * 24 for _ in range(24)]
    for t, (x, y) in enumerate(POS):
        for i in range(32): g[y + i // 4][x + i % 4 * 2:x + i % 4 * 2 + 2] = d[t * 32 + i] & 15, d[t * 32 + i] >> 4
    return g
def pack(g): return bytes(g[y + i // 4][x + i % 4 * 2] | g[y + i // 4][x + i % 4 * 2 + 1] << 4 for x, y in POS for i in range(32))
HA = '##.##..###..##', '##.##.##.##.##', '##.##.##.##.##', '#####.#####.##', '#####.#####.##', '##.##.##.##...', '##.##.##.##.##', '##.##.##.##.##'
GATE = 'eeeeeee', '2222222', '7e111e7', '7e111e7', '7e111e7', '7e111e7', '7e111e7', '7e222e7', 'eeeeeee'
def shout(g):
    for y in range(1, 19):
        for x in range(1, 17):  # light from the lower left, as in the original
            t = y - 9 + (9 - x) * .35; g[y][x] = 1 if t < -3 else 5 if t < 0 and (x + y) % 2 else 8 if t < 3 else 10 if t < 6 else 14
    ink = {(2 + x, 6 + y) for y, r in enumerate(HA) for x, c in enumerate(r) if c == '#'}
    for x, y in ink:
        for X in (x - 1, x, x + 1):
            for Y in (y - 1, y, y + 1):
                if 1 <= X <= 16: g[Y][X] = 5
    for x, y in ink: g[y][x] = 15
def fort(g):
    for y, r in enumerate(GATE): g[9 + y][1:8] = [int(c, 16) for c in r]
def put(E):
    e = bytearray(E[20])
    for n, f in ((28, shout), (10, fort)): g = get(e, n); assert pack(g) == e[n * 288:n * 288 + 288]; f(g); e[n * 288:n * 288 + 288] = pack(g)
    assert len(e) == len(E[20]); E[20] = bytes(e)
