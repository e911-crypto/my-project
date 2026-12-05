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
    o=bv.get('byteOffset',0)+a.get('byteOffset',0); cnt=a['count']; st=bv.get('byteStride',0)
    raw=np.frombuffer(bn,dtype=np.uint8,count=bv['byteLength'],offset=bv.get('byteOffset',0))
    arr=np.frombuffer(bn,dtype=dt,count=cnt*n,offset=o) if not st or st==n*np.dtype(dt).itemsize else None
    return arr.reshape(cnt,n)
def quat_m(q):
    x,y,z,w=q; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
for p in sys.argv[1:]:
    js,bn=load(p); nodes=js['nodes']
    par={}
    for i,n in enumerate(nodes):
        for c in n.get('children',[]): par[c]=i
    def gmat(i):
        n=nodes[i]; M=np.eye(4)
        M[:3,:3]=quat_m(n.get('rotation',[0,0,0,1]))*np.array(n.get('scale',[1,1,1])); M[:3,3]=n.get('translation',[0,0,0])
        return gmat(par[i])@M if i in par else M
    names={n.get('name'):i for i,n in enumerate(nodes)}
    J={k:gmat(names[k])[:3,3] for k in ('chest','neck','head','spine','eyes') if k in names}
    P=[]
    for m in js['meshes']:
        for pr in m['primitives']: P.append(acc(js,bn,pr['attributes']['POSITION']))
    P=np.concatenate(P)
    ch=J['chest']; nk=J['neck']
    print(p, {k:np.round(v,3).tolist() for k,v in J.items()})
    for dy in np.arange(-0.25,0.40,0.05):
        y=ch[1]+dy; sel=P[(np.abs(P[:,1]-y)<0.012)&(np.abs(P[:,0])<0.06)&(P[:,2]<ch[2])]
        selw=P[(np.abs(P[:,1]-y)<0.012)&(np.abs(P[:,2]-ch[2])<0.05)]
        if len(sel): print('  dy %+.2f  спина %.3f  полуширина %.3f'%(dy, ch[2]-sel[:,2].min(), np.abs(selw[:,0]).max() if len(selw) else -1))
