#!/bin/bash
cd /home/user/my-project
bash $R/tx/fx/t14.sh && python3 $R/tx/fx/ck14.py 2>&1 | grep -aE "ИТОГ|Error"
export PYTHONPATH=$PYTHONPATH; export BLEND=$R/show/show_v14.blend
COLS=$(python3 - <<'P'
import bpy,os
with bpy.data.libraries.load(os.environ["BLEND"]) as (a,b): print("COLS="+",".join(c for c in a.collections if c not in ("Collection","Scene Collection")))
P
)
export COLS=$(echo "$COLS" | grep -a "^COLS=" | cut -c6-)
env NP=3 TOP=400 DEPTH=0.4 A='chassis/^frame_weldment' B="$COLS" python3 tools/blender/qa/overlap.py > $R/tx/fx/v14_fr.txt 2>&1
env NP=3 TOP=400 DEPTH=0.4 A=guards,cooling,stairway,cowl B="$COLS" python3 tools/blender/qa/overlap.py > $R/tx/fx/v14_un.txt 2>&1
echo "касания посчитаны"
