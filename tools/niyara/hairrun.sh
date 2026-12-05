#!/bin/bash
# hairrun.sh <out>: причёска по маске → брови/ресницы → сверка масок
S=/tmp/claude-0/s/704453742176/scratchpad; cd $S; export PYTHONPATH=bpy_site:mp_site
python3 work/hair_gen2.py -- $S/reom/_e.blend $S/reom/_h.blend $S/reom/mc_G6 2>&1 | grep "с изображения\|КОНТРОЛЬ\|rror\|Trace" -A4 | grep -v "use_nodes\|Deprec"
python3 work/brows_lashes.py -- $S/reom/_h.blend $S/reom/$1.blend 2>&1 | grep "rror\|Trace" -A4
python3 work/maskcmp.py -- $S/reom/$1.blend $S/reom/mc_$1 0 2>&1 | grep "ВОЛОСЫ\|КОЖА\|волосы есть\|rror\|Trace" -A3
