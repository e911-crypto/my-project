# Глубина кузова в точке под задний номер и есть ли у машины свои дворники. python3 -I probe.py <папка>
import json,struct,sys,os,re,numpy as np
src=open(sys.argv[1]+'/../../../scripts/world/car_look.gd').read(); WS={k:list(map(float,v.split(','))) for k,v in re.findall(r'"(\w+)": \[([-\d., ]+)\]',src[src.index('const WS'):src.index('static func wsglass')])}
for k in WS:
    d=open('%s/%s.glb'%(sys.argv[1],k),'rb').read(); n=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+n]); B0=28+n; V=[]
    for m in j['meshes']:
        for p in m['primitives']:
            a=j['accessors'][p['attributes']['POSITION']]; v=j['bufferViews'][a['bufferView']]; o=B0+v.get('byteOffset',0)+a.get('byteOffset',0); st=v.get('byteStride',0) or 12; r=np.lib.stride_tricks.as_strided(np.frombuffer(d,np.uint8,a['count']*st-(st-12),o),(a['count'],12),(st,1)).copy().view(np.float32); V.append((j['materials'][p['material']]['name'],r))
    w=WS[k]; up=np.array([0,w[2],w[3]]); nr=np.array([0,-w[3],w[2]]); o=np.array([0,w[0],w[1]]); R=[]
    for nm,r in V:
        q=r-o; s=q@up; h=q@nr; c=((np.abs(r[:,0])<w[4]*.8)&(s>.02)&(s<.25)&(h>-.02)&(h<.09)).sum()
        if c>8: R.append((nm,int(c)))
    print(k,'у низа лобового:',R[:7])
    if k=='duster':
        A=np.concatenate([r for nm,r in V if nm in('varnish','black_plastic')]); 
        for y in (.80,.85,.90,.93,.96,1.0): c=A[(np.abs(A[:,0])<.35)&(np.abs(A[:,1]-y)<.03)&(A[:,2]<-1.5)]; print('   y',y,'z',np.round(np.sort(c[:,2])[:4],3) if len(c) else None,'x',np.round([c[:,0].min(),c[:,0].max()],2) if len(c) else None)
