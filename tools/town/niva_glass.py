# Нива: окна в исходной модели нарисованы в общей текстуре. Куски геометрии цвета стекла выносятся в отдельный материал Glass. python3 -I niva_glass.py вход.glb выход.glb
import json,struct,sys,os,numpy as np
sys.path.insert(0,'/tmp/claude-0/s/858335381994/scratchpad/cv_site')
import cv2
D={5126:np.float32,5123:np.uint16,5125:np.uint32}
d=open(sys.argv[1],'rb').read(); n=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+n]); b=bytearray(d[28+n:])
def acc(i):
    a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); c={'VEC3':3,'VEC2':2,'SCALAR':1,'VEC4':4}[a['type']]; return np.frombuffer(bytes(b),D[a['componentType']],a['count']*c,o).reshape(-1,c)
im=j['images'][j['textures'][j['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]; v=j['bufferViews'][im['bufferView']]; I=cv2.imdecode(np.frombuffer(bytes(b),np.uint8,v['byteLength'],v.get('byteOffset',0)),1)
p=j['meshes'][0]['primitives'][0]; P=acc(p['attributes']['POSITION']); U=acc(p['attributes']['TEXCOORD_0']); X=acc(p['indices']).reshape(-1,3).astype(int)
key={}; w=np.array([key.setdefault(tuple(q),len(key)) for q in np.round(P,4)]); par=list(range(len(key)))
def f(a):
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
for t in X:
    a=f(w[t[0]])
    for i in t[1:]: par[f(w[i])]=f(a)
g=np.array([f(w[t[0]]) for t in X]); H,W=I.shape[:2]; m=np.zeros(len(X),bool)
for q in np.unique(g):
    s=g==q; T=X[s]; A=np.linalg.norm(np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]),axis=1).sum()/2; y=P[T].mean()
    uv=U[T].mean(1)%1; col=I[(uv[:,1]*H).astype(int).clip(0,H-1),(uv[:,0]*W).astype(int).clip(0,W-1)].mean(0)
    if A>0.1 and P[T][:,:,1].mean()>1.2 and abs(col-110).max()<4: m|=s
print('стекло: граней',int(m.sum()),'из',len(X))
def add(x):
    while len(b)%4: b.append(0)
    o=len(b); q=x.astype(np.uint32).tobytes(); b.extend(q); j['bufferViews'].append({'buffer':0,'byteOffset':o,'byteLength':len(q),'target':34963}); j['accessors'].append({'bufferView':len(j['bufferViews'])-1,'componentType':5125,'count':x.size,'type':'SCALAR'}); return len(j['accessors'])-1
j['materials'].append({'name':'Glass','doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':[.05,.05,.05,1],'metallicFactor':0,'roughnessFactor':.05}})
q=dict(p); q['indices']=add(X[m]); q['material']=len(j['materials'])-1; p['indices']=add(X[~m]); j['meshes'][0]['primitives'].append(q)
while len(b)%4: b.append(0)
j['buffers'][0]['byteLength']=len(b); t=json.dumps(j,separators=(',',':')).encode(); t+=b' '*(-len(t)%4)
open(sys.argv[2],'wb').write(struct.pack('<III',0x46546C67,2,28+len(t)+len(b))+struct.pack('<II',len(t),0x4E4F534A)+t+struct.pack('<II',len(b),0x004E4942)+bytes(b))
