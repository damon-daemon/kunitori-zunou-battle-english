"""scene.py ENTRY OUT.nds : throwaway ROM from build/kunitori_en.nds with scene ENTRY (text + script) in the place of 913 / 914 = Nobunaga Ch.2, to look at any scene.
OUT must not be work/test/t.nds itself if that is a hard link to the build: write elsewhere, then rm + mv."""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, R + '/tools')
import link, ndspy.rom
src = int(sys.argv[1]); out = sys.argv[2]
if os.path.exists(out) and os.path.samefile(out, R + '/build/kunitori_en.nds'): sys.exit('OUT is the build itself')
rom = ndspy.rom.NintendoDSRom(open(R + '/build/kunitori_en.nds', 'rb').read()); f = rom.filenames.idOf('media_m/res.bin')
r = rom.files[f]; E = link.unpack(r); E[913] = E[src]; E[914] = E[src + 1]; rom.files[f] = link.pack(r, E); open(out, 'wb').write(rom.save())
