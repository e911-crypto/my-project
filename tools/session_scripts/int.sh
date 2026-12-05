#!/bin/bash
cd /home/user/my-project/game
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad/int
G="/tmp/Godot_v4.4.1-stable_linux.x86_64 --path . --rendering-driver vulkan --rendering-method forward_plus --resolution 1920x1080 --"
  timeout 420 xvfb-run -a $G --shot=$S/$name.png --newgame --nohud --nolabels --nophotos --wait=12 "$@" > $S/$name.log 2>&1 &
  local pid=$!; for i in $(seq 1 84); do sleep 5; if grep -q "Скриншот" $S/$name.log 2>/dev/null; then sleep 2; break; fi; kill -0 $pid 2>/dev/null || break; done
  pkill -f "int/$name.png"; wait $pid 2>/dev/null; echo "$name: $(ls $S/$name.png 2>/dev/null && echo ok || echo НЕТ)"; }


shot disp_hall --hour=11 --sim=0 --camxyz=202.6,y5.1,170.9,199.5,y4.0,165.5
shot canteen_hall --hour=13 --sim=0 --camxyz=233,y2.6,159,226,y1.2,168.5
shot canteen_kitchen --hour=13 --sim=0 --camxyz=229,y2.4,176,226,y1.2,170
echo "int: готово"
