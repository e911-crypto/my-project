#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
while ! grep -q "R: готово" $S/qr.log 2>/dev/null; do sleep 5; done
. $S/seq.sh
D=$S/anim3
seqshot $D strands 20 --nolabels --hour=12 --sim=1 --speed=1 --wind=12 --lineup=150,150 --lineupnames=персонаж --lineuprot=150 --camxyz=149.6,g1.65,148.6,150.0,g1.42,150
echo "S: готово"
