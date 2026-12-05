#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
while ! grep -q "Q5: готово" $S/q5.log 2>/dev/null; do sleep 3; done
. $S/shotlib.sh
shot $S/chk6 head_front --nolabels --hour=12 --sim=1 --speed=1 --wind=2 --lineup=150,150 --lineupnames=Еркабаев --lineuprot=0 --camxyz=150.0,g1.95,150.85,150.0,g1.8,150
shot $S/chk6 crouch_front --nolabels --hour=12 --sim=1 --speed=1 --wind=4 --lineup=150,150 --lineupnames=персонаж,Еркабаев --lineuppose=jump --jumpt=0.30 --lineuprot=0 --camxyz=150.425,g1.1,152.6,150.425,g0.85,150
echo "Q6: готово"
