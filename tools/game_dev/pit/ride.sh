#!/bin/bash
# ride.sh <виды> — улечься (rest.json), затем заезд; таблица по вещам
S=/tmp/claude-0/s/718508550657/scratchpad; G=$S/godot48/Godot_v4.8-stable_linux.x86_64; cd $S/m48/game
for k in $1; do for m in rest go; do XDG_DATA_HOME=$S/m48/xdg_shc timeout 140 nice -n 5 $G --headless --fixed-fps 60 --path . res://scripts/dev/zz_ride.tscn -- x $k $m > ../log/ride_${k}_$m.txt 2>&1; done
grep -aE "^ЗАЕЗД|SCRIPT|Parse" ../log/ride_${k}_go.txt | grep -v terrain | grep -aoE "^ЗАЕЗД [а-яa-z][^|]*|\| (journal|pen|gloves)[^|]*|ТЕЛО.*|SCRIPT.*" | sed 's/  */ /g' | paste -sd' ' | sed 's/ЗАЕЗД/\nЗАЕЗД/g;s/ТЕЛО/\n  ТЕЛО/g'; echo; done
