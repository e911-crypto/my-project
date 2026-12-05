#!/bin/bash
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
while ! grep -q "K: готово" $S/qcas.log 2>/dev/null; do sleep 3; done
echo "выгрузка спецодежды"; bash $S/export_all.sh
cd /home/user/my-project
CASUAL_TMP=$S PYTHONPATH=$S/bpy_site timeout 1800 python3 tools/blender/casual_mh.py $S/mhclothes/clothes > $S/cas_exp2.log 2>&1
grep -E "ЭКСПОРТ|Error|Traceback" $S/cas_exp2.log
cd /home/user/my-project/game && timeout 900 /tmp/Godot_v4.4.1-stable_linux.x86_64 --headless --path . --import > $S/imp4.log 2>&1
echo "импорт готов"
. $S/shotlib.sh
D=$S/chk3; rm -rf $D
L="--nolabels --hour=12 --sim=1 --speed=1 --wind=4 --lineup=150,150 --lineupnames=персонаж,Еркабаев --lineuppose=jump"
shot $D crouch_front $L --jumpt=0.30 --lineuprot=0 --camxyz=150.425,g1.1,152.6,150.425,g0.85,150
shot $D crouch_back $L --jumpt=0.30 --lineuprot=180 --camxyz=150.425,g1.1,152.6,150.425,g0.85,150
shot $D land_front $L --jumpt=1.06 --lineuprot=0 --camxyz=150.425,g1.1,152.6,150.425,g0.85,150
echo "Q4: готово"
