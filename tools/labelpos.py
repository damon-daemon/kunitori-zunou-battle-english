"""Label positions that a function sets up at its first run (mov / strh with constants).  labelpos.py START END  (straight-line simulation)
Prints: address of the (x, y) pair, x, y.  To move ONE label: arm9.py MOVE (points the draw call at another pair)."""
import re, sys, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def run(a, b):
    r = {}; m = {}
    for l in open(R + '/work/arm9.lst'):
        x = re.match(r'([0-9a-f]{8})\s+(\S+)\s+(.*)', l)
        if not x or not a <= int(x[1], 16) < b: continue
        op, s = x[2], x[3]
        if q := re.match(r'(\w+), \[pc.*=0x(\w+)', s): r[q[1]] = int(q[2], 16)
        elif op == 'mov' and (q := re.match(r'(\w+), #(\S+)', s)): r[q[1]] = int(q[2], 0)
        elif op == 'mvn' and (q := re.match(r'(\w+), #(\S+)', s)): r[q[1]] = ~int(q[2], 0)
        elif op == 'mov' and (q := re.match(r'(\w+), (\w+)$', s)): r[q[1]] = r.get(q[2])
        elif op in ('add', 'sub') and (q := re.match(r'(\w+), (\w+), #(\S+)', s)): r[q[1]] = None if r.get(q[2]) is None else r[q[2]] + int(q[3], 0) * (1 if op == 'add' else -1)
        elif op == 'strh' and (q := re.match(r'(\w+), \[(\w+)(?:, #(\S+))?\]', s)):
            if r.get(q[2]) is not None: m[r[q[2]] + int(q[3] or '0', 0)] = r.get(q[1])
        elif q := re.match(r'(\w+),', s): r.pop(q[1], None)
    return m
if __name__ == '__main__':
    m = run(int(sys.argv[1], 16), int(sys.argv[2], 16))
    for a in sorted(m):
        if a % 4 == 0: print(f'{a:07x} {m[a]} {m.get(a + 2)}')
