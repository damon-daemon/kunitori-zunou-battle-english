"""ROM -> work/fs/ (all files) + work/arm9.bin. Usage: extract_fs.py [rom]"""
import os, struct, sys
import nitrofs
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rom = open(sys.argv[1] if len(sys.argv) > 1 else ROOT + '/kunitori.nds', 'rb').read()
files, h = nitrofs.parse(rom)
for fid, name, off, size in files:
    p = os.path.join(ROOT, 'work/fs', name); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'wb').write(rom[off:off + size])
off, _, _, size = struct.unpack_from('<4I', h, 0x20)
open(ROOT + '/work/arm9.bin', 'wb').write(rom[off:off + size])
print(len(files), 'files, arm9', hex(size))
