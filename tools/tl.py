"""Translator text. A block = an unbroken run of print ops (STR / VAR, both 3 bytes, so they may be reordered); most messages are one block.
  tl.py show ENTRY[:FROM[-TO]] ...   Japanese blocks still to translate (--all: every block, with our English)
  tl.py check [FILE...]              validate tl/msg/*.txt or the given files (nothing written)
  tl.py add FILE...                  validate worker files, then merge them into tl/msg/NNNN.txt
  tl.py stats
Format (tl/msg/NNNN.txt, English only):
  @909:7        ENTRY:MESSAGE, or ENTRY:MESSAGE/BLOCK when a message has several blocks
  Text          one line = one line on the screen; empty lines are kept (pages in 909+ = 3 lines); a last line break only if the original ends with one
  {v0011} = variable (name / number), {c08} colour, {c} default colour: keep each one, any order is fine for {v}.
  {sp} = a space at the end of a line (other trailing spaces are dropped).
Identical Japanese blocks are shown once; the English goes to all copies unless a copy has its own block."""
import collections, glob, os, re, struct, sys
import link, msg
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = [703, 704] + list(range(773, 1042, 2))
TOK = re.compile(r'\{(v[0-9a-f]{4}|c(?:[0-9a-f]{2})?)\}')
GAIJI = {'\ue000\ue001\ue002': '長宗我部', '\ue004\ue005\ue006': '五右衛門', '\ue003\ue001\ue002': '香宗我部', '\ue007\ue008\ue009': 'フロイス'}
SOFT = []     # label warnings of the last problems() calls
GID = {6: ['長宗我部', '元親'], 51: ['香宗我部', '親泰'], 52: ['長宗我部', '信親'], 166: ['石川', '五右衛門'], 226: ['ルイス', 'フロイス']}
VARW = 12     # assumed width of an inserted name
NUMW = {'0000': 4, '0400': 3, '0014': 3, '0024': 3, '0034': 3, '0044': 5}     # variables that are numbers in 704
def limit(e, m, jp):
    """-> (max characters per line, max lines or None)"""
    if e == 703: return (40, 6) if m < 256 else (0, 1)
    if e > 704: return 30, None
    w = max([width(l) for l in jp.split('\n')] + [1]); n = len(jp.rstrip('\n').split('\n'))
    if m >= 730: return 38, n                   # help pages: the window sizes itself to the text, 44 is too wide (seen)
    if 103 <= m <= 112 and (n > 1 or w > 14): return 28, n     # space panel on the top screen (29 touches the frame, seen)
    if 492 <= m <= 499: return 21, 1            # victory conditions: 128 px on the top screen (seen)
    if 192 <= m <= 491: return 30, max(n, 2)    # battle lines: portrait box as in the story
    if n > 1 or w > 14: return (38 if m >= 500 else 30), n     # popups also size themselves (28 seen)
    return w, n
def soft(e, m, jp): return e == 704 and limit(e, m, jp)[0] <= 14     # short labels: real room not measured yet -> warning only
def width(l):
    l = re.sub(r'\{c..\}|\{c\}', '', l); n = sum(NUMW.get(x, VARW) for x in re.findall(r'\{v(....)\}', l)); l = re.sub(r'\{v....\}', '', l)
    return n + sum(1 if ord(c) < 0x80 or 0xff61 <= ord(c) <= 0xff9f else 2 for c in l)
def blocks(code):
    """-> [(start, end)] op index ranges of STR / VAR runs, cut at jump targets"""
    pos = []; p = 0
    for o, _ in code: pos.append(p); p += 1 + msg.OPS[o][1]
    tg = {struct.unpack('<H', a)[0] for o, a in code if o in (8, 10)}; out = []; s = None
    for i, (o, _) in enumerate(code):
        if s is not None and (o not in (2, 3) or pos[i] in tg): out.append((s, i)); s = None
        if s is None and o in (2, 3): s = i
    return [(a, b) for a, b in out if any(code[i][0] == 2 for i in range(a, b))]
def dec(b):
    t = b.replace(b'\x01\xff', b'{c}'); t = re.sub(rb'\x01([\x02-\x09])', lambda m: b'{c%02x}' % m[1][0], t); return t.decode('cp932')
