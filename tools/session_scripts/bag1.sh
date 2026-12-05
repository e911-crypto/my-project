#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
. $S/shotlib.sh
L="--nolabels --hour=12 --sim=2 --speed=1 --wind=2 --lineup=150,150 --lineupnames=Еркабаев"
shot $S/bag1 shoulder $L --bagmode=side --lineuprot=0 --camxyz=148.9,g1.2,152.0,150,g1.0,150
shot $S/bag1 back $L --bagmode=back --lineuprot=150 --camxyz=149.2,g1.25,152.1,150,g1.05,150
shot $S/bag1 hand $L --bagmode=hand --lineuprot=0 --camxyz=148.9,g1.2,152.0,150,g1.0,150
echo BAG1 готово
