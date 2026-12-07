cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
TSCALE=1.2 FT=0,0.10,0.47,0.71,0.85,0.96,1.0,0.98,0.91,0.76,0.50,0.22,0.06,0 python3 work/glute_anat.py -- reom/V60b.blend reom/V63c.blend 2>&1 | grep -E "промежность|итерация 4|итог|rror|Trace"
CLEFT=7 FOLD=0 ROUND=0 python3 work/glute_define.py -- reom/V63c.blend reom/V63d.blend 2>&1 | grep -E "rror"
LINES=1 INNER=15 INNERX=0.004 INZ0=-0.06 INFRONT=0 GG=4 GAP=0 BUMP=0 FRONT=22 GROOVE=0 DOME=0 python3 work/body_v42.py -- reom/V63d.blend reom/V63s.blend 2>&1 | grep -E "черты|внутренняя|rror|Trace"
DET=0.7 KEEP=0.0 python3 work/uniform_skin.py -- reom/V63s.blend reom/V63w.blend 2>&1 | grep -E "rror|Trace"
R0=0.45 R1=0.72 python3 work/skin_detail.py -- reom/V63w.blend reom/V63n.blend 2>&1 | grep -E "rror"
DIST=2.2 FZ=0.85 RESX=600 RESY=800 python3 work/rend2.py -- $S/reom/V63n.blend $S/reom/fign_V63.png full 180 145 90 2>&1 | grep -iE "error"; ls -la reom/fign_V63.png
