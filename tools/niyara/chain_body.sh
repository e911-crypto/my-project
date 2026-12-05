#!/bin/bash
S=/tmp/claude-0/s/704453742176/scratchpad; cd $S; export PYTHONPATH=bpy_site:mp_site
MORPHS='{"Body_ReomFat": 0.5, "Chest_Breast Size": 0.55, "Waist_HipWidth": 0.6, "Legs_ThighSize": 0.5, "Waist_GluteSize": 0.5}' KBODY=0.885 python3 work/reom_body.py -- $S/reom/fitB.blend $S/reom/fitC.blend 2>&1 | grep "замеры"
cp reom/Qc_before_eyes.npy reom/Qc.npy
python3 work/eyes_fit.py -- $S/reom/fitC.blend $S/reom/fitD.blend 2>&1 | grep "после правки"
python3 work/reom_ear.py -- $S/reom/fitD.blend $S/reom/fitE.blend 2>&1 | grep "ухо"
python3 work/cloth_reg.py -- $S/reom/fitE.blend $S/reom/mh_on_reom.npy 2>&1 | grep "притяжение 4\|rror"
work/build2.sh fitE S10 2>&1 | grep "КОНТРОЛЬ\|rror\|Trace"
python3 work/cloth_fit.py -- $S/reom/S10.blend $S/reom/mh_on_reom.npy $S/reom/C4.blend 2>&1 | grep "КОНТРОЛЬ\|ИТОГ\|rror\|Trace" -A3 | grep -v "use_nodes\|Deprec"
echo CHAIN_DONE
