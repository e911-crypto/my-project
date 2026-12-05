#!/bin/bash
S=/tmp/claude-0/s/704453742176/scratchpad; cd $S; export PYTHONPATH=bpy_site:mp_site; export EMI=0.7
python3 work/ear_fit3.py -- $S/reom/fitE.blend $S/reom/fitF.blend 2>&1 | grep "после"
DELTA_ONLY=1 MORPHS='{"Body_ReomFat": -0.32, "Chest_Breast Size": -0.15, "Waist_HipWidth": 0.10, "Legs_ThighSize": -0.20, "Waist_GluteSize": -0.05}' KBODY=0.885 python3 work/reom_body.py -- $S/reom/fitF.blend $S/reom/fitG.blend 2>&1 | grep "замеры"
work/build2.sh fitG S17 2>&1 | grep "КОНТРОЛЬ\|rror\|Trace" -A3 | grep -v "use_nodes\|Deprec"
for v in 0 3; do python3 work/shot.py -- $S/reom/S17.blend $S/reom/shot_S17_v$v.png $v 48 >/dev/null 2>&1; python3 work/pair.py reom/shot_S17_v$v.png $v reom/pair_S17_v$v.png; done
python3 work/cloth_sport.py -- $S/reom/S17.blend $S/reom/mh_on_reomG.npy $S/reom/N1.blend 2>&1 | grep "КОНТРОЛЬ\|ИТОГ\|rror\|Trace" -A3 | grep -v "use_nodes\|Deprec"
python3 work/pose_arms.py -- $S/reom/N1.blend $S/reom/N2.blend 12 2>&1 | grep "рука\|КОНТРОЛЬ\|rror\|Trace" -A3
SPP=40 python3 work/rend.py -- $S/reom/N2.blend $S/reom/r_N2.png full 0 30 90 180 2>&1 | grep -i "error\|Traceback"
echo CHAIN2_DONE
