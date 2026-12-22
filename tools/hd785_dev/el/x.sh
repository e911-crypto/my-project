#!/bin/bash
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd); W=${HD785_WORK:?рабочая папка: export HD785_WORK=…}; EL=${HD785_EL:-$W/el}
# точная проверка узла с соседями настоящей сцены: x.sh узел.blend [глубина мм] [skip]
cd $EL; B=$W; export PYTHONPATH=$B/bpy_site:$B/mp_site:$B/sk_site
T0=$(date +%s); python3 mem.py env/mix.py $1 mix.blend 0.008 "${3:-\$^}" 2>&1 | grep -E "соседей|Error|PEAK"; CROSS=SC_ python3 mem.py $ROOT/tools/blender/qa/el_penetration.py mix.blend ${2:-0.8} 2>&1 | grep -v "blend  " | cut -c1-190; echo "$(( $(date +%s)-T0 )) c"
