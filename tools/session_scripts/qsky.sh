#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
while ! grep -q "W3: готово" $S/qw3.log 2>/dev/null; do sleep 3; done
. $S/shotlib.sh
D=$S/sky1
shot $D noon_clear --hour=12.5 --sim=0 --weather=clear --cam=240,g3,165,-150,8,240
shot $D evening --hour=16.3 --sim=0 --weather=clear --cam=-470,-70,-230,-30,12,560
shot $D cloudy --hour=12.5 --sim=0 --weather=cloudy --cam=240,g3,165,-150,8,240
echo "SKY: готово"
