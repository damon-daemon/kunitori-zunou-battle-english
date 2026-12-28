"""Every message file must parse completely and rebuild byte-identical."""
import collections, hashlib, struct
import link, msg, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = link.unpack(open(R + '/work/fs/media_m/res.bin', 'rb').read())
ids = [703, 704] + list(range(773, 1042, 2))   # even files 774..1042 are scripts without text
err = collections.Counter(); ex = {}; tot = 0; seen = {}; hdr = collections.Counter(); strs = {}; vars_ = collections.Counter()
for i in ids:
    ms = msg.split(E[i]); assert msg.join(ms) == E[i], i
    dup = seen.setdefault(hashlib.md5(E[i]).digest(), i)
    for k, m in enumerate(ms):
        tot += 1
        try:
            c, s = msg.parse(m); assert msg.build(c, s) == m, (i, k)
        except (msg.Bad, IndexError, ValueError) as e:
            key = str(e)[:5]; err[key] += 1; ex.setdefault(key, []).append((i, k, str(e))); continue
        hdr[(('bios' if i == 703 else 'ui' if i == 704 else 'event'), c[0][1][0])] += 1
        for o, a in c:
            if o == 3: vars_[a.hex()] += 1
        if dup == i:
            for t in s: strs.setdefault('bios' if i == 703 else 'ui' if i == 704 else 'event' if i < 907 else 'story' if i < 1011 else 'other', []).append(t)
print('messages', tot, 'errors', dict(err))
for k, v in ex.items(): print(k, len(v), v[:3])
print('header byte', dict(hdr)); print('variables', len(vars_), vars_.most_common(12))
allu = set()
for k, v in strs.items():
    jp = [t for t in v if any(b >= 0x80 for b in t)]; u = set(jp); allu |= u
    print(k, 'strings', len(jp), 'unique', len(u), 'chars', sum(len(t.decode('cp932', 'replace')) for t in u))
print('all unique', len(allu), 'chars', sum(len(t.decode('cp932', 'replace')) for t in allu))
