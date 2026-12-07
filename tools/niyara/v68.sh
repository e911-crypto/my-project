cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
BELLY=15 python3 work/belly.py -- reom/V60b.blend reom/V68b.blend 2>&1 | grep -E "живот|rror"
ZC=0.762 TSCALE=0.9 FT=0,0.08,0.30,0.55,0.75,0.90,0.98,1.0,0.96,0.84,0.62,0.32,0.08,0 python3 work/glute_anat.py -- reom/V68b.blend reom/V68c.blend 2>&1 | grep -E "промежность|итерация 4|итог|rror|Trace"
CLEFT=7 FOLD=0 ROUND=0 python3 work/glute_define.py -- reom/V68c.blend reom/V68d.blend 2>&1 | grep -E "rror"
LINES=1 FD=0 FB=0 INNER=15 INNERX=0.004 INZ0=-0.06 INFRONT=0 GG=4 GAP=0 BUMP=0 FRONT=22 GROOVE=0 DOME=0 python3 work/body_v42.py -- reom/V68d.blend reom/V68s.blend 2>&1 | grep -E "черты|rror|Trace"
DET=0.5 KEEP=0.0 python3 work/uniform_skin.py -- reom/V68s.blend reom/V68w.blend 2>&1 | grep -E "rror|Trace"
R0=0.45 R1=0.72 python3 work/skin_detail.py -- reom/V68w.blend reom/V68n.blend 2>&1 | grep -E "rror"
DIST=2.2 FZ=0.85 RESX=600 RESY=800 python3 work/rend2.py -- $S/reom/V68n.blend $S/reom/fign_V68.png full 180 145 90 2>&1 | grep -iE "error"
DIST=4.4 FZ=0.95 RESX=560 RESY=1150 python3 work/rend2.py -- $S/reom/V68n.blend $S/reom/fign4_V68.png full 0 90 180 270 2>&1 | grep -iE "error"; ls -la reom/fign*_V68.png
