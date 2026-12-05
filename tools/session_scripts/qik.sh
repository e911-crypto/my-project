#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
. $S/shotlib.sh
shot $S/ik1 idle_feet --nolabels --hour=12 --sim=1 --speed=1 --lineup=150,150 --lineupnames=персонаж,Еркабаев --lineuprot=0 --camxyz=150.425,g0.55,151.9,150.425,g0.35,150
D=$S/ik1; name=walk
G="/tmp/Godot_v4.4.1-stable_linux.x86_64 --path /home/user/my-project/game --rendering-driver vulkan --rendering-method forward_plus --resolution 960x540 --"
timeout 1200 xvfb-run -a $G --shot=$D/$name.png --seq=8 --seqfps=15 --newgame --nohud --nophotos --wait=12 \
  --nolabels --hour=12 --sim=1 --speed=1 --wind=3 --lineup=150,150 --lineupnames=Еркабаев,персонаж --lineupwalk \
  --camxyz=148.2,g0.6,149.0,150.2,g0.45,150 > $D/$name.log 2>&1 &
pid=$!
for i in $(seq 1 300); do sleep 4; grep -q "Скриншот" $D/$name.log 2>/dev/null && { sleep 2; break; }; kill -0 $pid 2>/dev/null || break; done
pkill -f "$D/$name.png"; wait $pid 2>/dev/null
echo "IK: готово"
