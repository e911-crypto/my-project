cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
N=2048 TSIG=60 GCL=0.08 CORE=none timeout 3000 python3 work/head_mosaic.py -- reom/fitW.blend reom/head_mos_W.png 2>&1 | grep -E "rror|Trace"
ZTOP=0.012 FEATHER=32 MOS=reom/head_mos_W.png python3 work/head_merge.py $S/reom/head_merged.png 2>&1 | grep -E "шов|уши|тон|rror|Trace"
python3 work/set_face_tex.py -- reom/V75s.blend reom/V77f.blend $S/reom/head_merged.png 2>&1 | grep rror
DET=0.5 KEEP=0 python3 work/uniform_skin.py -- reom/V77f.blend reom/V77w.blend 2>&1 | grep -E "rror"; R0=0.45 R1=0.72 python3 work/skin_detail.py -- reom/V77w.blend reom/V77k.blend 2>&1 | grep rror
CONC=1.5 python3 work/nose_straight.py -- reom/V77k.blend reom/V77n.blend 2>&1 | grep -E "стало|rror"
python3 work/set_face_tex.py -- reom/V77n.blend reom/_bald10.blend $S/reom/head_merged.png bald 2>&1 | grep rror
THREADS=4 python3 work/rend2.py -- $S/reom/_bald10.blend $S/reom/bald4_V77.png head 0 90 180 270 2>&1 | grep -iE "error"; ls -la reom/bald4_V77.png
