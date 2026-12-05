#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
. $S/shotlib.sh
F="--nolabels --noblink --hour=11 --month=9 --weather=clear --sim=2 --speed=1 --wind=0 --lineup=150,150 --lineupnames=персонаж --lineuppose=stand --lineuprot=0"
shot $S/eyes $1 $F --camxyz=149.968,g1.765,150.3,149.968,g1.763,150 --camfov=11 $2
