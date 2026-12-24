# sh.sh blend out az el [hide] [box] [W H] — кадр одним процессом
cd /home/user/my-project; S=/tmp/claude-0/s/980377828174/scratchpad; R=$S/w520; export S R PYTHONPATH=$S/bpy_site:$S/mp_site:$S/sk_site:$S/cv_site:/home/user/my-project/tools/blender OMP_NUM_THREADS=2
cd $R/tx/ctrl; timeout 110 python3 shot.py "$@" > sh.log 2>&1 || tail -3 sh.log
