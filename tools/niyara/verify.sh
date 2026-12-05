#!/bin/bash
S=/tmp/claude-0/s/704453742176/scratchpad; cd $S; export PYTHONPATH=bpy_site:mp_site; d=reom/ver_$1; rm -rf $d
python3 work/verify_r.py -- $S/reom/$1.blend $S/$d >/dev/null 2>&1
for v in v0 v1 v2 v3 plain; do python3 /home/user/my-project/tools/faces/landmarks.py dl/face_landmarker.task $d/$v $d/$v.json 2>&1 | grep -q "размечено: 1" || echo "нет разметки $v"; done
python3 work/verify_m.py $d
