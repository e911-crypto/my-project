cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
N=2048 TSIG=60 GCL=0.08 CORE=none timeout 3000 python3 work/head_mosaic.py -- reom/fitT.blend reom/head_mos_T.png 2>&1 | grep -E "rror|Trace"
MOS=reom/head_mos_T.png python3 work/head_merge.py $S/reom/head_merged.png 2>&1 | grep -E "тон|лицо|rror|Trace"
python3 work/set_face_tex.py -- reom/V70s.blend reom/V72f.blend $S/reom/head_merged.png 2>&1 | grep rror
DET=0.5 KEEP=0 python3 work/uniform_skin.py -- reom/V72f.blend reom/V72w.blend 2>&1 | grep -E "rror"; R0=0.45 R1=0.72 python3 work/skin_detail.py -- reom/V72w.blend reom/V72n.blend 2>&1 | grep rror
python3 work/set_face_tex.py -- reom/V72n.blend reom/_bald5.blend $S/reom/head_merged.png bald 2>&1 | grep rror
THREADS=4 python3 work/rend2.py -- $S/reom/_bald5.blend $S/reom/bald4_V72.png head 0 90 180 270 2>&1 | grep -iE "error"; ls -la reom/bald4_V72.png
