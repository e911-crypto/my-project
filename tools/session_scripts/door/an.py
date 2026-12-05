import json,struct,numpy as np
from scipy.spatial import cKDTree
path='/home/user/my-project/game/assets/models/hd785/hd785_chassis.glb'
b=open(path,'rb').read(); jl=struct.unpack_from('<I',b,12)[0]; js=json.loads(b[20:20+jl]); off=20+jl; bl=struct.unpack_from('<I',b,off)[0]; binb=b[off+8:off+8+bl]
node=js['nodes'][0]; shift=np.array(node.get('translation',[0,0,0]))
parts=json.load(open(path+'.parts.json'))
allp=[];own=[]
for k,e in enumerate(parts):
  a=np.array(e['pts']).reshape(-1,3); allp.append(a); own+= [k]*len(a)
T=cKDTree(np.concatenate(allp)); own=np.array(own)
def acc(i):
  a=js['accessors'][i]; bv=js['bufferViews'][a['bufferView']]; o=bv.get('byteOffset',0)+a.get('byteOffset',0)
  ct={5126:np.float32,5125:np.uint32,5123:np.uint16}[a['componentType']]; nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
  return np.frombuffer(binb[o:o+a['count']*nc*np.dtype(ct).itemsize],ct).reshape(-1,nc)
for pi,pr in enumerate(js['meshes'][0]['primitives']):
  P=acc(pr['attributes']['POSITION'])+shift; I=acc(pr['indices']).reshape(-1,3)
  c=P[I].mean(1)
  m=(c[:,0]>2.55)&(c[:,2]>3.0)&(c[:,2]<4.0)&(c[:,1]>3.15)&(c[:,1]<4.7)
  big=[]
  for t in np.where(m)[0]:
    tri=P[I[t]]; d,ix=T.query(tri); names={parts[own[j]]['name'] for j in ix}
    ext=tri.max(0)-tri.min(0)
    if 'cab_int' in str(names) and not 'door' in str(names): continue
    big.append((t,sorted(names),tri.min(0).round(2),tri.max(0).round(2)))
  if big:
    print('PRIM',pi,js['materials'][pr['material']]['name'],len(big))
    for x in big[:40]: print('  ',x)
