cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
FACEX=0.045 SKIP=b3panel_1,b3panel_2,b4panelB_3 LAM=250 timeout 2400 python3 work/dense_skull.py -- reom/fitT.blend reom/fitW.blend 3 2>&1 | grep -E "проход 0|проход 3|сдвиг|rror"
N=2048 TSIG=60 GCL=0.08 CORE=none timeout 3000 python3 work/head_mosaic.py -- reom/fitW.blend reom/head_mos_W.png 2>&1 | grep -E "rror|Trace"
MOS=reom/head_mos_W.png python3 work/head_merge.py $S/reom/head_merged.png 2>&1 | grep -E "тон шеи|rror|Trace"
HB=reom/fitW.blend python3 work/head_abs.py -- reom/V70s.blend reom/V75s.blend 2>&1 | grep -E "голова|rror"
python3 work/set_face_tex.py -- reom/V75s.blend reom/V75f.blend $S/reom/head_merged.png 2>&1 | grep rror
DET=0.5 KEEP=0 python3 work/uniform_skin.py -- reom/V75f.blend reom/V75w.blend 2>&1 | grep -E "цвет|rror"; R0=0.45 R1=0.72 python3 work/skin_detail.py -- reom/V75w.blend reom/V75n.blend 2>&1 | grep rror
python3 work/set_face_tex.py -- reom/V75n.blend reom/_bald8.blend $S/reom/head_merged.png bald 2>&1 | grep rror
THREADS=4 python3 work/rend2.py -- $S/reom/_bald8.blend $S/reom/bald4_V75.png head 0 90 180 270 2>&1 | grep -iE "error"
CAMS=ref3/cams_fig.json ONLY=b4panelA_0,b34L,bprofL,bprofR timeout 2400 python3 work/bald_cmp.py -- reom/_bald8.blend reom/cmpH 2>&1 | grep -E "совпадение|rror|Trace"
python3 -c "
from PIL import Image; im=Image.open('$S/reom/cmpH.png'); w,h=im.size; im.resize((1300,int(h*1300/w))).save('$S/reom/cmpH_s.jpg',quality=90)"
ls -la reom/bald4_V75.png reom/cmpH_s.jpg
