cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
LINES=1 FD=0 FB=0 INNER=15 INNERX=0.004 INZ0=-0.06 INFRONT=0 GG=7 GA=0.39 GWI=0.006 NAV=6 GAP=0 BUMP=0 FRONT=22 GROOVE=0 DOME=0 python3 work/body_v42.py -- reom/V68d.blend reom/V69s.blend 2>&1 | grep -E "черты|пупок|rror|Trace"
DET=0.5 KEEP=0.0 python3 work/uniform_skin.py -- reom/V69s.blend reom/V69w.blend 2>&1 | grep -E "rror|Trace"
R0=0.45 R1=0.72 python3 work/skin_detail.py -- reom/V69w.blend reom/V69n.blend 2>&1 | grep -E "rror"
DIST=2.2 FZ=0.85 RESX=600 RESY=800 python3 work/rend2.py -- $S/reom/V69n.blend $S/reom/fign_V69.png full 180 145 90 2>&1 | grep -iE "error"
DIST=4.4 FZ=0.95 RESX=560 RESY=1150 python3 work/rend2.py -- $S/reom/V69n.blend $S/reom/fign4_V69.png full 0 90 180 270 2>&1 | grep -iE "error"; ls -la reom/fign*_V69.png
