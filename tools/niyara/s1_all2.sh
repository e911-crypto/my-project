# этап 1: фото (Ланцош ×3) → развёртка фото на сглаженной поверхности → темя → брови из волосков по фото → ресницы по справке и фото
# BASE=геометрия.blend sh work/s1_all2.sh out.blend
set -e; cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site
[ -f nw/photo_clean_x3.png ] || python3 -c "from PIL import Image; im=Image.open('nw/photo_clean.jpg').convert('RGB'); im.resize((im.width*3,im.height*3),Image.LANCZOS).save('nw/photo_clean_x3.png')"
HD=${HD:-26} EYESHADE=0 PHIMG=nw/photo_clean_x3.png EYEIMG=nw/photo_clean_x3.png GR=1.3 GG=1.36 GB=1.42 KR=0.76 KG=0.72 KB=0.69 ES=${ES:-1.1} sh work/s1_build.sh ${BASE} reom/_a1.blend 2>&1 | grep -E "^(выравн)" || true
python3 work/photo_uv_gn.py -- reom/_a1.blend reom/_a1f.blend 2>&1 | grep модификаторы
python3 work/bump_pw.py -- reom/_a1f.blend reom/_a1h.blend 2>&1 | grep рельеф
python3 work/lid_spec.py -- reom/_a1h.blend reom/_a1g.blend 2>&1 | grep блик
ZOFF=-0.035 ZW=0.045 python3 work/scalp_even.py -- reom/_a1g.blend reom/_a2.blend 2>&1 | grep темя || true
FB=51 TB=0.04 TS=0.45 TE=0.22 MAXS=50 python3 work/brow_detect.py 2>&1 | grep -E "^бровь"
MDIL=0 RB0=0.00004 BMEL=0.62 BRED=0.7 python3 work/brow_hair.py -- reom/_a2.blend reom/_a4.blend 2>&1 | grep -E "^брови"
UIN=0.22 FDK=0.12 CT=0.015 TEU=0.2 TEL=0.2 python3 work/lash_detect.py | grep волоск
EXTU=1.1 ML=0.6 RL=0.000022 python3 work/lash_clump.py -- reom/_a4.blend $1 2>&1 | grep -E "^ресницы|^подняты"
