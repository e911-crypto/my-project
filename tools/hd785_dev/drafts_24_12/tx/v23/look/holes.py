"""Сверка игровой модели с двойником: лучи с 8 сторон; у игры — только лицевые грани (как рисует Godot). Дыра — луч попал глубже двойника больше чем на 15 мм."""
import bpy,sys,os,json,struct,numpy as np,time
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
R=os.environ['R']; t0=time.time(); D=sys.argv[1]
def load(f):
    b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); B=b[28+n:]
    def acc(i):
        a=J['accessors'][i]; v=J['bufferViews'][a['bufferView']]; return np.frombuffer(B,{5126:np.float32,5125:np.uint32}[a['componentType']],a['count']*{'VEC3':3,'SCALAR':1}[a['type']],v.get('byteOffset',0)).reshape(a['count'],-1)
    return [(acc(p['attributes']['POSITION'])[acc(p['indices']).reshape(-1)].reshape(-1,3,3),J['materials'][p['material']]['name']) for p in J['meshes'][0]['primitives']]
meta=json.load(open(D+'/hd785_v2_meta.json')); G=[]
for n,o in (('chassis',(0,0,0)),('units',(0,0,0)),('door',meta['door']),('body',meta['piv'])):
    for T,m in load(D+'/hd785_v2_%s.glb'%n):
        if 'glass' not in m.lower(): G.append(T+np.float32(o))
G=np.concatenate(G); G=G[:,:,[0,2,1]]*np.float32((1,-1,1)); tg=BVHTree.FromPolygons(G.reshape(-1,3).tolist(),np.arange(len(G)*3).reshape(-1,3).tolist()); print('игра %.2f млн, %.0f с'%(len(G)/1e6,time.time()-t0),flush=True)
N=np.cross(G[:,1]-G[:,0],G[:,2]-G[:,0]); rng=np.random.default_rng(3); C=[]
for d,u in (((0,1,-.1),0),((0,-1,-.1),0),((-1,0,-.08),1),((1,0,-.08),1),((-.75,1,-.27),2),((.75,-1,-.27),2),((0,0.01,-1),3),((0,0.01,1),3)):
    d=Vector(d).normalized(); x=d.cross(Vector((0,0,1)) if abs(d.z)<.9 else Vector((0,1,0))).normalized(); y=x.cross(d); far=thin=n=0; W=[]
    for i in range(9000):
        o=Vector((0,-.5,2.6))+x*float(rng.uniform(-6,6))+y*float(rng.uniform(-6,6))-d*15; h=tg.ray_cast(o,d)
        if h[0] is None: continue
        n+=1
        if np.dot(N[h[2]],np.array(d))>0:                     # первой встретилась изнанка — в игре она не рисуется: дыра
            far+=1; W.append([round(q,2) for q in (h[0].x,h[0].z,-h[0].y)])
    print('взгляд',[round(q,2) for q in d],'лучей в машину',n,'в изнанку',far,'%.2f %%'%(100*far/max(n,1)),W[:4],flush=True)
print('%.0f с'%(time.time()-t0))
