"""Officer / castle names of this game matched by kanji against the user's other Nobunaga projects.
-> work/names/officers.json (id, jp, reading, en candidates).  Report on stdout."""
import collections, glob, json, os
import link, msg
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = os.path.expanduser('~/Projects/')
SRC = ['nobunaga_soutenroku_puk_translation', 'nobunaga_ranseiki_puk_translation', 'nobunaga_ds_2_translation', 'nobunaga_tenshouki_puk_ps1_translation']
VAR = str.maketrans('齋斉澤邊邉廣國眞龍瀧嶋島惠實兒德櫻髙', '斎斎沢辺辺広国真竜滝島島恵実児徳桜高')
def norm(s): return s.translate(VAR).replace(' ', '').replace('\u3000', '')
def load():
    full = collections.OrderedDict(); part = [collections.defaultdict(collections.Counter) for _ in range(2)]
    for s in SRC:
        f = next(p for p in (f'{P}{s}/script/names/persons.json', f'{P}{s}/script/names_officers.json', f'{P}{s}/script/names/officers.json') if os.path.exists(p))
        for x in json.load(open(f)):
            en = x.get('en') or (x.get('tl') or {}).get('en') or x.get('proposal')
            if not en or not isinstance(x['jp'], list) or len(x['jp']) < 2: continue
            a = [norm(v) for v in x['jp'][:2]]; full.setdefault(tuple(a), []).append((s.split('_')[1], tuple(en[:2])))
            for k in (0, 1): part[k][a[k]][en[k]] += 1
    return full, part
def records(d):
    return [d[i:i + 44] for i in range(0, len(d) - 43, 44)]
def st(b): return b.split(b'\0')[0].decode('cp932', 'replace')
if __name__ == '__main__':
    E = link.unpack(open(R + '/work/fs/media_m/res.bin', 'rb').read()); full, part = load()
    kana = msg.split(E[703])[256:]; out = []; c = collections.Counter()
    print('entry 1 size', len(E[1]), len(E[1]) / 44, 'names known', len(full))
    for i, r in enumerate(records(E[1])):
        g, s = st(r[:8]), st(r[12:20]); rd = b''.join(msg.parse(kana[i])[1]).decode('cp932') if i < len(kana) else ''
        hit = full.get((norm(s), norm(g)), []); ens = sorted({h[1] for h in hit})
        k = 'full' if len(ens) == 1 else 'conflict' if ens else 'parts' if part[0].get(norm(s)) and part[1].get(norm(g)) else 'surname' if part[0].get(norm(s)) else 'none'
        c[k] += 1; o = {'id': i, 'jp': [s, g], 'reading': rd, 'match': k, 'en': ens}
        if k != 'full': o['parts'] = [part[0].get(norm(s), {}), part[1].get(norm(g), {})]; print(i, s, g, rd, k, ens or [dict(p) for p in o['parts']])
        out.append(o)
    print(dict(c)); os.makedirs(R + '/work/names', exist_ok=True); json.dump(out, open(R + '/work/names/officers.json', 'w'), ensure_ascii=False, indent=0)
