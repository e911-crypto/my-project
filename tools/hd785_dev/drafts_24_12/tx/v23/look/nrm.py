import json,struct,sys,numpy as np
def load(p):
    b=open(p,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); B=b[28+n:]; R=[]
    CT={5126:np.float32,5120:np.int8,5125:np.uint32,5123:np.uint16}
    def acc(i,w):
        a=J['accessors'][i]; v=J['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); t=np.dtype(CT[a['componentType']]); st=v.get('byteStride',t.itemsize*w)
        r=np.frombuffer(B,np.uint8,count=st*a['count'],offset=o).reshape(a['count'],st)[:,:t.itemsize*w].copy().view(t).reshape(-1,w); return r.astype(np.float64)
    for m in J['meshes']:
        for p in m['primitives']: R.append((acc(p['attributes']['POSITION'],3),acc(p['attributes']['NORMAL'],3)/127,acc(p['indices'],1).astype(int).reshape(-1,3)))
    return R
for nm in ('chassis','units','body','cabin'):
    for d in ('v2','v2n'):
        A=T=0;tr=0
        for V,N,I in load(f'{sys.argv[1]}/{d}/hd785_v2_{nm}.glb'):
            c=np.cross(V[I[:,1]]-V[I[:,0]],V[I[:,2]]-V[I[:,0]]); l=np.linalg.norm(c,axis=1); u=c/np.maximum(l,1e-15)[:,None]; a=l/2; big=a>0.003
            n=N[I]; n/=np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-9); dev=np.degrees(np.arccos(np.clip(np.abs(np.einsum('ijk,ik->ij',n,u)).min(1),0,1)))
            T+=a[big].sum(); A+=a[big&(dev>8)].sum(); tr+=len(I)
        print(nm,d,'треуг.',tr,'крупные грани, м²',round(T,1),'с ложным наклоном нормали >8°, м²',round(A,2))
