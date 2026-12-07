# этап 1: голова и лицо по фото ИИ 1 (in → out)
set -e; cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site
IN=$1; OUT=$2
PHIMG=${PHIMG:-nw/photo.jpg} GAINR=1 GAING=1 GAINB=1 EYER=0.014 HD=${HD:-10} WS=${WS:-12} python3 work/photo_proj.py -- $IN reom/_b1.blend | grep -E "вершин"
EYEIMG=${EYEIMG:-nw/photo.jpg} ES=${ES:-1.57} python3 work/eye_clean.py -- reom/_b1.blend reom/_b2.blend > /dev/null
python3 work/neck_blend.py -- reom/_b2.blend reom/_b3.blend | grep шея
python3 work/neck_seam.py -- reom/_b3.blend reom/_b4.blend | grep шов
GR=${GR:-1.3} GG=${GG:-1.3} GB=${GB:-1.3} python3 work/face_mat_fix.py -- reom/_b4.blend reom/_b5.blend > /dev/null
KR=${KR:-0.76} KG=${KG:-0.69} KB=${KB:-0.63} python3 work/tone_unify.py -- reom/_b5.blend $OUT | grep тон
GR=${GR:-1.3} GG=${GG:-1.3} GB=${GB:-1.3} KR=${KR:-0.76} KG=${KG:-0.69} KB=${KB:-0.63} python3 work/photo_level.py -- $OUT $OUT | grep выравн
