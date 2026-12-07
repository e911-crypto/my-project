cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site; S=$PWD
CLEFT=8 FOLD=10 ROUND=8 FOLDX=0.15 python3 work/glute_define.py -- reom/V39a.blend reom/V40pose.blend 2>&1 | grep -E "контур|Error"
INSEAM=0.63 FOLLOW=1.0 CREASE=0.006 CRZ0=0.20 CRZ1=0.26 GLMU=20 GLPK=0.003 python3 work/gym_outfit.py -- reom/V40pose.blend reom/V40L.blend 2>&1 | grep -E "ИТОГ|впадин|Error|Traceback" 
python3 work/rend2.py -- $S/reom/V40L.blend $S/reom/fig_V40L.png full 180 145 90 2>&1 | grep -iE "error|DONE"