def text(code, strs, r):
    return ''.join(dec(strs[a]) if o == 2 else '{v%s}' % a.hex() for o, a in code[r[0]:r[1]])
def fit(en, slots):
    """English -> exactly `slots` ops [(op, bytes)]. Colours get their own string, as in the original; lines are merged only when slots run out."""
    out = []
    for i, t in enumerate(TOK.split(en)):
        if i % 2 and t[0] == 'v': out.append((3, bytes.fromhex(t[1:])))
        elif i % 2: out.append((2, b'\x01' + (bytes.fromhex(t[1:]) or b'\xff')))
        else: out += [(2, l.encode('cp932')) for l in re.findall(r'[^\n]*\n+|[^\n]+', t)]
    for col in (0, 1):                      # second pass: colours inside a string (the original does it too, 704:479)
        i = len(out) - 1
        while len(out) > slots and i > 0:
            if out[i][0] == out[i - 1][0] == 2 and (col or b'\x01' not in out[i][1] + out[i - 1][1]): out[i - 1:i + 1] = [(2, out[i - 1][1] + out[i][1])]
            i -= 1
    if len(out) > slots: raise ValueError(f'too many pieces: {len(out)} for {slots} slots')
    return out + [(2, b'')] * (slots - len(out))
class Game:
    def __init__(s, E):
        s.msgs = {}; s.jp = collections.OrderedDict(); s.first = {}
        for e in FILES:
            s.msgs[e] = ms = msg.split(E[e])
            for m, d in enumerate(ms):
                if e == 703 and m >= 256: continue            # kana readings: see notes
                try: code, strs = msg.parse(d)
                except msg.Bad: continue
                bl = blocks(code)
                for b, r in enumerate(bl):
                    t = text(code, strs, r)
                    if not re.search('[^\x00-\x7f]', t): continue
                    k = f'{e}:{m}' + (f'/{b}' if len(bl) > 1 else ''); s.jp[k] = t; s.first.setdefault((e == 703, e == 704, t), k)
    def lead(s, k): e = int(k.split(':')[0]); return s.first[(e == 703, e == 704, s.jp[k])]
def read(path):
    out = collections.OrderedDict(); k = None
    for n, l in enumerate(open(path, encoding='utf8').read().split('\n'), 1):
        if re.fullmatch(r'@\d+:\d+(/\d+)?', l.strip()):
            k = l.strip()[1:]
            if k in out: raise SystemExit(f'{path}:{n}: {k} twice')
            out[k] = []
        elif l.startswith(('#', '@')): 
            if l[0] == '@': raise SystemExit(f'{path}:{n}: bad key {l}')
        elif k: out[k].append(l.rstrip().replace('{sp}', ' '))
        elif l.strip(): raise SystemExit(f'{path}:{n}: text before the first @key')
    return {k: '\n'.join(v).rstrip('\n') for k, v in out.items()}
def finish(jp, en): return en + '\n' * (len(jp) - len(jp.rstrip('\n')))
def problems(g, k, en):
    if k not in g.jp: return ['unknown key']
    jp = g.jp[k]; e, m = [int(x) for x in k.split('/')[0].split(':')]; out = []; w, n = limit(e, m, jp)
    if not en.strip(): return ['empty']
    a, b = [collections.Counter(TOK.findall(t)) for t in (jp, en)]
    if a != b: out.append(f'codes differ: {dict(a)} / {dict(b)}')
    bad = set(re.findall(r'[^\n -~]', en))
    if bad: out.append('not ASCII: ' + ' '.join(sorted(bad)))
    if '{' in TOK.sub('', en): out.append('bad {code}')
    ls = en.split('\n'); over = [f'{width(l)} > {w}: {l}' for l in ls if width(l) > w]
    if soft(e, m, jp): SOFT.extend(f'@{k}: {x}' for x in over)
    else: out += over
    if n and len(ls) > n: out.append(f'{len(ls)} lines > {n}')
    code, _ = msg.parse(g.msgs[e][m]); r = blocks(code)[int(k.split('/')[1]) if '/' in k else 0]
    try: fit(finish(jp, en), r[1] - r[0])
    except ValueError as x: out.append(str(x))
    return out
