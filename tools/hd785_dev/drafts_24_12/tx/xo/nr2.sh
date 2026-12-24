cd /home/user/my-project
timeout 900 python3 $R/tx/xo/nr2.py 2>&1 | grep "РЯДОМ\|Error"
BLEND=$R/tx/xo/xn.blend A=hyd_crossover,steer_tubes B=near,frame,cross DEPTH=0.3 NP=2 TOP=80 timeout 900 python3 tools/blender/qa/overlap.py 2>&1 | grep "^IN\|PAIRS\|Error" | cut -c1-190 > $R/tx/xo/xn.txt; tail -1 $R/tx/xo/xn.txt
