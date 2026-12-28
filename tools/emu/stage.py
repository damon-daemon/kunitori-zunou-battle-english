"""stage.py NAME CAMPAIGN STAGE [TURNS] : TEST. Own session EMU=NAME, campaign 0-3 (Nobunaga Shingen Kenshin Masamune), STAGE = line on the list from 0 (6 per page); START skips the scene to the battle.
Shots work/test/s14/_NAME_l (list) and _NAME_1. Stage id i (tl/names/titles.json) = map record 1044 + i. TURNS = turn limit put into every stage (1 = quick defeat). Session stays open."""
import os, shutil, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); n, c, s = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); d = f'{R}/work/test/{n}'; os.makedirs(d, exist_ok=True); os.makedirs(R + '/work/test/s14', exist_ok=True)
if len(sys.argv) > 4:
    sys.path.insert(0, R + '/tools'); import json, link, ndspy.rom; N = json.load(open(R + '/tl/names/titles.json'))
    rom = ndspy.rom.NintendoDSRom(open(R + '/build/kunitori_en.nds', 'rb').read()); f = rom.filenames.idOf('media_m/res.bin'); r = rom.files[f]; E = link.unpack(r)
    for i in range(1044, 1095): m = bytearray(E[i]); t = next(x['en'] for x in N if x['id'] == i - 1044).split(' ', 1)[1].encode(); j = m.rindex(t[:24]); m[j + 32] = int(sys.argv[4]); E[i] = bytes(m)
    rom.files[f] = link.pack(r, E); open(d + '/t.nds', 'wb').write(rom.save())
else: shutil.copyfile(R + '/build/kunitori_en.nds', d + '/t.nds')
T = R + '/tools/emu/'; env = {**os.environ, 'EMU': n}
subprocess.run([sys.executable, T + 'unlock.py', R + '/work/test/base.sav', d + '/t.sav'], check=True)
subprocess.run([T + 'start.sh', d + '/t.nds', '9'], env=env, check=True, stdout=subprocess.DEVNULL)
st = f'w1 128,96 w1.3 128,96 w1.3 128,96 w1.3 128,96 w2.5 128,50 w3 195,50 w3 128,{30 + 35 * c} w2.5 ' + '230,112,0.3 w0.4 ' * (s // 6) + f'100,{31 + 22 * (s % 6)} w0.5 =l 128,178 w3 ' + 'kStart w1.5 kStart w1 kStart w2.5 =1'
subprocess.run([sys.executable, T + 'go.py', f'{R}/work/test/s14/_{n}', *st.split()], env=env, check=True)