def game(E=None): return Game(E or link.unpack(open(R + '/work/fs/media_m/res.bin', 'rb').read()))
def load():
    d = {}
    for f in sorted(glob.glob(R + '/tl/msg/*.txt')): d.update(read(f))
    return d
def order(k): return [int(x) for x in re.split('[:/]', k)]
def names():
    """Japanese -> English, longest first (work/names/*: glossary_seed.py, names.py export)"""
    import json
    def j(p): return json.load(open(R + p))
    d = {}
    for x, e in zip(j('/work/names/officers.json'), j('/tl/names/officers.json')):
        jp = [t for t in x['jp']]
        if x['id'] in GID: jp = GID[x['id']]
        d[''.join(jp)] = ' '.join(e['en'])
        if jp[0] != '千': d.setdefault(jp[0], e['en'][0])
        if len(jp[1]) > 1: d.setdefault(jp[1], e['en'][1])
    for x, e in zip(j('/work/names/places.json'), j('/tl/names/places.json')):
        if x: d.setdefault(x, e.get('full', e['en']) + (' Castle' if x[-1] == '城' else ''))
    return sorted(d.items(), key=lambda x: -len(x[0]))
def main():
    cmd, args = sys.argv[1], sys.argv[2:]; g = game(); tl = load()
    if cmd == 'show':
        al = '--all' in args; seen = ''
        for a in args:
            if a[0] == '-': continue
            m = re.fullmatch(r'(\d+)(?::(\d+)(?:-(\d+))?)?', a); e = int(m[1]); lo = int(m[2] or 0); hi = int(m[3] or m[2] or 10**6)
            for k, t in g.jp.items():
                o = order(k)
                if o[0] != e or not lo <= o[1] <= hi or not al and (g.lead(k) != k or k in tl): continue
                for x, y in GAIJI.items(): t = t.replace(x, y)
                w, n = limit(o[0], o[1], t); print(f'@{k}' + ('' if e > 704 else f'   # {"label, about" if soft(o[0], o[1], t) else "max"} {w} x {n}')); print(t.rstrip('\n')); seen += t.replace('\n', '') + '\n'
                if al and (k in tl or g.lead(k) in tl): print('  = ' + tl.get(k, tl.get(g.lead(k))).replace('\n', '\n    '))
        hit = []
        for x, y in names():
            if x in seen: hit.append(f'{x} {y}'); seen = seen.replace(x, '#')
        if hit: print('\n# NAMES: ' + ' / '.join(hit))
    elif cmd in ('check', 'add'):
        fs = args or sorted(glob.glob(R + '/tl/msg/*.txt')); bad = 0; new = {}
        for f in fs:
            for k, en in read(f).items():
                p = problems(g, k, en); bad += bool(p); new[k] = en
                for x in p: print(f'{os.path.basename(f)} @{k}: {x}')
        for x in SOFT: print('label wider than the Japanese (ok if short):', x)
        print(len(new), 'blocks,', bad, 'with problems')
        if bad: sys.exit(1)
        if cmd == 'add':
            by = collections.defaultdict(dict)
            for k, v in new.items(): by[order(k)[0]][k] = v
            for e, d in by.items():
                p = f'{R}/tl/msg/{e:04d}.txt'; old = read(p) if os.path.exists(p) else {}; old.update(d)
                open(p, 'w', encoding='utf8').write(re.sub(r' (?=\n)', '{sp}', '\n'.join(f'@{k}\n{old[k]}' for k in sorted(old, key=order)) + '\n'))
    elif cmd == 'stats':
        c = collections.defaultdict(lambda: [0, 0, 0, 0])
        for k, t in g.jp.items():
            if g.lead(k) != k: continue
            x = c[order(k)[0]]; x[0] += 1; x[1] += len(t); x[3] += t.rstrip('\n').count('\n') + 1; x[2] += k in tl
        for e, x in c.items(): print(e, f'{x[2]}/{x[0]} blocks, {x[1]} characters, {x[3]} lines')
        print('total', *[sum(x[i] for x in c.values()) for i in (2, 0, 1, 3)])
if __name__ == '__main__': main()
