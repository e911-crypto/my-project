cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
INNER=15 GG=4 GAP=14 GAPH=0.13 BUMP=8 FRONT=22 RX=0.118 RZ=0.128 CX=0.095 CZ=0.003 GROOVE=2.5 GW=0.20 DOME=4 python3 work/body_v42.py -- reom/V47d.blend reom/V54s.blend 2>&1 | grep -E "внутренняя|rror|Trace"
GG=4 TOPVF=0.132 TVXF=0.20 VPOWF=2.5 DF=0.17 YW=0.04 ROOFFILL=0 DS=0.02 DROPB=0.03 YF=-0.02 YB=0.10 TOPV=0.14 TVX=0.18 VPOW=3.0 RUA=0 INSEAM=0.63 FOLLOW=1.0 CREASE=0.009 CRZ0=0.20 CRZ1=0.26 GLMU=40 GLPK=0.002 python3 work/gym_outfit.py -- reom/V54s.blend reom/V54L.blend 2>&1 | grep -E "ИТОГ|Error|Traceback|rror"
TAG=b SIDE=1 Z0=0.90 python3 work/tex_fill_back.py -- reom/V54L.blend reom/V54t.blend 2>&1 | grep -E "rror|Trace"
TAG=f SIDE=-1 Z0=0.83 Z1=1.07 FADE=0.015 SRCZ=1.13 TILE=0.05 python3 work/tex_fill_back.py -- reom/V54t.blend reom/V54T.blend 2>&1 | grep -E "rror|Trace"
THETA=4 PHI=7 FOOTX=0.015 FOOTF=0.05 python3 work/pose_contra.py -- reom/V54T.blend reom/V54P.blend 2>&1 | grep -E "поза|ткань|rror|Trace"
python3 work/check_pose.py -- reom/V54P.blend 2>&1 | grep -E "вершин|rror"
DIST=2.4 FZ=1.0 RESX=600 RESY=850 python3 work/rend2.py -- $S/reom/V54P.blend $S/reom/figc_V54P.png full 180 150 0 2>&1 | grep -iE "error"; ls -la reom/fig*_V54P.png
