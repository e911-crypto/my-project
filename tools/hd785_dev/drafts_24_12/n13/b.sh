#!/bin/bash
cd /home/user/my-project; export S=/tmp/claude-0/s/980377828174/scratchpad; export R=$S/w520
export PYTHONPATH=$S/bpy_site:$S/mp_site:$S/sk_site:$S/cv_site:/home/user/my-project/tools/blender:/home/user/my-project/tools/hd785_dev/engine:$R/sim/py OMP_NUM_THREADS=1 HD785_CACHE=$R/cache HD785_ENV=$R/env HD785_ESN=519382 HD785_SERIAL=DB1A0147
(for u in housing fsupport; do timeout 1500 python3 tools/hd785_dev/engine/eng_units.py build $R/n13 $u > $R/n13/b_$u.log 2>&1; echo "$u $?"; done) &
(timeout 1500 python3 tools/hd785_dev/engine/eng_units.py build $R/n13 waterpump > $R/n13/b_wp.log 2>&1; echo "насос $?") &
wait
