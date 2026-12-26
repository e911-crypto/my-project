S=/tmp/claude-0/s/718508550657/scratchpad; cd $S/m48; n=$2; PYTHONPATH=$S/bpy_site:$S/cv_site timeout ${T:-250} nice -n 12 python3 tools_py/gv.py $1 v/$n "${@:3}" 2>&1 | grep -aE "ГАБАРИТ|Error|error" | head; PYTHONPATH=$S/cv_site python3 -c "
import cv2,numpy as np,glob
F=sorted(glob.glob('v/${n}_[0-9].png')); I=[cv2.imread(f) for f in F]; I+= [np.zeros_like(I[0])]*(len(I)%2); cv2.imwrite('v/${n}.jpg',np.vstack([np.hstack(I[i:i+2]) for i in range(0,len(I),2)]))"
