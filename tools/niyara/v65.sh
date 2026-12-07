cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
ZC=0.762 TSCALE=1.15 FT=0.03,0.22,0.44,0.66,0.83,0.95,1.0,0.97,0.88,0.70,0.45,0.20,0.05,0 python3 work/glute_anat.py -- reom/V60b.blend reom/V65c.blend 2>&1 | grep -E "промежность|итерация 4|итог|rror|Trace"
CLEFT=7 FOLD=0 ROUND=0 python3 work/glute_define.py -- reom/V65c.blend reom/V65d.blend 2>&1 | grep -E "rror"
LINES=1 FD=3 FB=1 FW=0.009 INNER=15 INNERX=0.004 INZ0=-0.06 INFRONT=0 GG=4 GAP=0 BUMP=0 FRONT=22 GROOVE=0 DOME=0 python3 work/body_v42.py -- reom/V65d.blend reom/V65s.blend 2>&1 | grep -E "черты|внутренняя|rror|Trace"
DET=0.5 KEEP=0.0 python3 work/uniform_skin.py -- reom/V65s.blend reom/V65w.blend 2>&1 | grep -E "rror|Trace"
R0=0.45 R1=0.72 python3 work/skin_detail.py -- reom/V65w.blend reom/V65n.blend 2>&1 | grep -E "rror"
DIST=2.2 FZ=0.85 RESX=600 RESY=800 python3 work/rend2.py -- $S/reom/V65n.blend $S/reom/fign_V65.png full 180 145 90 2>&1 | grep -iE "error"; ls -la reom/fign_V65.png
