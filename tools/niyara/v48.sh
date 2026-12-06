cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
BUMP=8 FRONT=22 RX=0.118 RZ=0.128 CX=0.095 CZ=0.003 GROOVE=2.5 GW=0.20 DOME=4 python3 work/body_v42.py -- reom/V47d.blend reom/V48s.blend 2>&1 | grep -E "перед|rror|Trace"
python3 work/pose_contra.py -- reom/V48s.blend reom/V48pose.blend 2>&1 | grep -E "поза|rror|Trace"
DF=0.075 DS=0.02 DROPB=0.03 YF=-0.02 YB=0.10 YW=0.025 TOPV=0.14 TVX=0.18 VPOW=3.0 RUA=0 INSEAM=0.63 FOLLOW=1.0 CREASE=0.009 CRZ0=0.20 CRZ1=0.26 GLMU=40 GLPK=0.002 python3 work/gym_outfit.py -- reom/V48pose.blend reom/V48L.blend 2>&1 | grep -E "ИТОГ|верх|Error|Traceback|rror"
TAG=b SIDE=1 Z0=0.90 python3 work/tex_fill_back.py -- reom/V48L.blend reom/V48t.blend 2>&1 | grep -E "заполнено|rror|Trace"
TAG=f SIDE=-1 Z0=1.0 python3 work/tex_fill_back.py -- reom/V48t.blend reom/V48T.blend 2>&1 | grep -E "заполнено|rror|Trace"
DIST=4.2 FZ=0.95 RESX=560 RESY=1100 python3 work/rend2.py -- $S/reom/V48T.blend $S/reom/fig_V48T.png full 0 180 145 90 2>&1 | grep -iE "error"
DIST=2.2 FZ=1.0 RESX=600 RESY=800 python3 work/rend2.py -- $S/reom/V48T.blend $S/reom/figc_V48T.png full 180 145 90 30 2>&1 | grep -iE "error"; ls -la reom/fig*_V48T.png
