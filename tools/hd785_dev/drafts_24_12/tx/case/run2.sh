#!/bin/bash
# одна сборка: внутренности → корпус → общая сборка → касания
cd /home/user/my-project; export S=/tmp/claude-0/s/980377828174/scratchpad; export R=$S/w520
export PYTHONPATH=$S/bpy_site:$S/mp_site:$S/sk_site:$S/cv_site:/home/user/my-project/tools/blender:$R/sim/py OMP_NUM_THREADS=1 HD785_CACHE=$R/cache HD785_ENV=$R/env
cd $R/tx/case
timeout 900 python3 $R/tx/inner/build.py > inner2.log 2>&1; echo "inner $?" >> inner2.log
timeout 1200 python3 unit.py $R/tx/case/unit2.blend 2.5 > unit2.log 2>&1 || { echo "СБОЙ корпуса" >> unit2.log; exit 1; }
timeout 300 python3 all2.py > all2.log 2>&1 || exit 2
Q=/home/user/my-project/tools/blender/qa/overlap.py
BLEND=$R/tx/case/all2.blend A=inner B=tx DEPTH=0.15 timeout 900 python3 $Q > ov_in2.txt 2>&1
BLEND=$R/tx/case/all2.blend A=ctrl B=tx,inner DEPTH=0.3 timeout 900 python3 $Q > ov_ct2.txt 2>&1
echo ГОТОВО
