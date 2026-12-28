"""Names in fixed records.  names.py export  -> work/names/places.json, titles.json and a match report
Maps (res.bin 1043-1110, BNSD0002): 32-byte node records from 0x20: u8 type, u8, u8, name (13 bytes incl. NUL), 16 data bytes; count = u16 at 8.
  Then u16-at-0x0a edge records of 12 bytes, then u16-at-0x0c army records: name at +6.   Stage list (1111, BNST0004): 56-byte records from 0x30, title at +8.
  Exact layout (session 3): army name = 32 + 32*nodes + 12*edges - 6 + 60*k, 16 bytes; map title = the same + 60*armies - 10, 32 bytes. Officers (entry 1): 44 bytes, given name at 0, surname at 12, 12 bytes each.
put(E): write all English names into the unpacked res.bin (build.py)."""
import collections, json, os, re, struct, sys
import link, tl
R = tl.R; P = os.path.expanduser('~/Projects/')
def z(b): return b.split(b'\0')[0].decode('cp932', 'replace')
def nodes(d): return [(d[32 + 32 * i], z(d[32 + 32 * i + 3:][:13])) for i in range(struct.unpack_from('<H', d, 8)[0])]
def tail(d):
    n, e = struct.unpack_from('<2H', d, 8); d = d[32 + 32 * n + 12 * e:]
    return [m.group().decode('cp932', 'replace') for m in re.finditer(rb'(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|[\x20-\x7e]){4,}', d) if any(c > 0x80 for c in m.group())]
def known():
    k = {}
    for s in ('nobunaga_ranseiki_puk_translation', 'nobunaga_soutenroku_puk_translation'):
        for f, t in (('castles', 'castle'), ('provinces', 'province'), ('towns', 'town')):
            p = f'{P}{s}/script/names/{f}.json'
            if not os.path.exists(p): continue
            for x in json.load(open(p)):
                t = x.get('tl') or {}
                if t.get('en'): k.setdefault(x['jp'][0], t['en'])
                for sc, j in (x.get('jp_scen') or {}).items():
                    if t.get(sc): k.setdefault(j[0], t[sc])
    return k
VERSUS = {'日本全国': 'All Japan', '全国': 'All Japan', '東日本': 'East Japan', '西日本': 'West Japan', '東北': 'Tohoku', '関東': 'Kanto', '中部': 'Chubu', '近畿': 'Kinki', '中国四国': 'Chugoku & Shikoku', '九州': 'Kyushu',
          '尾張': 'Owari', '甲斐': 'Kai', '奥州': 'Oshu', '争覇の章': 'Supremacy'}
CLANS = {'長尾': 'Nagao', '六角': 'Rokkaku', '雑賀': 'Saika', '羽柴': 'Hashiba'}
def put(E):
    j = lambda n: json.load(open(f'{R}/tl/names/{n}.json'))
    def w(b, o, size, t, what):
        t = t.encode('ascii')
        if len(t) >= size: sys.exit(f'{what}: {t} does not fit {size - 1}')
        b[o:o + size] = t.ljust(size, b'\0')
    clan = dict(CLANS); d = bytearray(E[1])
    for x in j('officers'):
        i = x['id']; clan.setdefault(z(d[44 * i + 12:44 * i + 24]), x['en'][0])
        w(d, 44 * i, 12, x['en'][1], 'given name'); w(d, 44 * i + 12, 12, x['en'][0], 'surname')
    E[1] = bytes(d); pl = {}; en = j('places'); n = [0] * 4
    ts = {}; d = bytearray(E[1111])
    for x in j('titles'):
        o = 0x30 + 56 * x['id'] + 8; jp = re.sub(r'^\S+?[章編][\s\u3000]+', '', z(d[o:o + 28])).replace('人取橋', '人取り橋'); ts.setdefault(jp, x['en'].split(' ', 1)[1]); w(d, o, 28, x['en'], 'title')
    E[1111] = bytes(d)
    for i in range(1043, 1111):
        d = bytearray(E[i]); a, b, c = struct.unpack_from('<3H', d, 8)
        for k in range(a):
            o = 32 + 32 * k + 3; s = z(d[o:o + 13]); pl.setdefault(s, len(pl)); w(d, o, 13, en[pl[s]]['en'], 'place'); n[0] += 1
        o = 32 + 32 * a + 12 * b - 6
        for k in range(c):
            s = z(d[o + 60 * k:][:16])
            if s: w(d, o + 60 * k, 16, clan[s[:-1]], 'army'); n[1] += 1
        o += 60 * c - 10; s = z(d[o:o + 32])
        if s in ts: w(d, o, 32, ts[s], 'map title'); n[2] += 1
        elif s.startswith('対戦：'): w(d, o, 32, 'Versus: ' + VERSUS[s[3:]], 'map title'); n[2] += 1
        elif s == 'ダウンロード': w(d, o, 32, 'Download', 'map title')
        elif s: print('map title left Japanese:', i, s)
        E[i] = bytes(d)
    print('names written: places %d, armies %d, map titles %d' % tuple(n[:3]))
if __name__ == '__main__':
    E = link.unpack(open(R + '/work/fs/media_m/res.bin', 'rb').read()); c = collections.OrderedDict(); army = collections.Counter()
    for i in range(1043, 1111):
        for t, s in nodes(E[i]): c.setdefault(s, [0, set()]); c[s][0] += 1; c[s][1].add(t)
        army.update(tail(E[i]))
    d = E[1111]; ti = [z(d[0x30 + 56 * i + 8:][:28]) for i in range((len(d) - 0x30) // 56)]
    k = known(); out = {}; miss = []
    for s, (n, t) in c.items():
        b = re.sub('(城|の町|の港|港|砦|の里|館|御坊|寺)$', '', s); out[s] = {'n': n, 'type': sorted(t), 'en': k.get(s) or k.get(b)}
        if not out[s]['en']: miss.append(f'{s}({n};{",".join(map(str, sorted(t)))})')
    print(len(c), 'places,', len(c) - len(miss), 'matched; longest', max(len(s.encode("cp932")) for s in c), '\nMATCHED', ' '.join(f'{s}={o["en"]}' for s, o in out.items() if o['en'])); print('MISSING', ' '.join(miss)); print('ARMIES', len(army), dict(army)); print('TITLES', len(ti), ti)
    os.makedirs(R + '/work/names', exist_ok=True)
    json.dump(out, open(R + '/work/names/places.json', 'w'), ensure_ascii=False, indent=0); json.dump(ti, open(R + '/work/names/titles.json', 'w'), ensure_ascii=False, indent=0)
