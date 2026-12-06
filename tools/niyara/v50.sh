cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
GAP=6 BUMP=8 FRONT=22 RX=0.118 RZ=0.128 CX=0.095 CZ=0.003 GROOVE=2.5 GW=0.20 DOME=4 python3 work/body_v42.py -- reom/V47d.blend reom/V50s.blend 2>&1 | grep -E "перед|просвет|rror|Trace"
ROOFFILL=40 DF=0.075 DS=0.02 DROPB=0.03 YF=-0.02 YB=0.10 YW=0.025 TOPV=0.14 TVX=0.18 VPOW=3.0 RUA=0 INSEAM=0.63 FOLLOW=1.0 CREASE=0.009 CRZ0=0.20 CRZ1=0.26 GLMU=40 GLPK=0.002 python3 work/gym_outfit.py -- reom/V50s.blend reom/V50L.blend 2>&1 | grep -E "ИТОГ|свод|Error|Traceback|rror"
TAG=b SIDE=1 Z0=0.90 python3 work/tex_fill_back.py -- reom/V50L.blend reom/V50t.blend 2>&1 | grep -E "rror|Trace"
TAG=f SIDE=-1 Z0=1.0 python3 work/tex_fill_back.py -- reom/V50t.blend reom/V50T.blend 2>&1 | grep -E "rror|Trace"
DIST=2.2 FZ=1.0 RESX=600 RESY=800 python3 work/rend2.py -- $S/reom/V50T.blend $S/reom/figc_V50T.png full 180 145 90 2>&1 | grep -iE "error"
THETA=4 PHI=7 FOOTX=0.03 FOOTF=0.05 python3 work/pose_contra.py -- reom/V50T.blend reom/V50P.blend 2>&1 | grep -E "поза|ткань|rror|Trace"
DIST=4.2 FZ=0.95 RESX=560 RESY=1100 python3 work/rend2.py -- $S/reom/V50P.blend $S/reom/fig_V50P.png full 0 180 145 90 2>&1 | grep -iE "error"; ls -la reom/fig*_V50*.png
