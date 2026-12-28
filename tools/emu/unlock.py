"""unlock.py IN.sav OUT.sav : TEST ONLY. Sets the progress / officer flags of a save copy (ranges guessed in session 4, unlock bits found in session 14) and repairs the CRC32 (0x0c, over 0x10..size at 0x08)."""
import struct, sys, zlib
d = bytearray(open(sys.argv[1], 'rb').read()); n, c = struct.unpack_from('<II', d, 8)
inv = 0 if zlib.crc32(d[16:n]) == c else 0xffffffff; assert zlib.crc32(d[16:n]) ^ inv == c, 'checksum'
for a, z in ((0x14, 0x54), (0x58, 0x258)):
    for i in range(a, z, 2):
        if d[i:i + 2] == b'\0\0': d[i:i + 2] = b'\1\0'
for i in range(0x258, 0x2e8, 2):       # stage records: -1 = not cleared
    if d[i:i + 2] == b'\xff\xff': d[i:i + 2] = b'\1\0'
struct.pack_into('<I', d, 0x54, 0xffffffff)     # unlock bits (session 14): 0-3 campaigns, 4-... regions, 19 = Age of War; default 0x3e411
struct.pack_into('<I', d, 12, zlib.crc32(d[16:n]) ^ inv); open(sys.argv[2], 'wb').write(d)
