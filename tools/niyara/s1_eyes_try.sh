set -e; cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site
UP=$1; LO=$2; TAG=$3
UPOFF=$UP LOOFF=$LO IT=3 python3 work/lid_fit.py -- reom/_s1_1.blend reom/_e1.blend | grep "проход 2"
python3 work/skull_param.py -- reom/_e1.blend reom/_e2.blend > /dev/null
IT=120 R=0.03 python3 work/cheek_fit.py -- reom/_e2.blend reom/_e3.blend > /dev/null
HD=24 PHIMG=nw/photo.jpg GR=1.3 GG=1.36 GB=1.42 KR=0.76 KG=0.72 KB=0.69 sh work/s1_build.sh reom/_e3.blend reom/_s1_e$TAG.blend > /dev/null 2>&1
EXP=0.04 BGV=0.5 KEY=18 FILL=18 TOP=8 AMB=0.55 SPP=32 RES=1600 PY1=1050 python3 work/portrait_photo.py -- reom/_s1_e$TAG.blend reom/ppe$TAG.png > /dev/null 2>&1
