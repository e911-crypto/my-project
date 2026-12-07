cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
FACEX=0.03 SKIP=b3panel_1,b3panel_2,b4panelB_3 LAM=120 timeout 3000 python3 work/dense_skull.py -- reom/fitT.blend reom/fitX.blend 7 2>&1 | grep -E "проход 0|проход 7|сдвиг|rror"
N=2048 TSIG=60 GCL=0.08 CORE=none timeout 3000 python3 work/head_mosaic.py -- reom/fitX.blend reom/head_mos_X.png 2>&1 | grep -E "rror|Trace"
TOPROWS=40 ZTOP=0.012 FEATHER=32 MOS=reom/head_mos_X.png HEADBL=reom/fitX.blend python3 work/head_merge.py $S/reom/head_merged.png 2>&1 | grep -E "rror|Trace"
W0=0.255 W1=0.215 HB=reom/fitX.blend python3 work/head_abs.py -- reom/V70s.blend reom/V78s.blend 2>&1 | grep -E "голова|rror"
python3 work/set_face_tex.py -- reom/V78s.blend reom/V78f.blend $S/reom/head_merged.png 2>&1 | grep rror
DET=0.5 KEEP=0 python3 work/uniform_skin.py -- reom/V78f.blend reom/V78w.blend 2>&1 | grep -E "rror"; R0=0.45 R1=0.72 python3 work/skin_detail.py -- reom/V78w.blend reom/V78k.blend 2>&1 | grep rror
CONC=1.5 python3 work/nose_straight.py -- reom/V78k.blend reom/V78n.blend 2>&1 | grep -E "стало|rror"
python3 work/set_face_tex.py -- reom/V78n.blend reom/_bald11.blend $S/reom/head_merged.png bald 2>&1 | grep rror
THREADS=4 python3 work/rend2.py -- $S/reom/_bald11.blend $S/reom/bald4_V78.png head 0 90 180 270 2>&1 | grep -iE "error"
CAMS=ref3/cams_fig.json ONLY=b4panelA_0,b34L timeout 2400 python3 work/bald_cmp.py -- reom/_bald11.blend reom/cmpI 2>&1 | grep -E "совпадение|rror"
ls -la reom/bald4_V78.png reom/cmpI.png
