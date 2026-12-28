"""Calls of the game's printf / string copy functions with the literal arguments that can be read off (r1 size, r2 format...).  fmtcalls.py TARGET..."""
import re, sys
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); d = open(R + '/work/arm9.bin', 'rb').read(); B = 0x02000000
L = open(R + '/work/arm9.lst').read().split('\n')
def s(a):
    o = a - B
    if not 0 <= o < len(d): return hex(a)
    b = d[o:d.index(b'\0', o)]
    try: return repr(b.decode('cp932')) if b and a > 0x020f0000 else hex(a)
    except UnicodeDecodeError: return hex(a)
for t in sys.argv[1:]:
    n = 0; print('==', t)
    for i, l in enumerate(L):
        if re.search(r'\bbl\w*\s+#0x0?%x$' % int(t, 16), l):
            n += 1; r = {}
            for k in L[max(0, i - 14):i]:
                m = re.match(r'\S+\s+(\S+)\s+(r[0-3]), (.*)', k)
                if m:
                    x = re.search(r'=0x(\w+)', m[3]); r[m[2]] = s(int(x[1], 16)) if x else m[3]
                if re.search(r'\bblx?\s', k): r = {}
            print(l.split()[0], ' '.join(f'{a}={b}' for a, b in sorted(r.items())))
    print(n, 'calls')
