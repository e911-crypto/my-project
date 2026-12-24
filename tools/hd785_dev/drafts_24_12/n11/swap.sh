#!/bin/bash
cd /home/user/my-project; export S=/tmp/claude-0/s/980377828174/scratchpad; export R=$S/w520
export PYTHONPATH=$S/bpy_site:$S/mp_site:$S/sk_site:$S/cv_site:/home/user/my-project/tools/blender:/home/user/my-project/tools/hd785_dev/engine:$R/sim/py OMP_NUM_THREADS=1 HD785_CACHE=$R/cache HD785_ENV=$R/env HD785_ESN=519382 HD785_SERIAL=DB1A0147
df -h $S | tail -1
timeout 1200 python3 tools/hd785_dev/engine/eng_units.py swap $R/sim/st/eng_z.blend $R/n11 $R/sim/st/eng_aa.blend block ecu fsupport harness waterpump > $R/n11/swap.log 2>&1; echo "swap $?"
grep -a "было\|ИТОГО\|СОВП\|Error" $R/n11/swap.log | tail -9 | cut -c1-200
BLEND=$R/sim/st/eng_aa.blend A=waterpump,fsupport,ecu,harness B=/. DEPTH=0.8 TOP=60 timeout 900 python3 tools/blender/qa/overlap.py > $R/n11/ov.txt 2>&1; echo "касания $?"
grep -a "^IN\|PAIRS" $R/n11/ov.txt | cut -c1-170 | head -45
