"""Officer bios (703:0-255), 40 characters x 6 lines.
  bios.py pack [N chunks, 5]     work/pack/jpNN.txt: Japanese with the English officer name + a name list (other projects' officers too)
  bios.py wrap DRAFT OUT         DRAFT: "@703:N" + the bio as ONE paragraph (any line breaks) -> OUT wrapped at 40; reports bios over 6 lines
  bios.py sub NN FIXES           FIXES: lines "N|old text|new text": corrections in work/pack/draftNN.txt (old must occur once in bio N), then wrap to enNN.txt
  bios.py review NN              Japanese (joined) beside the English, with the length"""
import json, re, sys, textwrap
import tl
R = tl.R; NL = '\n'
def off(): return [' '.join(x['en']) for x in json.load(open(R + '/tl/names/officers.json'))]
def wrap(t):
    """codes have no width: {c04}/{c} become \x01/\x02 glued to the date, widths corrected on line 1"""
    m = re.fullmatch(r'(\{c04\}(\([^)]*\))\{c\}) (.*)', ' '.join(t.split()))
    if not m: return None
    ls = textwrap.wrap(m[2] + ' ' + m[3], 40, break_long_words=False, break_on_hyphens=False)
    return [ls[0].replace(m[2], m[1], 1)] + ls[1:]
def main():
    cmd, a = sys.argv[1], sys.argv[2:]
    if cmd == 'pack':
        import glossary_seed as gs
        n = int(a[0]) if a else 5; g = tl.game(); o = off(); full, _ = gs.load()
        ks = [k for k in g.jp if tl.order(k)[0] == 703 and tl.order(k)[1] < 256 and g.lead(k) == k]; print(len(ks), 'bios')
        for i in range(n):
            part = ks[len(ks) * i // n:len(ks) * (i + 1) // n]; out = []; seen = ''
            for k in part:
                t = g.jp[k]; m = tl.order(k)[1]
                for x, y in tl.GAIJI.items(): t = t.replace(x, y)
                out += [f'# {o[m] if m < len(o) else "(no officer)"}', '@' + k, t.rstrip(NL)]; seen += t.replace(NL, '') + NL
            hit = []; more = []
            for x, y in tl.names():
                if x in seen: hit.append(f'{x} {y}')
            norm = gs.norm(seen); known = {x for x, _ in tl.names()}
            for (s, gv), h in full.items():
                if len(s + gv) > 2 and s + gv in norm and s + gv not in known:
                    more.append(f'{s + gv} ' + ' or '.join(sorted({" ".join(q) for _, q in h})))
            open(f'{R}/work/pack/jp{i + 1:02d}.txt', 'w', encoding='utf8').write(NL.join(out) + '\n\n# NAMES (this game, use these spellings): ' + ' / '.join(hit) + '\n# OTHER PEOPLE (from other games of the series): ' + ' / '.join(more) + NL)
            print(f'jp{i + 1:02d}', part[0], part[-1], len(part), 'more names', len(more))
    elif cmd == 'wrap':
        d = tl.read(a[0]); out = []; bad = 0
        for k, t in d.items():
            ls = wrap(t)
            if ls is None: print(k, 'must begin with {c04}(dates){c} and a space'); bad += 1; continue
            if len(ls) > 6: print(k, f'{len(ls)} lines; too much: ...{" ".join(ls[6:])}'); bad += 1
            out.append('@' + k + NL + NL.join(ls))
        open(a[1], 'w', encoding='utf8').write(NL.join(out) + NL); print(len(out), 'bios,', bad, 'with problems')
    elif cmd == 'sub':
        f = f'{R}/work/pack/draft{a[0]}.txt'; d = {k: ' '.join(v.split()) for k, v in tl.read(f).items()}; n = 0
        for l in open(a[1], encoding='utf8').read().splitlines():
            if not l.strip(): continue
            i, x, y = l.split('|'); k = '703:' + i
            if d[k].count(x) != 1: print(k, 'NOT APPLIED, found', d[k].count(x), 'times:', x); continue
            d[k] = d[k].replace(x, y); n += 1
        open(f, 'w', encoding='utf8').write(NL.join('@' + k + NL + v for k, v in d.items()) + NL); print(n, 'corrections')
        sys.argv[1:] = ['wrap', f, f'{R}/work/pack/en{a[0]}.txt']; main()
    elif cmd == 'review':
        en = tl.read(f'{R}/work/pack/en{a[0]}.txt'); h = ''
        for b in re.split(r'\n(?=# )', open(f'{R}/work/pack/jp{a[0]}.txt', encoding='utf8').read()):
            m = re.match(r'# (.*)\n@(\S+)\n(.*)', b, re.S)
            if m: print(f'{m[2][4:]} [{m[1]}] ' + m[3].replace(NL, '') + '\n    ' + en.get(m[2], 'MISSING').replace(NL, ' '))
if __name__ == '__main__': main()
