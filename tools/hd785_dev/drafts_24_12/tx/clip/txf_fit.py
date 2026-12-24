"""Сдвиг контура плит передней опоры КПП (TXF_OUT + болты + окно) по листу 9JY03222 (стр. 208): минимум среднего расстояния до линий."""
import sys,os,cv2,numpy as np
from scipy.ndimage import distance_transform_edt as edt
S=os.environ['S']; sys.path[:0]=[os.environ['R']+'/tx/hp']
import z208 as Z, hd785_frame_dims as D
g=cv2.imread(S+'/man/p600-0208.png',0); dt=edt(g>140)
s=243.8*2
def dense(p,closed=True):
    p=np.array(p,float); q=np.vstack([p,p[:1]]) if closed else p; o=[]
    for a,b in zip(q[:-1],q[1:]):
        n=max(2,int(np.hypot(*(b-a))/.001)); o.append(a+(b-a)*np.linspace(0,1,n,endpoint=False)[:,None])
    return np.vstack(o)
circ=lambda z,y,r:np.array([(z+r*np.cos(a),y+r*np.sin(a)) for a in np.linspace(0,6.283,90)])
sets=dict(out=dense(D.TXF_OUT),inn=dense(D.TXF_IN),win=dense(D.TXF_WIN),holes=np.vstack([circ(z,y,.0165) for z,y in D.TXF_BOLTS]),lug=dense([(1.478,1.403),(1.4765,1.325),(1.466,1.314),(1.439,1.3095),(1.386,1.318),(1.370,1.327),(1.368,1.352),(1.375,1.388),(1.3805,1.418)],False),lughole=circ(1.4196,1.345,.015))
def cost(P,dz,dy):
    u,v=Z.uv(P[:,0]+dz,P[:,1]+dy); u=np.clip(np.round(np.asarray(u)).astype(int),0,g.shape[1]-1); v=np.clip(np.round(np.asarray(v)).astype(int),0,g.shape[0]-1)
    return u,v
import inspect; print(inspect.getsource(Z.uv))
for k,P in list(sets.items())+[('all',np.vstack(list(sets.values())))]:
    best=[]
    for dz in np.arange(-.05,.0501,.002):
        for dy in np.arange(-.05,.0501,.002):
            try: u,v=cost(P,dz,dy); d=dt[v,u] if dt.shape[0]>dt.shape[1] or True else 0
            except Exception as e: raise
            best.append((np.minimum(d/s*1000,12).mean(),round(dz*1000),round(dy*1000)))
    best.sort(); base=[b for b in best if b[1:]==(0,0)][0][0]
    print(k,'в нуле %.2f мм;'%base,'лучшие',[(round(a,2),b,c) for a,b,c in best[:4]])
