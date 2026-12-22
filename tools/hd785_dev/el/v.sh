#!/bin/bash
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd); W=${HD785_WORK:?рабочая папка: export HD785_WORK=…}; EL=${HD785_EL:-$W/el}
# кадры — только через общую очередь тяжёлых процессов
cd $EL
export PYTHONPATH=$W/bpy_site:$W/mp_site:$W/sk_site
$W/heavy.sh python3 mem.py view.py "$@" 2>&1 | grep -E "Error|error|OK|line|PEAK" | tail -5
