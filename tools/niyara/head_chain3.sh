cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
N=2048 TSIG=60 GCL=0.08 CORE=none timeout 3000 python3 work/head_mosaic.py -- reom/fitU.blend reom/head_mos_U.png 2>&1 | grep -E "rror|Trace"
MOS=reom/head_mos_U.png python3 work/head_merge.py $S/reom/head_merged.png 2>&1 | grep -E "rror|Trace"
HB=reom/fitU.blend python3 work/head_transfer.py -- reom/V70s.blend reom/V73s.blend 2>&1 | grep -E "перенос|rror"
python3 work/set_face_tex.py -- reom/V73s.blend reom/V73f.blend $S/reom/head_merged.png 2>&1 | grep rror
DET=0.5 KEEP=0 python3 work/uniform_skin.py -- reom/V73f.blend reom/V73w.blend 2>&1 | grep -E "rror"; R0=0.45 R1=0.72 python3 work/skin_detail.py -- reom/V73w.blend reom/V73n.blend 2>&1 | grep rror
python3 work/set_face_tex.py -- reom/V73n.blend reom/_bald6.blend $S/reom/head_merged.png bald 2>&1 | grep rror
THREADS=4 python3 work/rend2.py -- $S/reom/_bald6.blend $S/reom/bald4_V73.png head 0 90 180 270 2>&1 | grep -iE "error"; ls -la reom/bald4_V73.png
