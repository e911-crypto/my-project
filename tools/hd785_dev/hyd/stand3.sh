#!/bin/bash
# stand3.sh out.blend COLL spec — лёгкий стенд (< 1 ГБ) напрямую, с пиком памяти
. "$(dirname "$0")/env.sh"; cd "$HD785_WORK"
COLL=$2 python3 -u -c "
import sys,resource,runpy
sys.argv=['stand.py','$1','$3']; runpy.run_path('$HERE/stand.py',run_name='__main__')
print('PEAK_MB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024)"
