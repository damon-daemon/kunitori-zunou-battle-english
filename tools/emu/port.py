"""port.py OLD.nds IN.mlN OUT.mlN : TEST. Brings a savestate made with the build OLD.nds up to the present build: changed arm9 words and message entry 704 inside the RAM (the new 704 must not be larger). Keep running it on OLD.nds. An OUT slot must exist before melonDS starts, or be one already used in the session."""
import os, struct, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, R + '/tools')
import link, ndspy.rom
def load(p): r = ndspy.rom.NintendoDSRom(open(p, 'rb').read()); return bytes(r.arm9), bytes(link.unpack(r.files[r.filenames.idOf('media_m/res.bin')])[704])
(a, t), (b, u) = load(sys.argv[1]), load(R + '/build/kunitori_en.nds'); s = bytearray(open(sys.argv[2], 'rb').read()); M = 0x24; n = skip = 0
for o in range(0, min(len(a), len(b)) & ~3, 4):
    if a[o:o + 4] != b[o:o + 4]:
        if s[M + o:M + o + 4] == a[o:o + 4]: s[M + o:M + o + 4] = b[o:o + 4]; n += 1
        else: skip += 1                 # data changed at run time
p = s.find(t[:4096], M, M + 0x400000); assert p > 0 and len(u) <= len(t), (p, len(t), len(u)); assert s[p:p + len(t)] == t, '704 in RAM differs'
s[p:p + len(t)] = u + bytes(len(t) - len(u)); open(sys.argv[3], 'wb').write(s); print(f'{n} arm9 words ({skip} left alone), 704 at {p - M + 0x2000000:#x}')
