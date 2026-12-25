# Соединённые куски материала material_26 у Cruze: где среди них рамка чужого номера, а где чёрные накладки, ножки зеркал и окантовка
import json,struct,sys,numpy as np
from collections import defaultdict
src=sys.argv[1]; d=bytearray(open(src,'rb').read()); n=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+n]); B0=28+n
def acc(i):
    a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; o=B0+v.get('byteOffset',0)+a.get('byteOffset',0); ct={5121:np.uint8,5123:np.uint16,5125:np.uint32,5126:np.float32}[a['componentType']]; k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]; st=v.get('byteStride',0) or k*np.dtype(ct).itemsize
    return a,o,ct,k,st
def rd(i):
    a,o,ct,k,st=acc(i); sz=np.dtype(ct).itemsize
    return np.stack([np.frombuffer(d,ct,1 if k==1 else k,o+q*st) for q in range(a['count'])]) if st!=k*sz else np.frombuffer(d,ct,a['count']*k,o).reshape(-1,k)
def mat(nd):
    if 'matrix' in nd: return np.array(nd['matrix']).reshape(4,4).T
    M=np.eye(4); x,y,z,w=nd.get('rotation',[0,0,0,1]); s=nd.get('scale',[1,1,1]); R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]); M[:3,:3]=R*np.array(s); M[:3,3]=nd.get('translation',[0,0,0]); return M
out=[]
def walk(i,P):
    nd=j['nodes'][i]; M=P@mat(nd)
    if 'mesh' in nd:
        for p in j['meshes'][nd['mesh']]['primitives']:
            m=j['materials'][p['material']]['name']
            if m in ('material_26','material_25','material_18','material_24','material_23'): out.append((nd.get('name'),p,M,m))
    for k in nd.get('children',[]): walk(k,M)
for r in j['scenes'][j.get('scene',0)]['nodes']: walk(r,np.eye(4))
for name,p,M,m in out:
    P=rd(p['attributes']['POSITION']).astype(float); P=(np.c_[P,np.ones(len(P))]@M.T)[:,:3]; I=rd(p['indices']).reshape(-1,3).astype(int)
    key=np.unique(P.round(4),axis=0,return_inverse=True)[1].ravel(); par=list(range(key.max()+1))
    def f(x):
        while par[x]!=x: par[x]=par[par[x]]; x=par[x]
        return x
    for t in key[I]:
        a=f(t[0])
        for q in t[1:]: par[f(q)]=a
    g=defaultdict(list)
    for k,t in enumerate(key[I]): g[f(t[0])].append(k)
    print('==',m,name,len(I),'треуг., кусков',len(g),'прим.',p['indices'])
    for c in sorted(g.values(),key=len,reverse=True)[:14]:
        q=P[I[c]].reshape(-1,3); print('  ',len(c),q.min(0).round(2),q.max(0).round(2))
