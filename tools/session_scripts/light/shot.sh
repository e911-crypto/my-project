#!/bin/bash
# $1 — префикс; два ракурса: территория РМУ и карьер, полдень
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
cd /home/user/my-project/game
for v in "rmu 240,g3,165,-150,20,240" "pit -470,-70,-230,-30,24,560"; do
  set -- $1 $v; P=$1; N=$2; C=$3
  rm -f $S/light/${P}_${N}_00.png
  (xvfb-run -a /tmp/Godot_v4.4.1-stable_linux.x86_64 --path . --rendering-driver vulkan --rendering-method forward_plus --resolution 1280x720 -- --shot=$S/light/${P}_${N}.png --newgame --nohud --nophotos --hour=12 --wait=10 --nolabels --cam=$C --seq=1 --seqfps=24 > $S/light/${P}_${N}.log 2>&1 &)
  for i in $(seq 1 60); do [ -f $S/light/${P}_${N}_00.png ] && sleep 3 && break; sleep 6; done
  pkill -f "light/${P}_${N}.png"; pkill -f xvfb-run; sleep 2
  echo "$N: $(ls $S/light/${P}_${N}_00.png 2>&1 | tail -c 30) ошибок: $(grep -c 'SCRIPT ERROR' $S/light/${P}_${N}.log)"
done
