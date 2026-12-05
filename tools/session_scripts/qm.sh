#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
while ! grep -q "L: готово" $S/ql.log 2>/dev/null; do sleep 5; done
. $S/shotlib.sh
D=$S/terr
shot $D pit_edge --nolabels --hour=13 --sim=1 --speed=1 --camxyz=-60,g14,-40,-200,g-30,-140
shot $D bench_close --nolabels --hour=13 --sim=1 --speed=1 --camxyz=-120,g4,-90,-150,g-4,-120
shot $D pad_ground --nolabels --hour=13 --sim=1 --speed=1 --camxyz=120,g1.7,140,128,g0.2,147
echo "M: готово"
