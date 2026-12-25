import sys,json,struct,numpy as np
V2='@S@/m48/game/assets/models/hd785/v2'
for nm in ("front","outer","inner"):
    b=open("%s/hd785_v2_wheel_%s.glb"%(V2,nm),'rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); B=b[28+n:]
    def acc(i):
        a=J['accessors'][i]; v=J['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); t={5123:'<u2',5125:'<u4',5126:'<f4',5121:'u1',5120:'i1',5122:'<i2'}[a['componentType']]; c={'SCALAR':1,'VEC3':3}[a['type']]; w=np.dtype(t).itemsize*c; st=v.get('byteStride',0) or w
        return np.ndarray((a['count'],c),t,B,o,(st,np.dtype(t).itemsize)).copy()
    for p in J['meshes'][0]['primitives']:
        P=acc(p['attributes']['POSITION']).astype('f8'); I=acc(p['indices']).reshape(-1,3); m=J['materials'][p['material']]; r=np.hypot(P[:,1],P[:,2])
        print(nm,m['name'],[round(x,2) for x in m.get('pbrMetallicRoughness',{}).get('baseColorFactor',[1,1,1,1])[:3]],'граней',len(I),'r %.3f…%.3f'%(r.min(),r.max()),'x %.3f…%.3f'%(P[:,0].min(),P[:,0].max()))
        if m['name']!='g2':
            h=np.histogram(r[I].mean(1),bins=[0,.1,.2,.3,.4,.45,.5,.55,.6,.65,.7,.75,.8]); print('   грани по r',dict(zip(np.round(h[1][1:],2).tolist(),h[0].tolist())))
