# Куски сетки машины по материалам: место, размер, цвет — чтобы назначить хром, пластик, фонари. python3 -I parts.py модель.glb материал[,материал] [мин. треуг.] [сколько]
import json,struct,sys,numpy as np
from collections import defaultdict
d=open(sys.argv[1],'rb').read(); n=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+n]); B0=28+n; want=sys.argv[2].lower().split(','); mn=int(sys.argv[3]) if len(sys.argv)>3 else 1; top=int(sys.argv[4]) if len(sys.argv)>4 else 40
def rd(i):
    a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; ct={5121:np.uint8,5123:np.uint16,5125:np.uint32,5126:np.float32}[a['componentType']]; k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]; o=B0+v.get('byteOffset',0)+a.get('byteOffset',0); st=v.get('byteStride',0); sz=np.dtype(ct).itemsize*k
    if st and st!=sz: r=np.frombuffer(d,np.uint8,a['count']*st-(st-sz),o); r=np.lib.stride_tricks.as_strided(r,(a['count'],sz),(st,1)).copy(); return r.view(ct).reshape(-1,k)
    return np.frombuffer(d,ct,a['count']*k,o).reshape(-1,k)
def tex(mt):
    try: import sys as s_; s_.path.insert(0,'/tmp/claude-0/s/858335381994/scratchpad/cv_site'); import cv2; im=j['images'][j['textures'][mt['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]; v=j['bufferViews'][im['bufferView']]; return cv2.imdecode(np.frombuffer(d,np.uint8,v['byteLength'],B0+v.get('byteOffset',0)),1)[...,::-1]
    except Exception: return None
for m in j['meshes']:
    for p in m['primitives']:
        mt=j['materials'][p['material']]
        if mt['name'].lower() not in want: continue
        P=rd(p['attributes']['POSITION']).astype(float); I=rd(p['indices']).reshape(-1,3).astype(int); U=rd(p['attributes']['TEXCOORD_0']) if 'TEXCOORD_0' in p['attributes'] else None; T=tex(mt)
        key=np.unique(P.round(4),axis=0,return_inverse=True)[1].ravel(); par=np.arange(key.max()+1)
        E=np.concatenate([key[I[:,:2]],key[I[:,1:]]])
        while True:      # распространение наименьшей метки
            a=np.minimum(par[E[:,0]],par[E[:,1]]); q=par.copy(); np.minimum.at(q,E[:,0],a); np.minimum.at(q,E[:,1],a); q=q[q]
            if (q==par).all(): break
            par=q
        lab=par[key[I[:,0]]]; o=np.argsort(lab,kind='stable'); u,s=np.unique(lab[o],return_index=True); G=np.split(o,s[1:]); G=[g for g in G if len(g)>=mn]; print('==',mt['name'],len(I),'треуг., кусков',len(u))
        sc=[(np.ptp(P[I[g]].reshape(-1,3),axis=0).sum(),g) for g in G]; sc.sort(key=lambda x:-x[0])
        for z,g in sc[:top]:
            q=P[I[g]].reshape(-1,3); c=''
            if T is not None: uv=U[I[g]].mean(1)%1.0; c=np.median(T[(uv[:,1]*T.shape[0]).astype(int)%T.shape[0],(uv[:,0]*T.shape[1]).astype(int)%T.shape[1]],0).astype(int).tolist()
            print('  %5d'%len(g),q.min(0).round(2).tolist(),q.max(0).round(2).tolist(),c)
