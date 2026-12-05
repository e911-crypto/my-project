import sys, json, struct
import numpy as np
def load(p):
    b=open(p,'rb').read(); off=12; js=None; bn=None
    while off<len(b):
        ln,tp=struct.unpack('<II',b[off:off+8]); ch=b[off+8:off+8+ln]
        if tp==0x4E4F534A: js=json.loads(ch)
        elif tp==0x004E4942: bn=ch
        off+=8+ln
    return js,bn
def acc(js,bn,i):
    a=js['accessors'][i]; bv=js['bufferViews'][a['bufferView']]
    n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]; dt={5126:np.float32,5123:np.uint16,5125:np.uint32,5121:np.uint8}[a['componentType']]
    o=bv.get('byteOffset',0)+a.get('byteOffset',0)
    arr=np.frombuffer(bn,dtype=dt,count=a['count']*n,offset=o).reshape(a['count'],n)
    if a.get('normalized') and dt==np.uint8: arr=arr/255.0
    elif a.get('normalized') and dt==np.uint16: arr=arr/65535.0
    return arr
js,bn=load(sys.argv[1]); skin=js['skins'][0]; jn=[js['nodes'][j]['name'] for j in skin['joints']]
for m in js['meshes']:
    for pr in m['primitives']:
        mat=js['materials'][pr['material']]['name']
        if mat not in ('m_zone','m_main'): continue
        P=acc(js,bn,pr['attributes']['POSITION']); J=acc(js,bn,pr['attributes']['JOINTS_0']); W=acc(js,bn,pr['attributes']['WEIGHTS_0'])
        sel=(P[:,1]>0.86)&(P[:,1]<0.99)&(P[:,2]>0.05)&(np.abs(P[:,0])<0.08)
        if not sel.any(): continue
        tot={}
        for j,w in zip(J[sel],W[sel]):
            for a,b in zip(j,w):
                if b>0.01: tot[jn[int(a)]]=tot.get(jn[int(a)],0)+float(b)
        n=sel.sum(); print(m['name'],mat,'вершин',n,{k:round(v/n,3) for k,v in sorted(tot.items(),key=lambda x:-x[1])})
        print('   глубина Z: мин %.3f макс %.3f'%(P[sel,2].min(),P[sel,2].max()))
