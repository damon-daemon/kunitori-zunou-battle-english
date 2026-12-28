"""Rough Shift-JIS text survey of work/ : which LINK entries hold Japanese text."""
import os, re, sys
import link
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/work/fs/media_m/'
pat = re.compile(rb'(?:[\x20-\x7e\n\r]|[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){3,}')
def jp(d):
    out = []
    for m in pat.finditer(d):
        try: s = m.group().decode('cp932')
        except UnicodeDecodeError: continue
        k = sum('\u3040' <= c <= '\u30ff' for c in s); j = k + sum('\u4e00' <= c <= '\u9fff' for c in s)
        if k >= 2 and j >= len(s) * .5: out.append((m.start(), s))
    return out
if __name__ == '__main__':
    for f in ('res.bin', 'graphics/battle/wartoplink.bin', 'graphics/common/facelink.bin', 'graphics/common/revlink.bin'):
        E = link.unpack(open(R + f, 'rb').read()); tot = 0; print('==', f, len(E))
        for i, e in enumerate(E):
            t = jp(e); c = sum(len(s) for _, s in t)
            if c >= 30: tot += c; print(i, 'size', len(e), 'runs', len(t), 'chars', c, e[:12].hex(), repr(t[len(t)//2][1][:44]))
        print('total chars', tot)
