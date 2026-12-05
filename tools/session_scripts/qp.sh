#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
while ! grep -q "O: готово" $S/qo.log 2>/dev/null; do sleep 5; done
. $S/seq.sh
D=$S/anim2
seqshot $D figure_hair 20 --nolabels --hour=12 --sim=1 --speed=1 --wind=12 --lineup=150,150 --lineupnames=персонаж --camxyz=150.0,g1.6,148.4,150.0,g1.45,150
seqshot $D flags 20 --nolabels --hour=12 --sim=1 --speed=1 --wind=9 --camxyz=150.5,g6.5,150.5,155.5,g8.2,159.5
echo "P: готово"
