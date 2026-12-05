#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
. $S/shotlib.sh
L="--nolabels --hour=12 --sim=1 --speed=1 --wind=4 --lineup=150,150 --lineupnames=персонаж,персонаж"
shot $S/chk9 girls_work_front $L --lineuprot=0 --camxyz=150.425,g1.45,152.2,150.425,g1.35,150
shot $S/chk9 girls_work_back $L --lineuprot=180 --camxyz=150.425,g1.45,152.2,150.425,g1.35,150
shot $S/chk9 girls_casual_front $L --lineupoutfit=casual --lineuprot=0 --camxyz=150.425,g1.45,152.2,150.425,g1.35,150
echo "Q9: готово"
