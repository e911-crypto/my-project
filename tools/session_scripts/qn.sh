#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
while ! grep -q "M: готово" $S/qm.log 2>/dev/null; do sleep 5; done
. $S/shotlib.sh
D=$S/fix4
L="--nolabels --hour=12 --sim=1 --speed=1 --lineup=150,150 --lineupnames=персонаж,персонаж,Еркабаев,Опперман,Рассказов"
shot $D close $L --camxyz=151.3,g1.45,147.9,151.3,g1.25,150
shot $D hands $L --camxyz=150.9,g1.0,148.6,150.9,g0.85,150
shot $D walk --nolabels --hour=12 --sim=1 --speed=1 --lineup=150,150 --lineupnames=персонаж,персонаж --lineupwalk --camxyz=149.2,g1.3,147.6,150.6,g1.0,150.2
echo "N: готово"
