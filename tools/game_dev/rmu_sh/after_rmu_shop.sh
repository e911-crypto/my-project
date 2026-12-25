cd $S/rmu48/tools; export PYTHONPATH=$S/bpy_site:$PYTHONPATH; for n in rmu_off rmu_shop; do nice python3 cams.py $n $S/rmu48/room/$n/geo.pkl > $S/rmu48/log/cams_$n.txt 2>&1; done
