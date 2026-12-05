#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
while ! grep -q "ИМПОРТ_ГОТОВ" $S/exp3.log 2>/dev/null; do sleep 3; done
. $S/shotlib.sh
D=$S/chk1; rm -rf $D
L="--nolabels --hour=12 --sim=1 --speed=1 --wind=4 --lineup=150,150 --lineupnames=персонаж,Еркабаев --lineuppose=jump"
shot $D crouch_front $L --jumpt=0.30 --lineuprot=0 --camxyz=150.425,g1.1,152.6,150.425,g0.85,150
shot $D crouch_back $L --jumpt=0.30 --lineuprot=180 --camxyz=150.425,g1.1,152.6,150.425,g0.85,150
shot $D land_front $L --jumpt=1.06 --lineuprot=0 --camxyz=150.425,g1.1,152.6,150.425,g0.85,150
echo "C: готово"
