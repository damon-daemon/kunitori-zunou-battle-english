#!/bin/bash
# fromstate.sh NAME [council] : own session EMU=NAME in about 10 s instead of 80: work/test/battle/t.* = first turn of an Age of War battle as Oda (every officer holds trump card 15), council = the council of turn 6, 200 gold, all three buttons on.
# The states belong to the build of session 17: newer text / code -> port.py work/test/battle/t.nds IN OUT first (for both states). Afterwards LOAD1 in go.py goes back to the start.
R=$(cd "$(dirname "$0")/../.." && pwd); B=$R/work/test/battle; D=$R/work/test/$1; mkdir -p $D
if [ "$2" = council ]; then cp $B/council.nds $D/t.nds; cp $B/council.sav $D/t.sav; cp $B/council.ml7 $D/t.ml1; else cp $B/t.nds $B/t.sav $B/t.ml1 $D/; fi
export EMU=$1; $R/tools/emu/start.sh $D/t.nds 9 > /dev/null; mkdir -p $R/work/test/s14
$R/.venv/bin/python $R/tools/emu/go.py $R/work/test/s14/_$1 128,96 w0.5 LOAD1 w0.7 =start      # the window takes keys only after a first tap
