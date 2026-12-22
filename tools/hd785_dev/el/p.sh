#!/bin/bash
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd); W=${HD785_WORK:?рабочая папка: export HD785_WORK=…}; EL=${HD785_EL:-$W/el}
cd $EL
Q=""; [ -n "$HEAVY" ] && Q=$W/heavy.sh
export PYTHONPATH=$W/bpy_site:$W/mp_site:$W/sk_site
$Q python3 mem.py $ROOT/tools/blender/qa/el_penetration.py "$@" 2>&1 | grep -v "blend  "
