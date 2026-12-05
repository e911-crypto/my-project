#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
. $S/shotlib.sh
D=$S/mh_game2
L="--nolabels --hour=12 --sim=1 --speed=1 --lineup=150,150 --lineupnames=персонаж,персонаж,Еркабаев,Опперман,Рассказов"
shot $D lineup $L --camxyz=151.7,g1.5,146.2,151.7,g1.1,150
shot $D close $L --camxyz=151.3,g1.5,147.9,151.3,g1.3,150
shot $D side $L --lineuprot=90 --camxyz=151.7,g1.5,146.6,151.7,g1.2,150
echo "T: готово"
. $S/seq.sh
seqshot $S/anim3 strands 20 --nolabels --hour=12 --sim=1 --speed=1 --wind=12 --lineup=150,150 --lineupnames=персонаж --lineuprot=150 --camxyz=149.6,g1.65,148.6,150.0,g1.42,150
echo "S: готово"
