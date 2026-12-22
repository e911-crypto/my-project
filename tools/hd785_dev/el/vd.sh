#!/bin/bash
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd); W=${HD785_WORK:?рабочая папка: export HD785_WORK=…}; EL=${HD785_EL:-$W/el}
# лёгкий кадр без очереди (стенды < 1 ГБ): vd.sh файл кадр камера цель объектив …; JOIN=имя — склеить кадры в один
cd $EL; B=$W
export PYTHONPATH=$B/bpy_site:$B/mp_site:$B/sk_site
timeout ${T:-110} python3 mem.py view.py "$@" 2>&1 | grep -E "Error|line|PEAK" | tail -4
[ -n "$JOIN" ] && python3 - "$JOIN" "$@" <<'P'
import sys; from PIL import Image
f=[Image.open(a).convert("RGB") for a in sys.argv[2:] if a.endswith(".png")]; S=Image.new("RGB",(sum(i.width for i in f),max(i.height for i in f))); x=0
for i in f: S.paste(i,(x,0)); x+=i.width
S.save(sys.argv[1])
P
