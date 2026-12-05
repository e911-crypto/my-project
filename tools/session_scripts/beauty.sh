#!/bin/bash
cd /home/user/my-project/game
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/beauty
G="/tmp/Godot_v4.4.1-stable_linux.x86_64 --path . --rendering-driver vulkan --rendering-method forward_plus --resolution 1920x1080 --"
shot() { name=$1; shift; [ -f $S/$name.png ] && { echo "$name: уже есть"; return; }
  timeout 420 xvfb-run -a $G --shot=$S/$name.png --newgame --nohud --nolabels --nophotos --wait=12 "$@" > $S/$name.log 2>&1 &
  local pid=$!; for i in $(seq 1 84); do sleep 5; if grep -q "Скриншот" $S/$name.log 2>/dev/null; then sleep 2; break; fi; kill -0 $pid 2>/dev/null || break; done
  pkill -f "beauty/$name.png"; wait $pid 2>/dev/null; echo "$name: $(ls $S/$name.png 2>/dev/null && echo ok || echo НЕТ)"; }
shot pit_sunset --hour=16.2 --sim=0 --cam=-470,-70,-230,-30,24,560
shot excavator --hour=11 --sim=0 --cam=-498,g6,-128,140,14,42
shot campus_evening --hour=18.3 --sim=0 --cam=240,g3,165,-150,20,240
shot rmu_morning --hour=9.3 --sim=0 --cam=140,g4,80,-120,18,110
shot park_line --hour=7.6 --sim=0 --cam=45,g3,72,-170,14,75
shot rom --hour=14 --sim=0 --cam=245,g3,-150,-60,20,120
timeout 600 xvfb-run -a $G --shot=none --newgame --nohud --nolabels --nophotos --hour=12 --blast=EX1 --blastnow --blastshot=$S/blast.png > $S/blast.log 2>&1; echo "blast: $(ls $S/blast_*.png 2>/dev/null | tr '\n' ' ')"
