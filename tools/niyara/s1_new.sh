set -e; cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site
IT=5 python3 work/face_warp.py -- reom/_s1_0.blend reom/_n1.blend 2>&1 | grep -E "проход"
UPOFF=${UPOFF:-4} LOOFF=${LOOFF:-2} IT=3 python3 work/lid_fit.py -- reom/_n1.blend reom/_n2.blend 2>&1 | grep -E "проход 2"
python3 work/cam_solve.py -- reom/_n2.blend nw/photo.jpg reom/cam_photo.json 2>&1 | grep камера
python3 work/skull_param.py -- reom/_n2.blend reom/_n3.blend 2>&1 | grep -E "после"
IT=120 R=0.03 python3 work/cheek_fit.py -- reom/_n3.blend reom/_n4.blend 2>&1 | grep -E "щёки"
BASE=reom/_n4.blend HD=${HD:-26} EYESHADE=0 EYEIMG=nw/photo_clean.jpg ES=${ES:-1.1} LU=${LU:-5.0} LR=${LR:-0.00005} sh work/s1_all.sh reom/_s1_30.blend 2>&1 | grep -vE "INFO|WARN|E0000|third|Trace|Logging|^$"
