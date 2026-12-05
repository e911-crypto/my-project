#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
. $S/shotlib.sh
L="--nolabels --hour=12 --sim=1 --speed=1 --wind=2 --lineup=150,150 --lineupnames=Еркабаев"
shot $S/cf11 hem_back $L --lineuprot=180 --camxyz=150.15,g1.05,151.3,150,g0.95,150
shot $S/cf11 hem_side $L --lineuprot=90 --camxyz=150.15,g1.05,151.3,150,g0.95,150
echo CF11 готово
