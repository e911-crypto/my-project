#!/bin/bash
cd /home/user/my-project; export S=/tmp/claude-0/s/980377828174/scratchpad; export R=$S/w520
export PYTHONPATH=$S/bpy_site:$S/mp_site:$S/sk_site:$S/cv_site:/home/user/my-project/tools/blender:/home/user/my-project/tools/hd785_dev/engine:$R/sim/py OMP_NUM_THREADS=1 HD785_CACHE=$R/cache HD785_ENV=$R/env HD785_ESN=519382 HD785_SERIAL=DB1A0147
timeout 600 python3 tools/hd785_dev/engine/eng_units.py build $R/n13 housing fsupport starters > $R/n13/b_housing.log 2>&1; echo "картер $?"; grep -a ИТОГО $R/n13/b_housing.log
timeout 170 python3 $R/n13/ck.py 2>&1 | grep -a "fwh\|H\. " | cut -c1-200
timeout 1500 python3 tools/hd785_dev/engine/eng_units.py swap $R/sim/st/eng_ac.blend $R/n13 /tmp/claude-0/s/980377828174/scratchpad/w520/sim/st/eng_ad.blend housing fsupport waterpump starters > $R/n13/swap.log 2>&1; echo "замена $?"
grep -a "ЗАЯВ\|ИТОГО" $R/n13/swap.log | cut -c1-200
for a in housing fsupport,starters; do BLEND=$R/sim/st/eng_ad.blend A=$a B=/. DEPTH=0.5 TOP=90 timeout 580 python3 tools/blender/qa/overlap.py > $R/n13/ov_${a%%,*}.txt 2>&1; grep -a "IN \|PAIRS" $R/n13/ov_${a%%,*}.txt | grep -av "damper_bolt" | cut -c1-180; done
