#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
. $S/shotlib.sh
D=$S/env1
shot $D campus --hour=12.5 --sim=0 --cam=240,g3,165,-150,20,240
shot $D excavator --hour=11 --sim=0 --cam=-498,g6,-128,140,14,42
shot $D rmu --hour=9.3 --sim=0 --cam=140,g4,80,-120,18,110
echo "ENV: готово"
