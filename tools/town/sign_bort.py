# Щит «Опасная зона, борт карьера» (казахский и русский): 2400×1600, лист 1,2×0,8 м; пыль, потёки, сколы
import sys; sys.path.insert(0,'/tmp/claude-0/s/858335381994/scratchpad/cv_site')
from PIL import Image,ImageDraw,ImageFont
import numpy as np,cv2
W,H=2400,1600; q=2; im=Image.new('RGB',(W*q,H*q),(244,244,240)); d=ImageDraw.Draw(im); F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',int(s*q))
K=(18,18,18); Y=(250,196,0); R=(190,16,24)
d.rounded_rectangle([20*q,20*q,(W-20)*q,(H-20)*q],70*q,fill=Y,outline=K,width=18*q)
d.rectangle([60*q,430*q,(W-60)*q,(H-70)*q],fill=(244,244,240)); 
def T(s,cx,y,sz,c,mx):
    f=F(sz)
    while d.textlength(s,font=f)>mx*q: sz-=2; f=F(sz)
    b=d.textbbox((0,0),s,font=f); d.text((cx*q-(b[2]+b[0])/2,y*q-b[1]),s,font=f,fill=c); return (b[3]-b[1])/q
# треугольник «внимание»
def tri(cx,cy,a):
    h=a*.866; P=[(cx,cy-h*.62),(cx+a/2,cy+h*.38),(cx-a/2,cy+h*.38)]
    for k,c in ((1.0,K),(.86,Y)): d.polygon([((cx+(x-cx)*k)*q,(cy+(y-cy)*k)*q) for x,y in P],fill=c)
    T('!',cx,cy-h*.27,a*.56,K,a)
tri(255,245,330); T('ҚАУІПТІ АЙМАҚ',1390,66,142,K,1850); T('ОПАСНАЯ ЗОНА',1390,272,142,K,1850)
T('КАРЬЕР ЖИЕГІ',W/2,480,170,R,2150); T('БОРТ КАРЬЕРА',W/2,665,170,R,2150); d.rectangle([200*q,868*q,(W-200)*q,878*q],fill=K)
T('ӨТУГЕ ЖӘНЕ КӨЛІКПЕН ЖҮРУГЕ ТЫЙЫМ САЛЫНАДЫ',W/2,930,128,K,2180); T('ПРОХОД И ПРОЕЗД ЗАПРЕЩЕНЫ',W/2,1095,150,K,2180); T('Диспетчер: 20-00',W/2,1330,120,K,2100)
a=np.asarray(im.resize((W,H),Image.LANCZOS)).astype(np.float32)/255; r=np.random.default_rng(4)
def nz(s): v=cv2.GaussianBlur(r.standard_normal((H,W)).astype(np.float32),(0,0),s); return (v-v.mean())/v.std()
y=np.linspace(0,1,H)[:,None]; dust=np.clip(.10+.22*y**3+.05*nz(120)+.03*nz(12),0,.55)[...,None]; a=a*(1-dust)+np.array([.63,.55,.45])*dust
st=cv2.resize(r.random((1,W//5)).astype(np.float32),(W,1),interpolation=cv2.INTER_CUBIC); st=np.clip((cv2.GaussianBlur(st,(0,0),3)-.62)*2.2,0,1)*np.clip(.35+.5*y+.12*nz(60),0,1)*.35; a=a*(1-st[...,None])+np.array([.50,.41,.32])*st[...,None]
ch=(nz(5)>3.15)|((nz(9)>2.9)&(nz(40)>.6)); c=cv2.GaussianBlur(ch.astype(np.float32),(0,0),1.2)[...,None]; a=a*(1-c)+np.array([.46,.47,.48])*c
Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).save(sys.argv[1]); print('ok')
