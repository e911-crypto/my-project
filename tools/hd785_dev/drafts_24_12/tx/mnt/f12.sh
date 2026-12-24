python3 tools/blender/hd785_frame_v3.py build $R/frame_b12/frame_v3.blend > $R/frame_b12/build.log 2>&1; echo рама $?; tail -n2 $R/frame_b12/build.log | cut -c1-200
python3 $R/tx/mnt/ef.py 2>&1 | grep -a "frame\|eng\|mnt"
export BLEND=$R/tx/mnt/ef.blend DEPTH=0.3 TOP=60
A=frame B=eng,mnt python3 tools/blender/qa/overlap.py 2>&1 | grep -a "IN \|PAIRS" | cut -c1-170
A=frame B=frame SKIP='frame_v3' python3 tools/blender/qa/overlap.py 2>&1 | grep -a "82820\|82490\|PAIRS" | cut -c1-170
