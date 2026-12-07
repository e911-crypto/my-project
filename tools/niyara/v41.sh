cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
CLEFT=12 FOLD=16 ROUND=12 FOLDX=0.16 python3 work/glute_define.py -- reom/V39a.blend reom/V41pose.blend 2>&1 | grep -E "контур|Error"
RUA=0 INSEAM=0.63 FOLLOW=1.0 CREASE=0.009 CRZ0=0.20 CRZ1=0.26 GLMU=40 GLPK=0.002 python3 work/gym_outfit.py -- reom/V41pose.blend reom/V41L.blend 2>&1 | grep -E "ИТОГ|Error|Traceback"
DIST=2.6 FZ=0.80 RESX=600 RESY=1000 python3 work/rend2.py -- $S/reom/V41L.blend $S/reom/figc_V41L.png full 180 145 90 2>&1 | grep -iE "error"; ls -la reom/figc_V41L.png
