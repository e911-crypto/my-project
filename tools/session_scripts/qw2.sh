#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
D=$S/walk1; name=walk
G="/tmp/Godot_v4.4.1-stable_linux.x86_64 --path /home/user/my-project/game --rendering-driver vulkan --rendering-method forward_plus --resolution 960x540 --"
timeout 1200 xvfb-run -a $G --shot=$D/$name.png --seq=16 --seqfps=15 --newgame --nohud --nophotos --wait=12 \
  --nolabels --hour=12 --sim=1 --speed=1 --wind=3 --lineup=150,150 --lineupnames=Еркабаев,персонаж --lineupwalk --lineuprot=90 \
  --camxyz=147.4,g1.0,150.0,150.45,g0.9,150 > $D/$name.log 2>&1 &
pid=$!
for i in $(seq 1 300); do sleep 4; grep -q "Скриншот" $D/$name.log 2>/dev/null && { sleep 2; break; }; kill -0 $pid 2>/dev/null || break; done
pkill -f "$D/$name.png"; wait $pid 2>/dev/null
echo "W2: готово"
