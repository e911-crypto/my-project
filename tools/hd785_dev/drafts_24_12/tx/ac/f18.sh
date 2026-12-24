export V3_CACHE=$R/frame_b18/cast PYTHONUNBUFFERED=1
printf "%s\n" tower_L tower_R belly tail fork | xargs -P 3 -I{} python3 tools/blender/hd785_frame_v3.py cast {} > $R/frame_b18/cast.log 2>&1
python3 tools/blender/hd785_frame_v3.py build $R/frame_b18/frame_v3.blend > $R/frame_b18/log.txt 2>&1; echo "код $?" >> $R/frame_b18/log.txt
cd tools/hd785_dev/frame; python3 deviations.py $R/frame_b18/frame_v3.blend frame_v3 > $R/frame_b18/dev.txt 2>&1; echo "готово" >> $R/frame_b18/dev.txt
