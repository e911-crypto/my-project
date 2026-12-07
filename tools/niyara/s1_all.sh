set -e; cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site
HD=${HD:-24} PHIMG=${PHIMG:-nw/photo_clean.jpg} GR=1.3 GG=1.36 GB=1.42 KR=0.76 KG=0.72 KB=0.69 ES=${ES:-1.4} sh work/s1_build.sh ${BASE:-reom/_s1_1c.blend} reom/_a1.blend 2>&1 | grep -E "^(выравн)"
ZOFF=-0.035 ZW=0.045 python3 work/scalp_even.py -- reom/_a1.blend reom/_a2.blend 2>&1 | grep темя
TSC=${TSC:-0.6} BEXP=1.2 IT=6 BL=${BL:-4.0} BR=${BR:-0.000034} BCK=${BCK:-1.15} SIDE=R python3 work/brow_fit.py -- reom/_a2.blend reom/_a3.blend 2>&1 | grep -E "проход 2|брови в 3D|цвет"
TSC=${TSC:-0.6} BEXP=1.2 IT=6 BL=${BL:-4.0} BR=${BR:-0.000034} BCK=${BCK:-1.15} SIDE=L python3 work/brow_fit.py -- reom/_a3.blend reom/_a4.blend 2>&1 | grep -E "проход 2|брови в 3D|цвет"
python3 work/lash_photo.py -- reom/_a4.blend $1 2>&1 | grep -E "ресницы|цвет ресниц"
