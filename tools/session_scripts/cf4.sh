#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
. $S/shotlib.sh
L="--nolabels --hour=12 --sim=1 --speed=1 --wind=0 --lineup=150,150 --lineupnames=Еркабаев --lineuppose=stand"
shot $S/cf4 eyes $L --lineuprot=0 --camxyz=150.0,g1.73,150.38,150,g1.72,150 --camfov=30
shot $S/cf4 ear $L --lineuprot=90 --camxyz=150.0,g1.72,150.45,150,g1.70,150 --camfov=30
echo CF4 готово
