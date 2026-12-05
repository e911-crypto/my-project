#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
while ! grep -q "S: готово" $S/qu.log 2>/dev/null; do sleep 5; done
cd /home/user/my-project/game && timeout 900 /tmp/Godot_v4.4.1-stable_linux.x86_64 --headless --path . --import > /dev/null 2>&1
. $S/shotlib.sh
D=$S/mh_game4
L="--nolabels --hour=12 --sim=1 --speed=1 --lineup=150,150 --lineupnames=персонаж,персонаж,Еркабаев"
shot $D boots $L --camxyz=150.75,g0.45,149.0,150.75,g0.12,150
echo "V: готово"
. $S/seq.sh
seqshot $S/anim4 walk_side 22 --nolabels --hour=12 --sim=1 --speed=1 --wind=6 --lineup=150,150 --lineupnames=персонаж,персонаж --lineupwalk --camxyz=147.6,g1.0,150.0,150.6,g0.9,150.0
echo "W: готово"
