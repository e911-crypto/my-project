#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
. $S/shotlib.sh
L="--nolabels --hour=12 --sim=1 --speed=1 --wind=2 --lineup=150,150 --lineupnames=Еркабаев"
shot $S/cf6 neck_back $L --lineuprot=180 --camxyz=150.12,g1.62,150.75,150,g1.5,150
shot $S/cf6 full $L --lineuprot=20 --camxyz=150.3,g1.1,152.6,150,g0.95,150
shot $S/cf6 neck_side $L --lineuprot=90 --camxyz=150.12,g1.62,150.75,150,g1.5,150
shot $S/cf6 eyes $L --lineuprot=0 --camxyz=150.0,g1.73,150.38,150,g1.72,150 --camfov=30
echo CF6 готово
