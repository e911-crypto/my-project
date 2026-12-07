cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
EARS=2 TOPROWS=40 ZTOP=0.02 FEATHER=60 GLO=0.7 GHI=1.4 MOS=reom/head_mos_Y.png HEADBL=reom/fitY.blend python3 work/head_merge.py $S/reom/head_merged.png 2>&1 | grep -E "rror|Trace"
W0=0.255 W1=0.215 HB=reom/fitY.blend python3 work/head_abs.py -- reom/V70s.blend reom/V79s.blend 2>&1 | grep -E "голова|rror"
python3 work/set_face_tex.py -- reom/V79s.blend reom/V79f.blend $S/reom/head_merged.png 2>&1 | grep rror
DET=0.5 KEEP=0 python3 work/uniform_skin.py -- reom/V79f.blend reom/V79w.blend 2>&1 | grep -E "rror"; R0=0.45 R1=0.72 python3 work/skin_detail.py -- reom/V79w.blend reom/V79k.blend 2>&1 | grep rror
CONC=1.5 python3 work/nose_straight.py -- reom/V79k.blend reom/V79n.blend 2>&1 | grep -E "стало|rror"
python3 work/set_face_tex.py -- reom/V79n.blend reom/_bald12.blend $S/reom/head_merged.png bald 2>&1 | grep rror
THREADS=4 python3 work/rend2.py -- $S/reom/_bald12.blend $S/reom/bald4_V79.png head 0 90 180 270 2>&1 | grep -iE "error"
CAMS=ref3/cams_fig.json ONLY=b4panelA_0,b34L timeout 2400 python3 work/bald_cmp.py -- reom/_bald12.blend reom/cmpJ 2>&1 | grep -E "совпадение|rror"
ls -la reom/bald4_V79.png reom/cmpJ.png
