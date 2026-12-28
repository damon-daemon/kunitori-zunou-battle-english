#!/bin/bash
# look.sh NAME STEP... : go.py steps, then one contact sheet work/test/s14/NAME.png of the shots taken (=1 =2 ...)
R=$(cd "$(dirname "$0")/../.." && pwd); cd $R; N=$1; shift; O=work/test/s14; mkdir -p $O; rm -f $O/_${N}_*.png
.venv/bin/python tools/emu/go.py $O/_$N "$@" || exit 1
F=(); for s in "$@"; do [ "${s:0:1}" = "=" ] && F+=($O/_${N}_${s:1}.png); done
.venv/bin/python tools/emu/sheet.py $O/$N.png "${F[@]}"
