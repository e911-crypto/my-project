#!/bin/bash
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd); W=${HD785_WORK:?рабочая папка: export HD785_WORK=…}; EL=${HD785_EL:-$W/el}
cd $EL/env; B=$W; export PYTHONPATH=$B/bpy_site:$B/mp_site:$B/sk_site; timeout ${T:-118} python3 $1 2>&1 | grep --line-buffered -v "blend" | grep --line-buffered -E "${2:-НЕТ|записано|trunk|Error|line}"
