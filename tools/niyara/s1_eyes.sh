# этап 1, глаза по контуру заказчика: веки → уголки → текстуры → ресницы по фото → кадр сравнения
# sh work/s1_eyes.sh reom/_n4.blend OUTPREFIX   (пишет OUTPREFIX_geo.blend, OUTPREFIX.blend, OUTPREFIX_ev.png)
set -e; cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site
IN=$1; P=$2
python3 work/eye_rebuild.py -- $IN reom/_e1.blend 2>&1 | grep -E "^глаз|^проход (0|10)|^кожа"
python3 work/eye_corner2.py -- reom/_e1.blend ${P}_geo.blend 2>&1 | grep -E "^глаз|^граней"
python3 work/eye_rays3.py -- ${P}_geo.blend ${P}_rays.png 2>&1 | grep -A1 "^глаз"
BASE=${P}_geo.blend sh work/s1_all2.sh ${P}.blend
SPP=48 python3 work/eye_view.py ${P}.blend ${P}_ev.png 2>&1 | tail -1
