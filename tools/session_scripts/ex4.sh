#!/bin/bash
cd /home/user/my-project/game
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/beauty
G="/tmp/Godot_v4.4.1-stable_linux.x86_64 --path . --rendering-driver vulkan --rendering-method forward_plus --resolution 1920x1080 --"
shot() { name=$1; shift; [ -f $S/$name.png ] && { echo "$name: уже есть"; return; }
  timeout 420 xvfb-run -a $G --shot=$S/$name.png --newgame --nohud --nolabels --nophotos --wait=12 "$@" > $S/$name.log 2>&1 &
  local pid=$!; for i in $(seq 1 84); do sleep 5; if grep -q "Скриншот" $S/$name.log 2>/dev/null; then sleep 2; break; fi; kill -0 $pid 2>/dev/null || break; done
  pkill -f "beauty/$name.png"; wait $pid 2>/dev/null; echo "$name: $(ls $S/$name.png 2>/dev/null && echo ok || echo НЕТ)"; }






for a in 50 140 230 320; do shot ex_$a --hour=11.5 --sim=0 --cam=-498,g4,-128,$a,38,50; done
shot pit_sunset2 --hour=16.2 --sim=0 --cam=-470,-70,-230,-30,24,560
shot rmu_morning2 --hour=9.3 --sim=0 --cam=140,g4,80,-120,18,110
shot campus_evening2 --hour=17.6 --sim=0 --cam=240,g3,165,-150,20,240
shot park_line2 --hour=11 --sim=0 --cam=45,g3,72,-200,26,95
shot rom2 --hour=13 --sim=0 --cam=215,g6,-185,-40,24,150
echo "ex4: готово"
cd /home/user/my-project/game; timeout 600 xvfb-run -a $G --shot=none --newgame --nohud --nolabels --nophotos --hour=12 --blast=EX1 --blastnow --blastshot=$S/blast2.png > $S/blast2.log 2>&1; echo "blast2: $(ls $S/blast2_*.png 2>/dev/null | tr '\n' ' ')"
