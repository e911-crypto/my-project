cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
ZTOP=0.012 FEATHER=32 MOS=reom/head_mos_W.png python3 work/head_merge.py $S/reom/head_merged.png 2>&1 | grep -E "закрашено|rror|Trace"
python3 work/set_face_tex.py -- reom/V75s.blend reom/V75f.blend $S/reom/head_merged.png 2>&1 | grep rror
DET=0.5 KEEP=0 python3 work/uniform_skin.py -- reom/V75f.blend reom/V75w.blend 2>&1 | grep -E "rror"; R0=0.45 R1=0.72 python3 work/skin_detail.py -- reom/V75w.blend reom/V75n.blend 2>&1 | grep rror
python3 work/set_face_tex.py -- reom/V75n.blend reom/_bald8.blend $S/reom/head_merged.png bald 2>&1 | grep rror
THREADS=4 python3 work/rend2.py -- $S/reom/_bald8.blend $S/reom/bald4_V75.png head 0 90 180 270 2>&1 | grep -iE "error"; ls -la reom/bald4_V75.png
