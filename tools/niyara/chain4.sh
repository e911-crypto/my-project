#!/bin/bash
S=/tmp/claude-0/s/704453742176/scratchpad; cd $S; export PYTHONPATH=bpy_site:mp_site; export EMI=0.7
O=$1
python3 work/hair_shell.py -- $S/reom/_e.blend $S/reom/_h.blend 2>&1 | grep "КОНТРОЛЬ\|rror\|Trace" -A3
python3 work/brows_lashes.py -- $S/reom/_h.blend $S/reom/$O.blend 2>&1 | grep "КОНТРОЛЬ\|rror\|Trace" -A3
for v in 0 3; do python3 work/shot.py -- $S/reom/$O.blend $S/reom/shot_${O}_v$v.png $v 40 >/dev/null 2>&1; python3 work/pair.py reom/shot_${O}_v$v.png $v reom/pair_${O}_v$v.png; done
python3 -c "
from PIL import Image
S='$S/reom/'
a=Image.open(S+'pair_${O}_v0.png'); b=Image.open(S+'pair_${O}_v3.png'); sh=Image.new('RGB',(a.width, a.height+b.height+6),(255,255,255)); sh.paste(a,(0,0)); sh.paste(b,(0,a.height+6)); sh.save(S+'report_${O}.png')"
echo CHAIN4_DONE
