#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
. $S/shotlib.sh
F="--nolabels --noblink --hour=11 --month=9 --weather=clear --sim=2 --speed=1 --wind=0 --lineup=150,150 --lineupnames=персонаж --lineuppose=stand --lineuprot=0"
shot $S/eyes $1 $F $2 --camxyz=150.0,g1.775,150.42,150,g1.772,150 --camfov=17
echo EYES готово
