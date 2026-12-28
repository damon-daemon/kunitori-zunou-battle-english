"""Review view of a worker chunk: review.py NN  -> Japanese (joined) then English, "|" between pages; flags: ORPHAN last page of one short line, SHORT line that the next word would still fit in, LONG text."""
import re, sys
import tl
R = tl.R; n = sys.argv[1]; en = tl.read(f'{R}/work/pack/en{n}.txt'); k = None; jp = {}; head = {}
for l in open(f'{R}/work/pack/jp{n}.txt', encoding='utf8').read().split('\n'):
    if l.startswith('@'): k = l[1:]; jp[k] = []; head[k] = h; h = ''
    elif l.startswith('#'): h = l.strip('# -=')
    elif k: jp[k].append(l)
miss = [x for x in jp if x not in en]; extra = [x for x in en if x not in jp]
print('missing', miss, 'extra', extra)
for k in jp:
    if k not in en: continue
    if head[k]: print(f'[{head[k]}]')
    ls = en[k].split('\n'); f = []
    if len(ls) > 3 and len(ls) % 3 == 1 and len(ls[-1]) < 16: f.append('ORPHAN')
    if any(a and b and len(a) + 1 + len(b.split()[0]) <= 24 and not re.search(r'[.!?,"]$', a) for a, b in zip(ls, ls[1:])): f.append('SHORT')
    if any(not l and (i % 3 == 0 or i % 3 == 1 and i + 1 < len(ls) and ls[i + 1]) for i, l in enumerate(ls)): f.append('BLANK-TOP')
    if len(ls) > 1.6 * len([x for x in jp[k] if x]) + 1: f.append('LONG')
    print(k.split(':')[1], ''.join(x.strip() for x in jp[k]), ' '.join(f and ['<<' + ' '.join(f) + '>>']))
    print('   ', ' | '.join(' / '.join(ls[i:i + 3]) for i in range(0, len(ls), 3)))
