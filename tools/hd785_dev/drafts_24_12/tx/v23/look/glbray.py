import bpy,sys,json,struct,os,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.environ['R']
def load(f):
    b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); B=b[28+n:]; out=[]
    def acc(i):
        a=J['accessors'][i]; v=J['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0); c=a['count']
        return np.frombuffer(B,{5126:np.float32,5125:np.uint32}[a['componentType']],c*{'VEC3':3,'SCALAR':1}[a['type']],o).reshape(c,-1)
    for p in J['meshes'][0]['primitives']: out.append((acc(p['attributes']['POSITION']),acc(p['indices']).reshape(-1,3),J['materials'][p['material']]))
    return out
cam=np.array((0.2,2.38,0.49))+17.7*np.array((0,.1,1))/np.sqrt(1.01); T=[];C=[]
for f in ('chassis','units'):
    for V,F,m in load(R+'/v23/v2/hd785_v2_%s.glb'%f):
        c=V[F].mean(1); k=(c[:,0]>-1.9)&(c[:,0]<-.7)&(c[:,1]>2.3)&(c[:,1]<3.5)&(c[:,2]>3.0)
        if k.any(): T.append(V[F[k]].reshape(-1,3)); C+= [(f,m['name'],[round(x,3) for x in m['pbrMetallicRoughness']['baseColorFactor'][:3]])]*int(k.sum())
V=np.concatenate(T); t=BVHTree.FromPolygons(V.tolist(),np.arange(len(V)).reshape(-1,3).tolist()); print('треуг.',len(C)); N={}
for y in np.arange(3.16,2.70,-.02):
    r=''
    for x in np.arange(-1.70,-.86,.02):
        d=Vector(np.array((x,y,5.0))-cam).normalized(); h=t.ray_cast(Vector(cam),d); k=C[h[2]] if h[0] is not None else ('-',)
        k=('Y' if len(k)>2 and k[2][0]>.4 and k[2][2]<.05 else 'k',)+tuple(k[:2]); r+=k[0] if h[0] is not None else '.'
    print('%.2f'%y,r)
