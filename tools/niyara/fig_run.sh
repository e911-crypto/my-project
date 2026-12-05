#!/bin/bash
# fig_run.sh <имя> '<морфы json>' : телосложение → пропорции → ноги вместе → комплект → поза → кадры
S=/tmp/claude-0/s/704453742176/scratchpad; cd $S; export PYTHONPATH=bpy_site:mp_site; N=$1
MORPHS="$2" python3 work/body_morph.py -- $S/reom/V7.blend $S/reom/${N}m.blend 2>&1 | grep "rror\|Trace" -A3
HIPJ=0.545 ANKLE=0.064 KNEE=0.282 python3 work/canon4.py -- $S/reom/${N}m.blend $S/reom/${N}k.blend 2>&1 | grep "ЗАМЕРЫ\|rror\|Trace" -A4
python3 work/legs_together.py -- $S/reom/${N}k.blend $S/reom/${N}l.blend 2>&1 | grep "rror\|Trace" -A3
python3 work/shoulders_relax.py -- $S/reom/${N}l.blend $S/reom/${N}.blend ${SHF:-20} ${SHD:-6} 2>&1 | grep "плечи\|rror\|Trace" -A3
python3 -c "
import json, numpy as np
S='$S/'; j=json.load(open(S+'reom/${N}k_canon.json')); P=np.load(S+'reom/mh_on_reomG.npy'); P=np.array([0,0.0,j['floor']])+(P-np.array([0,0.0,j['floor_before']]))*j['k']; np.save(S+'reom/mh_on_canon.npy',P)"
UNDER=1 VNECK=1 LEGFILL=12 BAREFOOT=1 TOPCOL="${COL:-[118, 160, 214]}" LEGCOL="${COL:-[118, 160, 214]}" EDGE=0.006 python3 work/cloth_sport.py -- $S/reom/${N}.blend $S/reom/mh_on_canon.npy $S/reom/${N}c.blend 2>&1 | grep "ИТОГ\|rror\|Trace" -A6 | grep -v "use_nodes\|Deprec"
python3 work/pose_arms.py -- $S/reom/${N}c.blend $S/reom/${N}p.blend ${ARM:-13} 2>&1 | grep "КОНТРОЛЬ\|rror\|Trace" -A3
FZ=0.95 SPP=32 DIST=4.3 RESX=400 RESY=960 python3 work/rend.py -- $S/reom/${N}p.blend $S/reom/fig_${N}.png full 0 35 -90 180 2>&1 | grep -i "error\|Traceback" -A5
echo FIG_DONE
