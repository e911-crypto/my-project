cd /home/user/my-project
export BLACK='^frame'
python3 tools/hd785_dev/engine/unit_shots.py $R/tx/ac/ac16.blend $R/tx/ac/sh2 "R=-2.75,-1.15,2.55>-1.03,-2.44,1.78,50;L=2.65,-3.35,2.35>1.0,-2.45,1.75,50" 'cover@561-43-94[45]21' 1400,1400,64 > $R/tx/ac/shot2.log 2>&1
