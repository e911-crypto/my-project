# Кривизна кузова под номером: передняя (задняя) поверхность по сетке точек ±26 см × ±4,5 см, посадка z = z0 + b·(y−yc) − k·x². python3 -I plate_bend.py <папка моделей> <car_look.gd>
import json,struct,sys,re,numpy as np
src=open(sys.argv[2]).read(); a=src.index('const PLATE'); PL={k:[[list(map(float,t.split(','))) if t.strip() else [] for t in re.findall(r'\[([-\d., ]*)\]',v)]][0] for k,v in re.findall(r'"(\w+)": \[((?:\[[-\d., ]*\](?:, )?)+)\]',src[a:src.index('const NO_CABIN')])}
X=np.linspace(-.26,.26,14); Y=np.linspace(-.045,.045,4)
for k,v in PL.items():
    if k=='pajero': continue
    d=open('%s/%s.glb'%(sys.argv[1],k),'rb').read(); n=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+n]); B0=28+n; T=[]
    def rd(i):
        a=j['accessors'][i]; w=j['bufferViews'][a['bufferView']]; ct={5123:np.uint16,5125:np.uint32,5126:np.float32}[a['componentType']]; kk={'SCALAR':1,'VEC3':3}[a['type']]; o=B0+w.get('byteOffset',0)+a.get('byteOffset',0); sz=np.dtype(ct).itemsize*kk; st=w.get('byteStride',0) or sz
        return np.lib.stride_tricks.as_strided(np.frombuffer(d,np.uint8,a['count']*st-(st-sz),o),(a['count'],sz),(st,1)).copy().view(ct).reshape(-1,kk)
    for m in j['meshes']:
        for p in m['primitives']:
            if k=='cruze' and j['materials'][p['material']]['name']=='material_25' or k=='passat' and j['materials'][p['material']]['name'].lower().startswith('plate'): continue
            T.append(rd(p['attributes']['POSITION']).astype(float)[rd(p['indices']).reshape(-1,3).astype(int)])
    T=np.concatenate(T); o=[]
    for e,(sg) in enumerate((1,-1)):
        yc,zc,tl=v[e]; t=T*[1,1,sg]; m=(t[...,2].max(1)>zc-.25)&(t[...,1].min(1)<yc+.06)&(t[...,1].max(1)>yc-.06)&(t[...,0].min(1)<.28)&(t[...,0].max(1)>-.28); t=t[m]; A,B,C=t[:,0],t[:,1],t[:,2]; den=(B[:,1]-C[:,1])*(A[:,0]-C[:,0])+(C[:,0]-B[:,0])*(A[:,1]-C[:,1]); ok=np.abs(den)>1e-10; A,B,C,den=A[ok],B[ok],C[ok],den[ok]; Z=np.full((len(X),len(Y)),np.nan)
        for i,x in enumerate(X):
            for q,y in enumerate(Y+yc):
                l1=((B[:,1]-C[:,1])*(x-C[:,0])+(C[:,0]-B[:,0])*(y-C[:,1]))/den; l2=((C[:,1]-A[:,1])*(x-C[:,0])+(A[:,0]-C[:,0])*(y-C[:,1]))/den; l3=1-l1-l2; h=(l1>=-1e-6)&(l2>=-1e-6)&(l3>=-1e-6)
                if h.any(): Z[i,q]=(l1*A[:,2]+l2*B[:,2]+l3*C[:,2])[h].max()
        g=np.isfinite(Z); xx,yy=np.meshgrid(X,Y,indexing='ij'); xx,yy,zz=xx[g],yy[g],Z[g]
        if len(zz)<8: o.append('нет данных'); continue
        w=np.ones(len(zz))
        for _ in range(12): F=np.column_stack([np.ones(len(zz)),yy,-xx**2])*w[:,None]; c=np.linalg.lstsq(F,zz*w,rcond=None)[0]; r=zz-np.column_stack([np.ones(len(zz)),yy,-xx**2])@c; w=1/(1+(r/.004)**2)
        kk=float(np.clip(c[2],0,1.2)); prot=float(np.max((Z-(c[0]+c[1]*Y[None]-kk*X[:,None]**2))[g])); z0=c[0]+max(0,min(prot,.03)); o.append([round(yc,3),round(z0+.001,3),round(-float(np.degrees(np.arctan(c[1]))),1),round(kk,3),'край отстаёт мм',round(kk*.26**2*1e3),'выступы мм',round(prot*1e3),'было z',zc,'накл',tl])
    print(k,*o,sep=' | ')
