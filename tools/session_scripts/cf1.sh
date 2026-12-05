#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
. $S/shotlib.sh
L="--nolabels --hour=12 --sim=1 --speed=1 --wind=2 --lineup=150,150 --lineupnames=Еркабаев --lineuprot=180"
shot $S/cf1 neck_back $L --camxyz=150.12,g1.62,150.75,150,g1.5,150
shot $S/cf1 hem_back $L --camxyz=150.15,g1.05,151.3,150,g0.95,150
shot $S/cf1 full_back $L --camxyz=150.3,g1.2,152.6,150,g0.95,150
echo CF1 готово
