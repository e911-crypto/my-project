#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad

. $S/seq.sh
D=$S/anim
seqshot $D hair_wind 18 --nolabels --hour=12 --sim=1 --speed=1 --wind=12 --lineup=150,150 --lineupnames=персонаж,персонаж --camxyz=150.25,g1.62,148.5,150.25,g1.5,150
seqshot $D walk_cloth 18 --nolabels --hour=12 --sim=1 --speed=1 --wind=9 --lineup=150,150 --lineupnames=персонаж,Еркабаев --lineupwalk --camxyz=149.0,g1.2,147.8,150.6,g0.95,150.2
echo "O: готово"
