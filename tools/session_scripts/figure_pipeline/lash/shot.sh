#!/bin/bash
# $1 — имя кадра, $2 — фамилия
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
cd /home/user/my-project/game; rm -f $S/lash/$1_00.png
(xvfb-run -a /tmp/Godot_v4.4.1-stable_linux.x86_64 --path . --rendering-driver vulkan --rendering-method forward_plus --resolution 1920x1080 -- --shot=$S/lash/$1.png --newgame --nohud --nophotos --hour=12 --wait=10 --lineup=150,150 --lineupnames=$2 --lineupoutfit=casual --lineuprot=0 --nolabels --camfov=20 --camxyz=150,g1.78,150.85,150,g1.77,150 --seq=1 --seqfps=24 > $S/lash/$1.log 2>&1 &)
for i in $(seq 1 60); do [ -f $S/lash/$1_00.png ] && sleep 3 && break; sleep 6; done
pkill -f "lash/$1.png"; sleep 2; ls $S/lash/$1_00.png; grep -c "SCRIPT ERROR" $S/lash/$1.log; true
