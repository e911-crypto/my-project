#!/bin/bash
# round.sh <src> <dst> [iters]: разметка src → подгонка → текстура → материалы → dst, затем измерение dst
S=/tmp/claude-0/s/704453742176/scratchpad; cd $S; export PYTHONPATH=bpy_site:mp_site
fr(){ mkdir -p reom/lmdir_$1; python3 work/reom_front.py -- $S/reom/$1.blend $S/reom/lmdir_$1/front.png >/dev/null 2>&1; rm -f reom/lm_$1.json; python3 /home/user/my-project/tools/faces/landmarks.py dl/face_landmarker.task reom/lmdir_$1 reom/lm_$1.json 2>&1 | grep "размечено"; }
[ -f reom/lm_$1.json ] || fr $1
SRC=reom/$1.blend LM=reom/lm_$1.json DST=reom/_fit.blend ITERS=${3:-4} python3 work/reom_fit.py 2>&1 | grep "итог\|смещения"
SRC=reom/_fit.blend python3 work/reom_tex.py 2>&1 | grep "тон"
SRC=reom/_fit.blend DST=reom/$2.blend python3 work/reom_mat.py 2>&1 | grep -i "error"
fr $2; python3 work/lmcmp.py reom/lm_$2.json
