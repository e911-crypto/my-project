set -e; cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site
BASE=$1 HD=26 EYESHADE=0 EYEIMG=nw/photo_clean.jpg ES=1.1 LU=5.0 LR=0.00005 sh work/s1_all.sh $2 2>&1 | grep -vE "INFO|WARN|E0000|third|Trace|Logging|^$"
SPP=48 python3 work/eye_view.py $2 $3 2>&1 | tail -1
