set -e; cd /tmp/claude-0/s/704453742176/scratchpad; export PYTHONPATH=bpy_site:mp_site
BASE=reom/_n4.blend HD=26 EYESHADE=0 EYEIMG=nw/photo_clean.jpg ES=1.1 LU=5.0 LR=0.00005 sh work/s1_all.sh reom/_s1_31.blend 2>&1 | grep -vE "INFO|WARN|E0000|third|Trace|Logging|^$"
PX0=634 PX1=1394 PY0=103 PY1=863 RES=1000 EXP=0.04 BGV=0.5 KEY=18 FILL=18 TOP=8 AMB=0.55 SPP=64 python3 work/portrait_photo.py -- reom/_s1_31.blend reom/p31.png > /dev/null 2>&1
PX0=805 PX1=1206 PY0=325 PY1=449 RES=1600 EXP=0.04 BGV=0.5 KEY=18 FILL=18 TOP=8 AMB=0.55 SPP=96 python3 work/portrait_photo.py -- reom/_s1_31.blend reom/e31.png > /dev/null 2>&1
python3 -c "
from PIL import Image
for f in ('p31','e31'):
    b=Image.open('reom/%s.png'%f); w=b.width//2; H=b.height
    if f=='p31':
        s=Image.new('RGB',(2*w+8,H),(255,255,255)); s.paste(b.crop((0,0,w,H)),(0,0)); s.paste(b.crop((w,0,2*w,H)),(w+8,0))
    else:
        s=Image.new('RGB',(w,2*H+8),(255,255,255)); s.paste(b.crop((0,0,w,H)),(0,0)); s.paste(b.crop((w,0,2*w,H)),(0,H+8))
    s.save('reom/_%s.png'%f)
print('кадры готовы')"
