#!/bin/bash
cd /home/user/my-project; export S=/tmp/claude-0/s/980377828174/scratchpad; export R=$S/w520
export PYTHONPATH=$S/bpy_site:$S/mp_site:$S/sk_site:$S/cv_site:/home/user/my-project/tools/blender:/home/user/my-project/tools/hd785_dev/engine:$R/sim/py OMP_NUM_THREADS=1 HD785_CACHE=$R/cache HD785_ENV=$R/env HD785_ESN=519382 HD785_SERIAL=DB1A0147
timeout 1500 python3 tools/hd785_dev/engine/eng_units.py build $R/n13 waterpump > $R/n13/b_wp.log 2>&1; echo "насос $?"
timeout 170 python3 $R/n13/ck.py 2>&1 | grep -a "кронштейн 27\|wp_br"
python3 - <<'P'
import json,os; R=os.environ["R"]; f=R+"/n13/waterpump.req.json"; q=json.load(open(f)); print("заявки насоса",[x["host"][:34] for x in q])
P
timeout 1500 python3 tools/hd785_dev/engine/eng_units.py swap $R/sim/st/eng_ac.blend $R/n13 /tmp/claude-0/s/980377828174/scratchpad/w520/sim/st/eng_ad.blend housing fsupport waterpump > $R/n13/swap.log 2>&1; echo "замена $?"
tail -n 12 $R/n13/swap.log | cut -c1-200
