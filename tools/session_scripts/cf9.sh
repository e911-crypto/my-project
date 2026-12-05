#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
. $S/shotlib.sh
L="--nolabels --hour=12 --sim=1 --speed=1 --wind=2 --lineup=150,150 --lineupnames=Еркабаев"
shot $S/cf9 collar_back $L --lineuprot=180 --camxyz=150.06,g1.64,150.5,150,g1.56,150 --camfov=40
shot $S/cf9 collar_front $L --lineuprot=0 --camxyz=150.0,g1.6,150.6,150,g1.56,150 --camfov=40
echo CF9 готово
