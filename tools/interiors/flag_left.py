import json,struct,sys,numpy as np
d=open(sys.argv[1],'rb').read(); n=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+n]); B0=28+n; live=dead=0
def acc(i):
    a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; o=B0+v.get('byteOffset',0)+a.get('byteOffset',0); return a,o,v.get('byteStride',0)
for m in j['meshes']:
    for p in m['primitives']:
        nm=j['materials'][p['material']]['name']
        if nm not in('bld_sky','bld_white','bld_yellow','bld_blue'): continue
        a,o,s=acc(p['attributes']['POSITION']); s=s or 12; P=np.ndarray((a['count'],3),'f4',d,o,(s,4)) if a['componentType']==5126 else None
        if P is None: print('сжатые координаты',a['componentType']); continue
        nd=[x for x in j['nodes'] if x.get('mesh')==j['meshes'].index(m)][0]
        a,o,_=acc(p['indices']); I=np.frombuffer(d,np.uint32 if a['componentType']==5125 else np.uint16,a['count'],o).reshape(-1,3); q=P[I].astype(float)
        x,y,z,w=nd.get('rotation',[0,0,0,1]); R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]); q=(q*np.array(nd.get('scale',[1,1,1])))@R.T+np.array(nd.get('translation',[0,0,0]))
        c=((q[...,1]>7.12)&(q[...,1]<8.15)&(np.abs(q[...,2]+9.5)<.03)&(((q[...,0]>7.045)&(q[...,0]<8.7))|((q[...,0]>9.445)&(q[...,0]<11.1)))).all(1); z=np.linalg.norm(np.cross(q[c][:,1]-q[c][:,0],q[c][:,2]-q[c][:,0]),axis=1); live+=int((z>1e-9).sum()); dead+=int((z<=1e-9).sum())
print(sys.argv[1].split('scratchpad/')[1],'видимых треугольников полотнищ',live,'вырожденных',dead)
