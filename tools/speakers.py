"""Who says a message: read from the scene scripts (res.bin entry TEXT + 1).
Script code: 03 i32 = push, 07 u16 ARGS u16 FUNCTION = call. calls(entry) -> [(function, [constant args])].
CLI: speakers.py ENTRY... (calls) | --cover (functions that use message numbers, unseen messages)"""
import re, struct, sys, collections, json, os
import link, msg
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CALL = re.compile(rb'((?:\x03.{4})*)\x07(.)\x00(.)\x00', re.S)
def calls(E, e):
    out = []
    for m in CALL.finditer(E[e + 1]):
        a = [struct.unpack('<i', m[1][i + 1:i + 5])[0] for i in range(0, len(m[1]), 5)]
        out.append((m[3][0], a, m[2][0]))
    return out
if __name__ == '__main__':
    E = link.unpack(open(R + '/work/fs/media_m/res.bin', 'rb').read())
    if sys.argv[1] == '--cover':
        c = collections.Counter(); mx = collections.defaultdict(list)
        for e in list(range(773, 877, 2)) + list(range(907, 1010, 2)):
            n = len(msg.split(E[e]))
            for f, a, k in calls(E, e): c[f, k, len(a)] += 1; mx[f, k, len(a)].append((e, n, a))
        for k, v in sorted(c.items()): print('%02x args %d const %d' % k, v, mx[k][:6])
    else:
        for e in sys.argv[1:]:
            for f, a, k in calls(E, int(e)): print(e, '%02x' % f, a, k)
