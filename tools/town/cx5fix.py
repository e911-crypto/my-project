import json,struct,numpy as np,os
f='assets/models/cars/cx5.glb'; b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); B=bytearray(b[28+n:]); mi=[i for i,m in enumerate(j['materials']) if m['name']=='Wheels'][0]
def acc(i):
    a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; dt={5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]; k={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]; return np.frombuffer(bytes(B),dt,a['count']*k,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
def add(x):
    while len(B)%4: B.append(0)
    j['bufferViews'].append({'buffer':0,'byteOffset':len(B),'byteLength':x.nbytes,'target':34963}); B.extend(x.tobytes()); j['accessors'].append({'bufferView':len(j['bufferViews'])-1,'componentType':5125,'count':x.size,'type':'SCALAR'}); return len(j['accessors'])-1
j['materials'].append({'name':'Tyre','pbrMetallicRoughness':{'baseColorFactor':[0.022,0.022,0.022,1],'metallicFactor':0,'roughnessFactor':0.88}}); tm=len(j['materials'])-1
j['materials'][mi]['pbrMetallicRoughness']={'baseColorFactor':[0.42,0.42,0.43,1],'metallicFactor':0.85,'roughnessFactor':0.32}
for m in j['meshes']:
    for p in list(m['primitives']):
        if p['material']!=mi: continue
        v=acc(p['attributes']['POSITION']); x=acc(p['indices']).reshape(-1,3).astype('<u4'); c=v[x].mean(1); ty=np.zeros(len(x),bool)
        for sx in (-1,1):
            for z in ((c[:,2]<-.9)&(c[:,2]>-1.9),(c[:,2]>.9)&(c[:,2]<1.9)):
                k=z&(c[:,0]*sx>.55)&(c[:,1]<.75); q=v[x[k]].reshape(-1,3); ce=(q.min(0)+q.max(0))/2; R=(q[:,1].max()-q[:,1].min())/2; r=np.hypot(v[x][...,1]-ce[1],v[x][...,2]-ce[2]).min(1); ty|=k&(r>R*9.0); print(sx,'центр',ce.round(3),'R',R.round(3),'длина',(np.ptp(q[:,2])/2).round(3),k.sum(),(k&(r>R*9.0)).sum())
        p['indices']=add(x[~ty].reshape(-1)); pass
while len(B)%4: B.append(0)
j['buffers'][0]['byteLength']=len(B); js=json.dumps(j,separators=(',',':')).encode(); js+=b' '*(-len(js)%4); o=f+'.tmp'; open(o,'wb').write(struct.pack('<III',0x46546C67,2,28+len(js)+len(B))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(B),0x004E4942)+bytes(B)); os.replace(o,f)
