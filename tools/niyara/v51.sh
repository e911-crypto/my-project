cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
TOPVF=0.045 TVXF=0.16 VPOWF=3.0 ROOFFILL=40 DF=0.075 DS=0.02 DROPB=0.03 YF=-0.02 YB=0.10 YW=0.025 TOPV=0.14 TVX=0.18 VPOW=3.0 RUA=0 INSEAM=0.63 FOLLOW=1.0 CREASE=0.009 CRZ0=0.20 CRZ1=0.26 GLMU=40 GLPK=0.002 python3 work/gym_outfit.py -- reom/V50s.blend reom/V51L.blend 2>&1 | grep -E "ИТОГ|Error|Traceback|rror"
TAG=b SIDE=1 Z0=0.90 python3 work/tex_fill_back.py -- reom/V51L.blend reom/V51t.blend 2>&1 | grep -E "rror|Trace"
TAG=f SIDE=-1 Z0=0.98 python3 work/tex_fill_back.py -- reom/V51t.blend reom/V51T.blend 2>&1 | grep -E "rror|Trace"
THETA=4 PHI=7 FOOTX=0.03 FOOTF=0.05 python3 work/pose_contra.py -- reom/V51T.blend reom/V51P.blend 2>&1 | grep -E "поза|ткань|rror|Trace"
DIST=2.4 FZ=1.0 RESX=600 RESY=850 python3 work/rend2.py -- $S/reom/V51P.blend $S/reom/figc_V51P.png full 0 30 180 2>&1 | grep -iE "error"
DIST=4.2 FZ=0.95 RESX=560 RESY=1100 python3 work/rend2.py -- $S/reom/V51P.blend $S/reom/fig_V51P.png full 0 180 145 90 2>&1 | grep -iE "error"; ls -la reom/fig*_V51P.png
