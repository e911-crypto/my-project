# круг: позы по голове MH → форма MH по новым позам.  sh _mhround.sh MH_in poses_in poses_out MH_out
cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site
NS=200000 MAXIT=200 NPROC=4 python3 work/mh_pose.py $1 $2 $3 2>&1 | grep -v "^Read\|^Blender"
POSES=$3 INIT=$1 IT=${IT:-10} OUT=$4 WLMK=${WLMK:-3} ROTB=0.01 DIAG=1 python3 -u work/mh_photo_fit2.py -- reom/_q49.blend 2>&1 | grep -v "^Read\|^Blender\|scripts disabled\|blend  "
