#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
. $S/shotlib.sh
D=$S/mh_game3
L="--nolabels --hour=12 --sim=1 --speed=1 --lineup=150,150 --lineupnames=персонаж,персонаж"
shot $D hands $L --camxyz=150.45,g1.05,148.9,150.45,g0.8,150
shot $D faces $L --camxyz=150.45,g1.6,148.6,150.45,g1.5,150
echo "U: готово"
. $S/seq.sh
seqshot $S/anim3 strands 20 --nolabels --hour=12 --sim=1 --speed=1 --wind=12 --lineup=150,150 --lineupnames=персонаж --lineuprot=150 --camxyz=149.6,g1.65,148.6,150.0,g1.42,150
echo "S: готово"
