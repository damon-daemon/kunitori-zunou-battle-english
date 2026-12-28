"""poke.py IN.mlN OUT.mlN ADDRESS=VALUE[:SIZE] ... : TEST. Writes values (SIZE bytes, default 1) into the main RAM of a melonDS savestate (RAM 0x02000000 = file 0x24). Age of War: own gold = 212ea28 and 2136042 (display)."""
import sys
s = bytearray(open(sys.argv[1], 'rb').read())
for x in sys.argv[3:]:
    a, v = x.split('='); v, _, n = v.partition(':'); n = int(n or 1); o = int(a, 16) - 0x2000000 + 0x24
    print(a, int.from_bytes(s[o:o + n], 'little'), '->', v); s[o:o + n] = int(v, 0).to_bytes(n, 'little')
open(sys.argv[2], 'wb').write(s)
