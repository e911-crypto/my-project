# Вырезать из модели АБК старые плоские флаги (полотнища из коробок): остаются только тканевые (SiteProps.cloth_flag). python3 -I abk_flags.py abk.glb
import json,struct,sys,os,numpy as np
f=sys.argv[1]; d=bytearray(open(f,'rb').read()); n=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+n]); B0=28+n; tot=0; SX,SZ=[float(v) for v in sys.argv[2:4]] if len(sys.argv)>3 else (1,1)
def info(i):
    a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; return a,B0+v.get('byteOffset',0)+a.get('byteOffset',0),v.get('byteStride',0)
for m in j['meshes']:
    for p in m['primitives']:
        nm=j['materials'][p['material']]['name']
        if nm not in('bld_sky','bld_white','bld_yellow','bld_blue'): continue
        nd=[x for x in j['nodes'] if x.get('mesh')==j['meshes'].index(m)][0]; x,y,z,w=nd.get('rotation',[0,0,0,1]); R=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]); Tn=np.array(nd.get('translation',[0,0,0])); a,o,st=info(p['attributes']['POSITION']); st=st or 12; P=np.lib.stride_tricks.as_strided(np.frombuffer(d,np.uint8,a['count']*st-(st-12),o),(a['count'],12),(st,1)).copy().view(np.float32)
        a,o,_=info(p['indices']); t=np.uint32 if a['componentType']==5125 else np.uint16; I=np.frombuffer(d,t,a['count'],o).reshape(-1,3).copy(); q=P[I]@R.T+Tn; q[...,0]*=SX; q[...,2]*=SZ
        c=(q[...,1]>7.12)&(q[...,1]<8.15)&(np.abs(q[...,2]+9.5)<.03)&(((q[...,0]>7.045)&(q[...,0]<8.7))|((q[...,0]>9.445)&(q[...,0]<11.1))); k=c.all(1); I[k]=I[k][:,:1]; print('   около флагштоков:',q[(np.abs(q[...,2]+9.5)<.05).all(1)].reshape(-1,3).min(0).round(2).tolist() if (np.abs(q[...,2]+9.5)<.05).all(1).any() else '-',q[(np.abs(q[...,2]+9.5)<.05).all(1)].reshape(-1,3).max(0).round(2).tolist() if (np.abs(q[...,2]+9.5)<.05).all(1).any() else '-'); d[o:o+I.nbytes]=I.tobytes(); tot+=int(k.sum()); print(nm,int(k.sum()))
print('вырезано треугольников',tot)
if tot: open(f+'.tmp','wb').write(d); os.replace(f+'.tmp',f)
