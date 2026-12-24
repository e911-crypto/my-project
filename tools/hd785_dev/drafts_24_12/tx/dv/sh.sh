cd /home/user/my-project
env NAT=1 PHOTO=1 BLACK='^(frame|weld|hydtank|bracket@|boss|bushing|pin|plate|rail)' OMP_NUM_THREADS=3 python3 tools/hd785_dev/engine/unit_shots.py $R/tx/dv/sc.blend $R/tx/dv/pic "gidravlika_sverhu=3.0,-2.9,2.9>0.80,-0.95,1.62,45;gidravlika_snizu=2.9,-2.6,1.0>0.70,-1.15,1.55,45" '$^' 1920,1280,64 > $R/tx/dv/pic/log2.txt 2>&1; echo "кадры код $?"
