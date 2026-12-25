# Лобовое стекло машин: место нижней кромки, наклон, полуширина и высота по стеклу — для дуг дворников (shaders/car_glass.gdshader). python3 -I windscreen.py <папка с glb>
import json,struct,sys,os,numpy as np
G={'cruze':['material_29'],'vaz2106':['Glass'],'nexia':['Glass'],'logan':['glass'],'malibu':['malibuglass'],'duster':['glass'],'tucson':['glass'],'niva':['Glass']}
for f in sorted(os.listdir(sys.argv[1])):
    if not f.endswith('.glb'): continue
    k=f[:-4]; d=open(sys.argv[1]+'/'+f,'rb').read(); n=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+n]); B0=28+n; best=[]; nd=[(q.get('name'),{a:q[a] for a in ('translation','rotation','scale','matrix') if a in q}) for q in j['nodes']]
    def rd(i):
        a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; ct={5121:np.uint8,5123:np.uint16,5125:np.uint32,5126:np.float32}[a['componentType']]; kk={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]; o=B0+v.get('byteOffset',0)+a.get('byteOffset',0); st=v.get('byteStride',0); sz=np.dtype(ct).itemsize*kk
        if st and st!=sz: r=np.frombuffer(d,np.uint8,a['count']*st-(st-sz),o); r=np.lib.stride_tricks.as_strided(r,(a['count'],sz),(st,1)).copy(); return r.view(ct).reshape(-1,kk)
        return np.frombuffer(d,ct,a['count']*kk,o).reshape(-1,kk)
    for m in j['meshes']:
        for p in m['primitives']:
            mt=j['materials'][p['material']]; nm=mt['name'].lower()
            if not ('glass' in nm or nm=='material_29' or mt.get('alphaMode')=='BLEND'): continue
            P=rd(p['attributes']['POSITION']).astype(float); I=rd(p['indices']).reshape(-1,3).astype(int); t=P[I]; nv=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); ar=np.linalg.norm(nv,axis=1)/2; nv/=np.maximum(ar*2,1e-12)[:,None]; nv*=np.sign(nv[:,1:2]+1e-9); c=t.mean(1)
            w=(nv[:,1]>.35)&(nv[:,2]>.22)&(c[:,1]>.75)&(c[:,2]>-.3)&(c[:,2]<1.5)&(np.abs(nv[:,0])<.55)
            if ar[w].sum()<.25: continue
            q=t[w].reshape(-1,3); ny,nz=np.average(nv[w][:,1],weights=ar[w]),np.average(nv[w][:,2],weights=ar[w]); up=np.array([0,nz,-ny]); up/=np.linalg.norm(up); lo=np.percentile(q[:,1],1); b=q[q[:,1]<lo+.10]; cn=b[np.abs(b[:,0])<.25] if (np.abs(b[:,0])<.25).any() else b; s=(q-[0,cn[:,1].mean(),cn[:,2].mean()])@up; best.append((ar[w].sum(),nm,cn[:,1].mean(),cn[:,2].mean(),up[1],up[2],np.abs(b[:,0]).max(),np.abs(q[q[:,1]>np.percentile(q[:,1],99)-.08][:,0]).max(),s.max()))
    print(k,nd[:2],[(x[1],)+tuple(np.round(x[2:],3).tolist())+(round(x[0],2),) for x in sorted(best,reverse=True)[:2]])
