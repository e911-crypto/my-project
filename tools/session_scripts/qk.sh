#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
. $S/shotlib.sh
D=$S/veh
shot $D lot_day --nolabels --hour=13 --sim=1 --speed=1 --camxyz=96,g2.2,148,108,g1.0,155
echo "K: готово"
