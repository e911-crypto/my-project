#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
. $S/shotlib.sh
F="--nolabels --noblink --hour=11 --month=9 --weather=clear --sim=2 --speed=1 --wind=0 --lineup=150,150 --lineupnames=персонаж --lineuppose=stand"
shot $S/face5 front $F --lineuprot=0 --camxyz=150.0,g1.66,150.75,150,g1.63,150 --camfov=24
echo FACE5 готово
