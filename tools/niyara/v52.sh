cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
GG=4 GAP=6 BUMP=8 FRONT=22 RX=0.118 RZ=0.128 CX=0.095 CZ=0.003 GROOVE=2.5 GW=0.20 DOME=4 python3 work/body_v42.py -- reom/V47d.blend reom/V52s.blend 2>&1 | grep -E "просвет|rror|Trace"
GG=4 TOPVF=0.132 TVXF=0.20 VPOWF=2.5 DF=0.17 YW=0.04 ROOFFILL=40 DS=0.02 DROPB=0.03 YF=-0.02 YB=0.10 TOPV=0.14 TVX=0.18 VPOW=3.0 RUA=0 INSEAM=0.63 FOLLOW=1.0 CREASE=0.009 CRZ0=0.20 CRZ1=0.26 GLMU=40 GLPK=0.002 python3 work/gym_outfit.py -- reom/V52s.blend reom/V52L.blend 2>&1 | grep -E "ИТОГ|паховые|Error|Traceback|rror"
TAG=b SIDE=1 Z0=0.90 python3 work/tex_fill_back.py -- reom/V52L.blend reom/V52t.blend 2>&1 | grep -E "rror|Trace"
TAG=f SIDE=-1 Z0=0.83 python3 work/tex_fill_back.py -- reom/V52t.blend reom/V52T.blend 2>&1 | grep -E "rror|Trace"
THETA=4 PHI=7 FOOTX=0.03 FOOTF=0.05 python3 work/pose_contra.py -- reom/V52T.blend reom/V52P.blend 2>&1 | grep -E "поза|ткань|rror|Trace"
DIST=2.4 FZ=1.0 RESX=600 RESY=850 python3 work/rend2.py -- $S/reom/V52P.blend $S/reom/figc_V52P.png full 0 30 90 180 2>&1 | grep -iE "error"; ls -la reom/fig*_V52P.png
