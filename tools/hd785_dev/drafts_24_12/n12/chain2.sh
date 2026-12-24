#!/bin/bash
cd /home/user/my-project; export S=/tmp/claude-0/s/980377828174/scratchpad; export R=$S/w520
export PYTHONPATH=$S/bpy_site:$S/mp_site:$S/sk_site:$S/cv_site:/home/user/my-project/tools/blender:/home/user/my-project/tools/hd785_dev/engine:$R/sim/py OMP_NUM_THREADS=1 HD785_CACHE=$R/cache HD785_ENV=$R/env HD785_ESN=519382 HD785_SERIAL=DB1A0147
timeout 1200 python3 tools/hd785_dev/engine/eng_units.py swap $R/sim/st/eng_ab.blend $R/n12 $R/sim/st/eng_t2.blend housing > $R/n12/swap2.log 2>&1; echo "swap $?"
timeout 1500 python3 $R/n12/rq2.py > $R/n12/rq2.log 2>&1; echo "отверстия $?"
BLEND=$R/sim/st/eng_ac.blend A=housing,starters,harness,fsupport B=/. DEPTH=0.8 TOP=90 timeout 1200 python3 tools/blender/qa/overlap.py > $R/n12/ov2.txt 2>&1; echo "касания $?"
