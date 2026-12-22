#!/bin/bash
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd); W=${HD785_WORK:?рабочая папка: export HD785_WORK=…}; EL=${HD785_EL:-$W/el}
cd $EL; B=$W; export PYTHONPATH=$B/bpy_site:$B/mp_site:$B/sk_site; timeout ${T:-110} python3 mem.py env/clash.py "$@" 2>&1 | grep -v "blend  "
