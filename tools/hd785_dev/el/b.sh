#!/bin/bash
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd); W=${HD785_WORK:?рабочая папка: export HD785_WORK=…}; EL=${HD785_EL:-$W/el}
# сборка узла отдельно: b.sh <коллекция> <файл> <модуль:функция[,…]> (лёгкий стенд < 1 ГБ — без очереди; HEAVY=1 — через очередь)
cd $EL
Q=""; [ -n "$HEAVY" ] && Q=$W/heavy.sh
export COLL=$1 PYTHONPATH=$W/bpy_site:$W/mp_site:$W/sk_site
$Q python3 mem.py ../ext/stand.py $2 $3 2>&1 | grep -v "blend            |" | tail -${N:-40}
