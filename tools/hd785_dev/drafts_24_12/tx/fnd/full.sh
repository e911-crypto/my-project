. /tmp/claude-0/s/858335381994/scratchpad/env.sh; cd /home/user/my-project; export BLEND=$R/show/show_v20.blend OMP_NUM_THREADS=3
for a in guards deck hyd_cooler_pipes; do A=$a B=/. DEPTH=0.2 flock $R/heavy.lock python3 tools/blender/qa/overlap.py > $R/tx/fnd/F_$a.txt 2>&1; done; echo DONE > $R/tx/fnd/full.done
