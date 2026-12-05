#!/bin/bash
# build2.sh <fit> <out>: текстура → материалы → глаза → причёска прядями → брови и ресницы
S=/tmp/claude-0/s/704453742176/scratchpad; cd $S; export PYTHONPATH=bpy_site:mp_site
SRC=reom/$1.blend python3 work/reom_tex.py 2>&1 | grep "поправки\|rror"
SRC=reom/$1.blend DST=reom/_m.blend python3 work/reom_mat.py 2>&1 | grep -i "error"
python3 work/reom_eyes.py -- $S/reom/_m.blend $S/reom/_e.blend 2>&1 | grep "rror"
python3 work/hair_gen2.py -- $S/reom/_e.blend $S/reom/_h.blend $S/reom/mc_G6 2>&1 | grep "КОНТРОЛЬ\|rror\|Trace"
python3 work/brows_lashes.py -- $S/reom/_h.blend $S/reom/$2.blend 2>&1 | grep "бровь\|КОНТРОЛЬ\|rror\|Trace"
