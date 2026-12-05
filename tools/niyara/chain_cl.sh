#!/bin/bash
S=/tmp/claude-0/s/704453742176/scratchpad; cd $S; export PYTHONPATH=bpy_site:mp_site
H=${1:-S17}; T=${2:-b}
python3 work/cloth_sport.py -- $S/reom/$H.blend $S/reom/mh_on_reomG.npy $S/reom/N1$T.blend 2>&1 | grep "КОНТРОЛЬ\|ИТОГ\|топ поверх\|rror\|Trace" -A3 | grep -v "use_nodes\|Deprec"
python3 work/pose_arms.py -- $S/reom/N1$T.blend $S/reom/N2$T.blend 12 2>&1 | grep "КОНТРОЛЬ\|rror\|Trace" -A3
SPP=32 python3 work/rend.py -- $S/reom/N2$T.blend $S/reom/r_N2$T.png full 0 35 180 2>&1 | grep -i "error\|Traceback" -A5
echo CL_DONE
