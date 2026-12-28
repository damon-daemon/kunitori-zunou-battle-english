"""Worker packs for the scenes: work/pack/jpNN.txt = Japanese blocks still to translate, with speaker headers (speakers.py) and the names in the chunk.
CLI: pack.py [LINES per chunk, 500] FIRST-LAST   (text entries; a chapter is never cut). Workers write work/pack/enNN.txt"""
import contextlib, glob, io, json, os, re, sys
import link, speakers, tl
R = tl.R
def main():
    size = int(sys.argv[1]); lo, hi = map(int, sys.argv[2].split('-')); g = tl.game(); done = tl.load()
    E = link.unpack(open(R + '/work/fs/media_m/res.bin', 'rb').read())
    off = [' '.join(x['en']) for x in json.load(open(R + '/tl/names/officers.json'))]
    titles = [x['en'] for x in json.load(open(R + '/tl/names/titles.json'))]
    nm = tl.names(); chunks = []; miss = 0
    for e in range(lo, hi + 1, 2):
        who = {}; 
        for f, a, k in speakers.calls(E, e):
            if f == 0x0c and len(a) == 2: who.setdefault(a[1], []).append(off[a[0]] if 0 <= a[0] < len(off) else f'officer {a[0]}')
            elif f == 6 and a: who.setdefault(a[0], []).append('NARRATION')
            elif f == 0x12 and a: who.setdefault(a[0], []).append('SCENE TITLE / PLACE (keep short)')
            elif f == 0x52 and a: who.setdefault(a[0], []).append('TUTORIAL BOX')
        if e >= 909: who.setdefault(0, []).append('CHAPTER TITLE')
        i = (e - 909) // 2; camp = 'Nobunaga' if i < 18 else 'Shingen' if i < 30 else 'Kenshin' if i < 42 else 'Masamune'
        out = [f'# ===== CHAPTER {e}: campaign of {camp}, "{titles[i]}" =====' if i >= 0 else f'# ===== EVENT SCENE {e} =====']; last = None
        for k, t in g.jp.items():
            o = tl.order(k)
            if o[0] != e or g.lead(k) != k or k in done: continue
            for x, y in tl.GAIJI.items(): t = t.replace(x, y)
            w = ' or '.join(sorted(set(who.get(o[1], ['?'])))); miss += w == '?'
            if w != last: out.append(f'# --- {w}'); last = w
            out.append(f'@{k}\n' + t.rstrip('\n'))
        s = '\n'.join(out); n = s.count('\n') + 1
        if chunks and chunks[-1][0] + n <= size * 1.15: chunks[-1][0] += n; chunks[-1][1].append(s); chunks[-1][2].append(e)
        else: chunks.append([n, [s], [e]])
    os.makedirs(R + '/work/pack', exist_ok=True)
    for i, (n, s, es) in enumerate(chunks, 1):
        s = '\n'.join(s); seen = s.replace('\n', ''); hit = []
        for x, y in nm:
            if x in seen: hit.append(f'{x} {y}'); seen = seen.replace(x, '#')
        open(f'{R}/work/pack/jp{i:02d}.txt', 'w', encoding='utf8').write(s + '\n\n# NAMES (use these spellings): ' + ' / '.join(hit) + '\n')
        print(f'jp{i:02d}', es[0], es[-1], n, 'lines', s.count('\n@') , 'keys')
    print(miss, 'blocks without a speaker')
if __name__ == '__main__': main()
