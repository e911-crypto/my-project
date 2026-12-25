import sys,json,struct,numpy as np
b=open(sys.argv[1],'rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); B=b[20+n+8:]
CT={5120:'i1',5121:'u1',5122:'i2',5123:'u2',5125:'u4',5126:'f4'}; NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def acc(i):
    a=J['accessors'][i]; v=J['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); t=np.dtype('<'+CT[a['componentType']]); c=NC[a['type']]; st=v.get('byteStride',0)
    if st and st!=t.itemsize*c: return np.lib.stride_tricks.as_strided(np.frombuffer(B,t,offset=o,count=(a['count']-1)*st//t.itemsize+c),(a['count'],c),(st,t.itemsize)).copy()
    return np.frombuffer(B,t,count=a['count']*c,offset=o).reshape(-1,c)
for m in J['meshes']:
    if sys.argv[2] not in m['name']: continue
    for p in m['primitives']:
        P=acc(p['attributes']['POSITION']); I=acc(p['indices']).reshape(-1,3); mt=J['materials'][p['material']]['name']; print(m['name'],mt,len(P),len(I),list(p['attributes']),J['accessors'][p['indices']]['componentType'])
        T=P[I]; N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); A=np.linalg.norm(N,axis=1)/2; c=T.mean(1); s=(c[:,0]>17.055)&(A>.05)
        if s.any():
            z=c[s][:,2]; nx=N[s][:,0]; print('  лица +x:',s.sum(),'z>2.2:',(z>2.2).sum(),'внутрь:',(nx<0).sum()); 
            if 'COLOR_0' in p['attributes']: C=acc(p['attributes']['COLOR_0'])[I[s]].mean(1).astype(float); print('  цвет z>2.2',C[z>2.2].mean(0).round(3),'z<2.2',C[z<2.2].mean(0).round(3))
            n=acc(p['attributes']['NORMAL'])[I[s]].mean(1); print('  нормаль z>2.2',n[z>2.2].mean(0).round(2),'z<2.2',n[z<2.2].mean(0).round(2))
