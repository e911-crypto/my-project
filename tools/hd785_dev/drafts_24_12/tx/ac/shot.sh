cd /home/user/my-project
python3 tools/hd785_dev/engine/unit_shots.py $R/tx/ac/ac16.blend $R/tx/ac/sh "R=-2.75,-1.15,2.55>-1.03,-2.44,1.83,45;L=2.65,-3.35,2.35>1.0,-2.45,1.75,45" '^$' ${1:-700,700,24} > $R/tx/ac/shot.log 2>&1
