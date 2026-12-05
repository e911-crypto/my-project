#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
. $S/shotlib.sh
D=$S/mh_game
L="--nolabels --hour=12 --sim=1 --speed=1 --lineup=150,150 --lineupnames=персонаж,персонаж,Еркабаев,Опперман,Рассказов"
shot $D lineup $L --camxyz=151.7,g1.5,146.2,151.7,g1.1,150
shot $D close $L --camxyz=151.3,g1.45,147.9,151.3,g1.25,150
shot $D back $L --lineuprot=0 --camxyz=151.3,g1.3,147.9,151.3,g1.0,150
echo "R: готово"
