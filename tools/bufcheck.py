"""bufcheck.py [--all] [ROM] : every arm9 call that copies a message of entry 704 into a fixed buffer (02050e74 / 02050e24: r1 = message, r3 = size) against the length of our English (longer text is cut off, seen in session 17).
Length = longest path through the message, colour codes 2 bytes, names 12, numbers 4. Calls with a computed message or size are listed as "?" with the instructions, for reading by hand."""
import os, re, struct, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tools')
import link, msg, tl, ndspy.rom
a = [x for x in sys.argv[1:] if x[0] != '-']
def entry(p): r = ndspy.rom.NintendoDSRom(open(p, 'rb').read()); return msg.split(link.unpack(r.files[r.filenames.idOf('media_m/res.bin')])[704])
EN, JP = entry(a[0] if a else R + '/build/kunitori_en.nds'), entry(R + '/kunitori.nds')
def longest(ms, i, seen=()):
    if i in seen or not 0 <= i < len(ms): return 0, b''
    code, strs = msg.parse(ms[i]); at = {}; p = 0
    for n, (o, _) in enumerate(code): at[p] = n; p += 1 + msg.OPS[o][1]
    memo = {}
    def go(n, depth=0):
        if n in memo or n >= len(code): return memo.get(n, (0, b''))
        memo[n] = (0, b''); o, x = code[n]
        if o == 0x18: return memo[n]
        if o == 8: r = go(at[struct.unpack('<H', x)[0]])
        else:
            r = go(n + 1)
            if o == 10: r = max(r, go(at[struct.unpack('<H', x)[0]]))
            t = strs[x] if o == 2 else b'<%s>' % x.hex().encode() if o == 3 else b''; w = len(t)
            if o == 3: w = tl.NUMW.get(x.hex(), tl.VARW)
            if o == 9: w, t = longest(ms, struct.unpack('<i', x)[0], seen + (i,))
            r = (r[0] + w, t + r[1])
        memo[n] = r; return r
    return go(0)
sys.setrecursionlimit(20000)
L = [l.split(None, 1) for l in open(R + '/work/arm9.lst').read().split('\n') if re.match(r'[0-9a-f]{8} ', l)]
ROM = ndspy.rom.NintendoDSRom(open(a[0] if a else R + '/build/kunitori_en.nds', 'rb').read()).arm9; OLD = open(R + '/work/arm9.bin', 'rb').read()
for l in L:                             # sizes patched by arm9.py CODE
    o = int(l[0], 16) - 0x2000000; w = struct.unpack_from('<I', ROM, o)[0] if o + 4 <= len(OLD) else 0
    if w != (struct.unpack_from('<I', OLD, o)[0] if o + 4 <= len(OLD) else 0) and w & 0xffff0f00 == 0xe3a00000: l[1] = f'mov      r{w >> 12 & 15}, #{w & 255:#x}'
def const(i, r, n=60):
    """value of register r before line i, or None + the instruction that sets it"""
    for k in range(i - 1, max(0, i - n), -1):
        t = L[k][1]
        if r in ('r0', 'r1', 'r2', 'r3', 'ip') and re.match(r'blx?\s', t): return None, 'after a call'
        m = re.match(r'(\w+)\s+(\w+), (.*)', t)
        if not m or m[2] != r or m[1][:3] in ('str', 'cmp', 'tst', 'cmn'): continue
        q = re.search(r'=0x(\w+)', m[3])
        if m[1] == 'ldr' and q: return int(q[1], 16), t
        if m[1] == 'mov':
            q = re.fullmatch(r'#(\w+)(?:, #(\d+))?', m[3].strip())
            if q: v = int(q[1], 0); s = int(q[2] or 0); return (v >> s | v << (32 - s)) & 0xffffffff if s else v, t
            if re.fullmatch(r'\w+', m[3].strip()): return const(k, m[3].strip())
        return None, t
    return None, 'not found'
bad = odd = n = 0
for i, (ad, t) in enumerate(L):
    if not re.match(r'bl\s+#0x20(50e74|50e24)$', t): continue
    n += 1; (m, mt), (z, zt) = const(i, 'r1'), const(i, 'r3')
    if m is None or z is None: odd += 1; print(f'? {ad} message {m if m is not None else mt!r} size {z if z is not None else zt!r}'); continue
    if m >= len(EN): print(f'? {ad} message {m} is not in 704, size {z}'); continue
    e, j = longest(EN, m), longest(JP, m); cut = e[0] > z - 1; bad += cut
    if cut or '--all' in sys.argv: print(f'{"CUT" if cut else "ok "} {ad} 704:{m} size {z}, English {e[0]}, Japanese {j[0]}: {e[1].decode("cp932")!r}')
print(n, 'calls,', bad, 'cut,', odd, 'to read by hand')
