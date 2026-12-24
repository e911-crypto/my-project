# run.sh <код> <blend> — сборка, затем проверка пересечений (по одному процессу)
cd /home/user/my-project; S=/tmp/claude-0/s/980377828174/scratchpad; R=$S/w520; export S R PYTHONPATH=$S/bpy_site:$S/mp_site:$S/sk_site:$S/cv_site:/home/user/my-project/tools/blender OMP_NUM_THREADS=1 HD785_CACHE=$R/cache HD785_ENV=$R/env
cd $R/tx/ctrl; timeout ${T:-110} python3 t2.py "$1" $PWD/$2 ${V:-} 2>&1 | grep -av "^Info" | tail -${N:-14}
[ -n "$NOOV" ] || BLEND=$2 A=${A:-/.} B=${B:-/.} DEPTH=${DEPTH:-0.3} timeout 110 python3 /home/user/my-project/tools/blender/qa/overlap.py 2>&1 | grep -av "Screw M4.*ecmv\|01252-90510.*ecmv\|01252-70650.*seat\|Read blend" | sed 's/@F3300-0080../ /g;s/(без номера)/-/g' | tail -${N2:-30}
