#!/bin/bash
# cabchk.sh <комната> <функция> ox oz — проводка плана против отделки помещения
S=/tmp/claude-0/s/718508550657/scratchpad; cd $S/m48
XDG_DATA_HOME=$S/m48/xdg_shc timeout 200 nice -n 8 $S/godot48/Godot_v4.8-stable_linux.x86_64 --headless --path game --script res://scripts/dev/zz_cabchk.gd -- $S/m48/log/cab_$1.bin $1 $2 $3 $4 2>&1 | grep -v "^Godot\|^$" | sort | uniq -c | head -12
PYTHONPATH=$S/cv_site python3 tools_py/cabchk.py log/cab_$1.bin rmu/items.pkl rm_$1
