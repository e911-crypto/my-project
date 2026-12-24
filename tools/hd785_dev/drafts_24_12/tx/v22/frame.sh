O=$R/frame20; export V3_CACHE=$O/cast OMP_NUM_THREADS=2
while pgrep -f "cast tower_L" >/dev/null; do sleep 1; done
python3 tools/blender/hd785_frame_v3.py build $O/frame_v3.blend > $O/build.log 2>&1; echo "build rc $?" >> $O/build.log
H=tools/hd785_dev/frame
python3 $H/check_mass_gaps.py $O/frame_v3.blend frame_v3 > $O/check.log 2>&1 &
python3 $H/deviations.py $O/frame_v3.blend frame_v3 > $O/deviations.log 2>&1 &
python3 $H/overlay.py $O/frame_v3.blend frame_v3 $O/v3_ > $O/overlay.log 2>&1 &
wait; echo done > $O/done
