cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
python3 work/glute_anat.py -- reom/V60b.blend reom/V60c.blend 2>&1 | grep -E "промежность|итерация|итог|rror|Trace"
CLEFT=7 FOLD=0 ROUND=0 python3 work/glute_define.py -- reom/V60c.blend reom/V60d.blend 2>&1 | grep -E "контур|rror"
DIST=2.2 FZ=0.85 RESX=600 RESY=800 python3 work/rend2.py -- $S/reom/V60d.blend $S/reom/figb_V60d.png full 180 145 90 2>&1 | grep -iE "error"; ls -la reom/figb_V60d.png
