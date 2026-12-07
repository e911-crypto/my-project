cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
GROOVE=2.5 GW=0.20 DOME=5 python3 work/body_v42.py -- reom/V41pose.blend reom/V44pose.blend 2>&1 | grep -E "перед|плотная|rror"
TOPV=0.10 TVX=0.12 RUA=0 INSEAM=0.63 FOLLOW=1.0 CREASE=0.009 CRZ0=0.20 CRZ1=0.26 GLMU=40 GLPK=0.002 python3 work/gym_outfit.py -- reom/V44pose.blend reom/V44L.blend 2>&1 | grep -E "ИТОГ|Error|Traceback|rror"
DIST=2.6 FZ=0.80 RESX=600 RESY=1000 python3 work/rend2.py -- $S/reom/V44L.blend $S/reom/figc_V44L.png full 180 145 90 2>&1 | grep -iE "error"; ls -la reom/figc_V44L.png
