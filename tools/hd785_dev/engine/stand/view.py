"""python3 view.py <имя>[,имя2] вид(x,y,z) центр(мм) высота(мм) [fig] [ENG=шаблон соседей | all | none] — рендер npz узла (цветной) с соседями (серые) рядом с рисунком каталога"""
import sys as _s;_s.path.insert(0,'/tmp/claude-0/s/704453742176/scratchpad/eng3/');import _guard;_guard.cap()
import sys,os;sys.path.insert(0,'/tmp/claude-0/s/704453742176/scratchpad/eng3')
from eq import *
from PIL import Image
nm=sys.argv[1].split(',');w=[float(q) for q in sys.argv[2].split(',')];c=np.array([float(q) for q in sys.argv[3].split(',')])/1e3;h=float(sys.argv[4])/1e3;fig=sys.argv[5] if len(sys.argv)>5 and sys.argv[5]!='-' else None
out=sys.argv[6] if len(sys.argv)>6 else 'view_%s.png'%nm[0]; W,H=int(os.environ.get('W',1100)),int(os.environ.get('H',1100))
it=[];pal=[(0.30,0.55,0.85),(0.90,0.60,0.25),(0.40,0.72,0.40),(0.85,0.40,0.40),(0.62,0.50,0.82),(0.30,0.72,0.74),(0.88,0.78,0.30),(0.75,0.55,0.42)];only=os.environ.get('ONLY');no=os.environ.get('NOT')
for n in nm:
    for i,(a,v,t) in enumerate(load_npz(S+'out_%s.npz'%n)):
        if only and not any(q in a for q in only.split(',')): continue
        if no and any(q in a for q in no.split(',')): continue
        it.append((v.astype(float),t,pal[hash(a.split('@')[1])%8]))
E=os.environ.get('ENG','all');r=h*max(W/H,1)*0.75
if E!='none':
    ids=box(c-r,c+r,tuple(q for q in os.environ.get('SKIP','').split(',') if q))
    if E!='all': ids=[i for i in ids if any(q in N[i] for q in E.split(','))]
    it+=[(*vt(i),(0.90,0.90,0.88)) for i in ids]
clip=float(os.environ['CLIP'])/1e3 if 'CLIP' in os.environ else None
up=(0,1,0) if abs(w[1])<0.95*np.linalg.norm(w) else (0,0,1) if not os.environ.get('UP') else tuple(float(q) for q in os.environ['UP'].split(','))
im=render(it,w,up,None,c,h,W,H,clip=clip,edge=0.0015)
if fig:
    f=Image.open(S+'figs/%s.png'%fig).convert('RGB');b=os.environ.get('CROP')
    if b: f=f.crop([int(q) for q in b.split(',')])
    f=f.resize((int(f.width*H/f.height),H),Image.LANCZOS);s=Image.new('RGB',(im.width+f.width+10,H),(255,255,255));s.paste(im,(0,0));s.paste(f,(im.width+10,0));im=s
im.save(S+out);print(im.size)
