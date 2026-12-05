#!/bin/bash
# Варианты фигуры: форма тела с Antonia → одежда → поза → кадры. Использование: variants.sh [номера…]
S=/tmp/claude-0/s/704453742176/scratchpad; cd $S; export PYTHONPATH=bpy_site:mp_site
declare -A MM GKK
MM[1]='{"Hourglass":0.4,"Breast big":0.1}'
MM[2]='{"Chubby body only":0.25,"Hourglass":0.9,"Hip wide":0.3,"Breast big":0.25}'
MM[3]='{"Chubby body only":0.5,"Hourglass":0.8,"Breast big":0.3,"Thigh full":0.3}'
MM[4]='{"Hip wide":0.8,"Thigh full":0.6,"Hourglass":0.8,"Chubby body only":0.15,"Waist narrow":0.3}'
MM[5]='{"Breast big":0.45,"Hip wide":0.5,"Hourglass":1.0,"Chubby body only":0.2,"Glute scale Y":0.5}'
for i in ${@:-1 2 3 4 5}; do
  echo "=== ВАРИАНТ $i ${MM[$i]}"
  MORPHS="${MM[$i]}" python3 work/body_from.py -- $S/reom/S17.blend $S/reom/V$i.blend 2>&1 | grep "суставы\|бёдра у\|перенос\|ЗАМЕРЫ\|rror\|Trace" -A4
  EDGE=0.006 python3 work/cloth_sport.py -- $S/reom/V$i.blend $S/reom/mh_on_reomG.npy $S/reom/V${i}c.blend 2>&1 | grep "КОНТРОЛЬ\|ИТОГ\|rror\|Trace" -A6 | grep -v "use_nodes\|Deprec"
  python3 work/pose_arms.py -- $S/reom/V${i}c.blend $S/reom/V${i}p.blend 12 2>&1 | grep "КОНТРОЛЬ\|rror\|Trace" -A3
  THREADS=2 SPP=32 DIST=3.95 RESX=400 RESY=960 python3 work/rend.py -- $S/reom/V${i}p.blend $S/reom/fig_V$i.png full 0 35 -90 180 2>&1 | grep -i "error\|Traceback" -A5
done
echo VARIANTS_DONE
