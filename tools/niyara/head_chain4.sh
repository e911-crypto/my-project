cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
HEAD=reom/fitT.blend timeout 2400 python3 work/fit_cams_sil.py -- "b3panel_2:-1,0,0:0,0,1:0.22" "b4panelB_3:1,0,0:0,0,1:0.22" "b3panel_1:0,1,0:0,0,1:0.22" 2>&1 | grep -E "силуэт|rror"
N=2048 TSIG=60 GCL=0.08 CORE=none timeout 3000 python3 work/head_mosaic.py -- reom/fitT.blend reom/head_mos_T.png 2>&1 | grep -E "rror|Trace"
MOS=reom/head_mos_T.png python3 work/head_merge.py $S/reom/head_merged.png 2>&1 | grep -E "rror|Trace"
HB=reom/fitT.blend python3 work/head_abs.py -- reom/V70s.blend reom/V74s.blend 2>&1 | grep -E "голова|rror"
python3 work/set_face_tex.py -- reom/V74s.blend reom/V74f.blend $S/reom/head_merged.png 2>&1 | grep rror
DET=0.5 KEEP=0 python3 work/uniform_skin.py -- reom/V74f.blend reom/V74w.blend 2>&1 | grep -E "rror"; R0=0.45 R1=0.72 python3 work/skin_detail.py -- reom/V74w.blend reom/V74n.blend 2>&1 | grep rror
python3 work/set_face_tex.py -- reom/V74n.blend reom/_bald7.blend $S/reom/head_merged.png bald 2>&1 | grep rror
THREADS=4 python3 work/rend2.py -- $S/reom/_bald7.blend $S/reom/bald4_V74.png head 0 90 180 270 2>&1 | grep -iE "error"
CAMS=ref3/cams_fig.json ONLY=b4panelA_0,b34L,bprofL,bprofR timeout 2400 python3 work/bald_cmp.py -- reom/_bald7.blend reom/cmpG 2>&1 | grep -E "совпадение|rror|Trace"
python3 -c "
from PIL import Image; im=Image.open('$S/reom/cmpG.png'); w,h=im.size; im.resize((1300,int(h*1300/w))).save('$S/reom/cmpG_s.jpg',quality=90)"
ls -la reom/bald4_V74.png reom/cmpG_s.jpg
