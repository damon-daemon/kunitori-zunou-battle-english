"""war.py NAME X,Y [ENTRY] [--large] [--long] : TEST. Own session EMU=NAME: Age of War, region tapped at X,Y, first free daimyo, auto army -> battle; shots _NAME_*.png in work/test/s14.
ENTRY = map record (res.bin 1043-1110) put in the place of 1101 (Kinki, X,Y = 128,122). Map number = u16 at tail + 10 -> bitmap 671 + 2n. --long = every officer gets a 20-letter name. The session stays open: EMU=NAME stop.sh"""
import os, shutil, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, R + '/tools')
import link, ndspy.rom
a = [x for x in sys.argv[1:] if x[:2] != '--']; n = a[0]; d = f'{R}/work/test/{n}'; os.makedirs(d, exist_ok=True); os.makedirs(R + '/work/test/s14', exist_ok=True)
LONG = '--long' in sys.argv; SKILL = next((int(x[8:]) for x in sys.argv if x[:8] == '--skill='), None); CARD = next((int(x[7:]) for x in sys.argv if x[:7] == '--card='), None)      # --card=N: every officer holds trump card N (15 = Fall of the Castle)
if len(a) > 2 or LONG or CARD is not None or SKILL is not None:
    rom = ndspy.rom.NintendoDSRom(open(R + '/build/kunitori_en.nds', 'rb').read()); f = rom.filenames.idOf('media_m/res.bin')
    r = rom.files[f]; E = link.unpack(r); E[1101] = E[int(a[2])] if len(a) > 2 else E[1101]
    if LONG: E[1] = b''.join(b'Shikanosuke\0Yamanaka\0\0\0\0' + E[1][o + 24:o + 44] for o in range(0, 44 * 255, 44)) + E[1][44 * 255:]
    if CARD is not None: x = bytearray(E[1]); x[43:44 * 255:44] = bytes([CARD]) * 255; E[1] = bytes(x)
    if SKILL is not None: x = bytearray(E[1]); x[24:44 * 255:44] = bytes([SKILL]) * 255; E[1] = bytes(x)                                 # --skill=N: every officer has skill N (28 = Shout)
    rom.files[f] = link.pack(r, E); open(d + '/t.nds', 'wb').write(rom.save())
else: shutil.copyfile(R + '/build/kunitori_en.nds', d + '/t.nds')
subprocess.run([sys.executable, R + '/tools/emu/unlock.py', R + '/work/test/base.sav', d + '/t.sav'], check=True)
env = {**os.environ, 'EMU': n}; T = R + '/tools/emu/'
subprocess.run([T + 'start.sh', d + '/t.nds', '9'], env=env, check=True, stdout=subprocess.DEVNULL)
y = 55 if '--large' in sys.argv else 103
s = f'128,96 w1 128,96 w1 128,96 w1 128,96 w2 128,50 w2 55,105 w2 128,{y} w2 {a[1]} w1 =r 128,178 w2.5 128,178 w4 =d 32,110,0.1 96,110,0.1 160,110,0.1 224,110,0.1 224,45,0.1 160,45,0.1 96,45,0.1 32,45,0.1 128,178 w1.5 97,105 w2.5 128,60 w3 =o 40,178 w2 128,60 w1.5 145,178 w1.5 97,105 w5 =b 128,96 w1 =c'
subprocess.run([sys.executable, T + 'go.py', f'{R}/work/test/s14/_{n}', *s.split()], env=env, check=True)
