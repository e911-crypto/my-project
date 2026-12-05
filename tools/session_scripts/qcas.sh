#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
while ! grep -q "C: готово" $S/qc.log 2>/dev/null; do sleep 3; done
cd /home/user/my-project/game && timeout 900 /tmp/Godot_v4.4.1-stable_linux.x86_64 --headless --path . --import > $S/imp3.log 2>&1
echo "импорт готов"
. $S/shotlib.sh
D=$S/chk2; rm -rf $D
L="--nolabels --hour=12 --sim=1 --speed=1 --wind=4 --lineup=150,150 --lineupnames=персонаж,Еркабаев,Рассказов --lineupoutfit=casual"
shot $D casual_front $L --lineuprot=0 --camxyz=150.85,g1.15,153.4,150.85,g0.95,150
shot $D casual_back $L --lineuprot=180 --camxyz=150.85,g1.15,153.4,150.85,g0.95,150
echo "K: готово"
