#!/bin/bash
S=/tmp/claude-0/s/704453742176/scratchpad; cd $S; export PYTHONPATH=bpy_site:mp_site; export EMI=0.7
F=$1; O=$2
SRC=reom/$F.blend python3 work/reom_tex.py 2>&1 | grep "ухо\|rror\|Trace" -A3
SRC=reom/$F.blend DST=reom/_m.blend python3 work/reom_mat.py 2>&1 | grep -i "error"
python3 work/reom_eyes.py -- $S/reom/_m.blend $S/reom/_e.blend 2>&1 | grep "rror"
work/chain6.sh $O
