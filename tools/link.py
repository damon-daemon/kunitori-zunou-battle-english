"""Koei LINK archive: "LINK", u32 count, u32 unit, u32 0, then count x (u32 offset/unit, u32 size).
CLI: link.py unpack FILE OUTDIR"""
import os, struct, sys
def parse(d):
    assert d[:4] == b'LINK', 'not a LINK archive'
    n, unit, zero = struct.unpack_from('<3I', d, 4)
    assert zero == 0
    out = []
    for i in range(n):
        o, s = struct.unpack_from('<2I', d, 16 + 8 * i)
        assert o * unit + s <= len(d), i
        out.append((o * unit, s))
    return unit, out
def unpack(d):
    return [d[o:o + s] for o, s in parse(d)[1]]
def pack(orig, entries):
    """Rebuild an archive with the original's unit and spacing rule (each entry starts on the next unit)."""
    unit, old = parse(orig); n = len(entries); assert n == len(old)
    p = old[0][0]; head = b''; body = bytearray()
    for e in entries:
        p += -p % unit; body += b'\0' * (p - old[0][0] - len(body))
        head += struct.pack('<2I', p // unit, len(e)); body += e; p += len(e)
    head = orig[:16] + head
    return bytes(head + orig[len(head):old[0][0]] + body)
if __name__ == '__main__':
    d = open(sys.argv[2], 'rb').read(); os.makedirs(sys.argv[3], exist_ok=True)
    for i, e in enumerate(unpack(d)): open(f'{sys.argv[3]}/{i:04d}.bin', 'wb').write(e)
    print(i + 1, 'entries, unit', parse(d)[0])
