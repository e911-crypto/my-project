#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
while ! grep -q "W: готово" $S/qv.log 2>/dev/null; do sleep 5; done
. $S/seq.sh
seqshot $S/anim5 jump_back 40 --nolabels --hour=12 --sim=1 --speed=1 --wind=4 --lineup=150,150 --lineupnames=персонаж,Еркабаев --lineuppose=jump --lineuprot=0 --camxyz=150.45,g1.15,146.6,150.45,g0.95,150
echo "J: готово"
