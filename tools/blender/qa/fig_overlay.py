"""Наложение контура детали на рисунок каталога (24.12.2026): масштаб и оси изометрии заданы, подбирается только сдвиг.
  S=<черновики> F=<узел.blend> [TAG=имя] python3 fig_overlay.py <№ рисунка> <пкс/мм> <номер детали> …
Нужен $S/cat/fig_<№>.png (node tools/hd785_catalog/catimg.js $S/cat <№>, затем перевод .pbm в .png). Печатает среднее отклонение, долю линий в пределах 2 пкс и 95 %;
картинка — $S/man/reg_<TAG>.png. Проверяет линии МОДЕЛИ: лишнюю линию рисунка, которой нет в модели, искать на картинке глазами."""
import bpy,os,sys
import numpy as np, cv2
from scipy.ndimage import distance_transform_edt as edt
S=os.environ['S']; bpy.ops.wm.open_mainfile(filepath=os.environ['F']); fid=sys.argv[1]; k=float(sys.argv[2]); out=[]
im=cv2.imread(S+'/cat/fig_%s.png'%fid,0); ink=im<128; D=edt(~ink).astype(np.float32); print('лист',im.shape); vis=cv2.cvtColor(im,cv2.COLOR_GRAY2BGR); vis=cv2.resize(vis,None,fx=2,fy=2,interpolation=cv2.INTER_NEAREST)
for pn in sys.argv[3:]:
    o=next(o for o in bpy.data.objects if pn in o.name); V=np.array([(o.matrix_world@v.co)[:] for v in o.data.vertices])*1000; x,y,z=V[:,0],V[:,2],-V[:,1]
    P=np.c_[.866*k*(x-z),.5*k*(x+z)-k*y]; d=x+z+y; sf=3; lo=P.min(0)-4; W,H=((P.max(0)-lo+4)*sf).astype(int); zb=np.full((H,W),-1e9,np.float32)
    for p in o.data.polygons:
        f=p.vertices[:]
        for a in range(1,len(f)-1):
            i=[f[0],f[a],f[a+1]]; t=(P[i]-lo)*sf; dd=d[i]; ar=(t[1,0]-t[0,0])*(t[2,1]-t[0,1])-(t[2,0]-t[0,0])*(t[1,1]-t[0,1])
            if abs(ar)<1e-6: continue
            x0,y0=np.floor(t.min(0)).astype(int); x1,y1=np.ceil(t.max(0)).astype(int); gx,gy=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1))
            w1=((gx-t[0,0])*(t[2,1]-t[0,1])-(gy-t[0,1])*(t[2,0]-t[0,0]))/ar; w2=((gy-t[0,1])*(t[1,0]-t[0,0])-(gx-t[0,0])*(t[1,1]-t[0,1]))/ar
            m=(w1>=-1e-3)&(w2>=-1e-3)&(w1+w2<=1.001); q=dd[0]+w1*(dd[1]-dd[0])+w2*(dd[2]-dd[0]); s=zb[y0:y1+1,x0:x1+1]; m&=q>s; s[m]=q[m]
    b=zb>-1e8; e=np.zeros_like(b); zz=np.where(b,zb,-400-0*zb+zb[b].min()); e[:,1:]|=np.abs(np.diff(zz,axis=1))>12; e[1:]|=np.abs(np.diff(zz,axis=0))>12
    ys,xs=np.nonzero(e); E=np.c_[xs,ys]/sf; E=E[::max(1,len(E)//4000)]; best=(9e9,)
    h,w=ink.shape
    def cost(tx,ty):
        a=np.round(E[:,0]+tx).astype(int); c=np.round(E[:,1]+ty).astype(int); m=(a>=0)&(c>=0)&(a<w)&(c<h)
        if m.mean()<.97: return 9e9
        return np.minimum(D[c[m],a[m]],6).mean()
    for tx in range(-20,w-int(W/sf)+20,4):
        for ty in range(-20,h-int(H/sf)+20,4):
            c=cost(tx,ty)
            if c<best[0]: best=(c,tx,ty)
    for tx in np.arange(best[1]-5,best[1]+5.1,.5):
        for ty in np.arange(best[2]-5,best[2]+5.1,.5):
            c=cost(tx,ty)
            if c<best[0]: best=(c,tx,ty)
    a=np.round(E[:,0]+best[1]).astype(int).clip(0,w-1); c=np.round(E[:,1]+best[2]).astype(int).clip(0,h-1); dd=D[c,a]
    print('%-16s сдвиг %s среднее %.2f пкс = %.1f мм; в пределах 2 пкс %.0f %%, 95 %% ≤ %.1f пкс = %.0f мм'%(pn,best[1:],dd.mean(),dd.mean()/k,100*(dd<=2).mean(),np.percentile(dd,95),np.percentile(dd,95)/k))
    for u,v in np.c_[xs,ys]/sf+np.array(best[1:]): cv2.circle(vis,(int(round(u*2)),int(round(v*2))),0,(0,0,255),-1)
    out.append((best[1:],P.max(0)-P.min(0)))
b0=np.min([np.array(a) for a,_ in out],0)-15; b1=np.max([np.array(a)+s for a,s in out],0)+20; x0,y0,x1,y1=(np.r_[b0,b1]*2).astype(int); x0,y0=max(x0,0),max(y0,0); cv2.imwrite(S+'/man/reg_%s.png'%os.environ.get('TAG',fid),vis[y0:y1,x0:x1]); print(vis[y0:y1,x0:x1].shape)
