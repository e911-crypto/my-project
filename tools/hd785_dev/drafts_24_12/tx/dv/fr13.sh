cd /home/user/my-project
env NP=3 TOP=400 DEPTH=0.4 A='chassis/^frame_weldment' B="$COLS" python3 tools/blender/qa/overlap.py > $R/tx/dv/v13_fr.txt 2>&1
