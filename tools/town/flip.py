# flip.py — ищет в glb замкнутые островки с гранями внутрь (отрицательный объём): python3 -I flip.py файлы…
import sys; sys.path.insert(0,'/tmp/claude-0/s/858335381994/scratchpad/sk_site')
import sys,json,struct,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
CT={5120:'i1',5121:'u1',5122:'i2',5123:'u2',5125:'u4',5126:'f4'}; NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
for fn in sys.argv[1:]:
    b=open(fn,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); B=b[20+n+8:]
    def acc(i):
        a=J['accessors'][i]; v=J['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); t=np.dtype('<'+CT[a['componentType']]); c=NC[a['type']]; st=v.get('byteStride',0)
        if st and st!=t.itemsize*c: return None
        return np.frombuffer(B,t,count=a['count']*c,offset=o).reshape(-1,c)
    tot=0; rep=[]
    for m in J['meshes']:
        for p in m['primitives']:
            if 'indices' not in p: continue
            P=acc(p['attributes']['POSITION']); I=acc(p['indices'])
            if P is None or I is None: continue
            I=I.reshape(-1,3).astype(int); q,inv=np.unique(np.round(P,5),axis=0,return_inverse=True); inv=inv.ravel(); F=inv[I]; k=len(q)
            nc,l=connected_components(coo_matrix((np.ones(len(F)*2),(np.r_[F[:,0],F[:,1]],np.r_[F[:,1],F[:,2]])),shape=(k,k)),directed=False); fl=l[F[:,0]]
            # замкнутость: каждое ребро ровно у двух граней
            E=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); key=E[:,0]*k+E[:,1]; u,ui,cn=np.unique(key,return_inverse=True,return_counts=True); bad=np.bincount(np.tile(fl,3),weights=(cn[ui]!=2),minlength=nc)>0
            T=q[F]; ctr=np.array([np.bincount(fl,weights=T[:,:,a].mean(1),minlength=nc)/np.maximum(np.bincount(fl,minlength=nc),1) for a in range(3)]).T
            T=T-ctr[fl][:,None]; vol=np.bincount(fl,weights=np.einsum('ij,ij->i',T[:,0],np.cross(T[:,1],T[:,2]))/6,minlength=nc)
            s=(vol<-1e-7)&~bad&(np.bincount(fl,minlength=nc)>3)
            if s.any(): tot+=int(s.sum()); rep.append((m['name'],J['materials'][p['material']]['name'] if 'material' in p else '',int(s.sum()),round(float(-vol[s].sum()),4)))
    print(fn.split('/')[-1],'вывернуто островков:',tot,rep[:14])
