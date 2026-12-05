#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
. $S/shotlib.sh
shot $S/chk7 head_front --nolabels --hour=12 --sim=1 --speed=1 --wind=2 --lineup=150,150 --lineupnames=Еркабаев --lineuprot=0 --camxyz=150.0,g1.95,150.85,150.0,g1.8,150
shot $S/chk7 head_back --nolabels --hour=12 --sim=1 --speed=1 --wind=2 --lineup=150,150 --lineupnames=Еркабаев --lineuprot=180 --camxyz=150.0,g1.95,150.85,150.0,g1.8,150
echo "Q7: готово"
