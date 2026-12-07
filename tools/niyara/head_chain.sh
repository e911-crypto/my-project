cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
LAM=250 timeout 2400 python3 work/dense_skull.py -- reom/fitT.blend reom/fitU.blend 4 2>&1 | grep -E "проход 0|проход 4|сдвиг|rror"
ITERS=3 timeout 3000 python3 work/face_fit_bald.py -- reom/fitU.blend reom/fitV.blend 2>&1 | grep -E "до —|проход 3|rror|Trace"
N=2048 TSIG=60 GCL=0.08 CORE=b34L timeout 3000 python3 work/head_mosaic.py -- reom/fitV.blend reom/head_mos_V.png 2>&1 | grep -E "rror|Trace"
python3 work/head_transfer.py -- reom/V70s.blend reom/V71s.blend 2>&1 | grep -E "перенос|rror"
python3 work/set_face_tex.py -- reom/V71s.blend reom/V71f.blend $S/reom/head_mos_V.png 2>&1 | grep rror
DET=0.5 KEEP=0 python3 work/uniform_skin.py -- reom/V71f.blend reom/V71w.blend 2>&1 | grep -E "rror"; R0=0.45 R1=0.72 python3 work/skin_detail.py -- reom/V71w.blend reom/V71n.blend 2>&1 | grep rror
python3 work/set_face_tex.py -- reom/V71n.blend reom/_bald4.blend $S/reom/head_mos_V.png bald 2>&1 | grep rror
THREADS=4 python3 work/rend2.py -- $S/reom/_bald4.blend $S/reom/bald4_V71.png head 0 90 180 270 2>&1 | grep -iE "error"; ls -la reom/bald4_V71.png
