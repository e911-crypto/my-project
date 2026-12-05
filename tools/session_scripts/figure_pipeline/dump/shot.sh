#!/bin/bash
# $1 — имя, остальное — ключи камеры
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
N=$1; shift
cd /home/user/my-project/game; rm -f $S/dump/${N}_00.png
(xvfb-run -a /tmp/Godot_v4.4.1-stable_linux.x86_64 --path . --rendering-driver vulkan --rendering-method forward_plus --resolution 1600x900 -- --shot=$S/dump/$N.png --newgame --nohud --nophotos --hour=12 --wait=10 --nolabels "$@" --seq=1 --seqfps=24 > $S/dump/$N.log 2>&1 &)
for i in $(seq 1 70); do [ -f $S/dump/${N}_00.png ] && sleep 3 && break; sleep 6; done
pkill -f "dump/$N.png"; pkill -f xvfb-run; sleep 2
echo "$N: $([ -f $S/dump/${N}_00.png ] && echo есть || echo НЕТ) ошибок $(grep -c 'SCRIPT ERROR' $S/dump/$N.log)"
