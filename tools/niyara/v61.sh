cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
INNER=15 INNERX=0.004 INZ0=-0.06 INFRONT=0 GG=4 GAP=0 BUMP=0 FRONT=22 GROOVE=0 DOME=0 python3 work/body_v42.py -- reom/V60d.blend reom/V61s.blend 2>&1 | grep -E "внутренняя|rror|Trace"
GG=4 TOPVF=0.132 TVXF=0.20 VPOWF=2.5 DF=0.17 YW=0.04 ROOFFILL=0 DS=0.02 DROPB=0.03 YF=-0.02 YB=0.10 TOPV=0.14 TVX=0.18 VPOW=3.0 RUA=0 INSEAM=0.63 FOLLOW=0.95 CREASE=0.005 CRZ0=0.20 CRZ1=0.26 GLMU=20 GLPK=0.003 python3 work/gym_outfit.py -- reom/V61s.blend reom/V61L.blend 2>&1 | grep -E "ИТОГ|Error|Traceback|rror"
TAG=b SIDE=1 Z0=0.90 python3 work/tex_fill_back.py -- reom/V61L.blend reom/V61t.blend 2>&1 | grep -E "rror|Trace"
TAG=f SIDE=-1 Z0=0.83 Z1=1.07 FADE=0.015 SRCZ=1.13 TILE=0.05 python3 work/tex_fill_back.py -- reom/V61t.blend reom/V61T.blend 2>&1 | grep -E "rror|Trace"
DIST=2.2 FZ=0.85 RESX=600 RESY=800 python3 work/rend2.py -- $S/reom/V61T.blend $S/reom/figb_V61T.png full 180 145 90 2>&1 | grep -iE "error"; ls -la reom/figb_V61T.png
