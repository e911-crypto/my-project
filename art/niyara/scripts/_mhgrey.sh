# серые рендеры головы MakeHuman: sh work/_mhgrey.sh reom/mh_B.npz tag
cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site
MHF=$1 python3 work/_mhview.py -- reom/_q49.blend 2>&1 | grep -i error
cp reom/_mhview.blend reom/_mhview_$2.blend
for y in 0 45 -45 90 -90 180; do
 HIDEBODY=1 HIDEHAIR=1 LFOLLOW=1 NOBG=1 YAW=$y PX0=-180 PX1=745 PY0=-120 PY1=760 RES=700 SPP=16 nice python3 work/portrait_photo.py -- reom/_mhview_$2.blend chk/_g_$2_$y.png 2>&1 | grep -i error
done
python3 - $2 <<'PY'
import sys
from PIL import Image
S="/tmp/claude-0/s/704453742176/scratchpad/chk/"; t=sys.argv[1]; ims=[]
for y in (0,45,-45,90,-90,180):
    im=Image.open(S+"_g_%s_%d.png"%(t,y)); w,h=im.size; im=im.crop((w//2,0,w,h)); ims.append(im.resize((im.size[0]*520//im.size[1],520)))
W=sum(i.size[0] for i in ims); M=Image.new("RGB",(W,520)); x=0
for i in ims: M.paste(i,(x,0)); x+=i.size[0]
M.save(S+"_grey_%s.png"%t); print(M.size)
PY
