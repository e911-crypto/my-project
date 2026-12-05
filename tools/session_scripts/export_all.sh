#!/bin/bash
cd /home/user/my-project
S=/tmp/claude-0/-home-user-my-project/83ff0ee6-57b6-59a3-9e42-da0c7213531e/scratchpad
for sex in male female; do for kind in itr work; do
  PYTHONPATH=$S/bpy_site timeout 900 python3 tools/blender/body_mh.py $sex $kind > $S/exp_${sex}_${kind}.log 2>&1
  grep -E "ЭКСПОРТ|Error|Traceback" $S/exp_${sex}_${kind}.log | head -3
done; done
echo ВЫГРУЗКА_ГОТОВА
