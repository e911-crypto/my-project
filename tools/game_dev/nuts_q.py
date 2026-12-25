import sys,glob,numpy as np; sys.path.insert(0,'@S@/m48'); from glbread import G
V='@S@/m48/game/assets/models/hd785/v2/'
for f in sorted(glob.glob(V+'*.glb')):
    if '_L1' in f or '_L2' in f or 'wheel' in f: continue
    g=G(f); nm=f.split('/')[-1]; tr=[n.get('translation') for n in g.J['nodes']]
    for p in g.J['meshes'][0]['primitives']:
        P=g.acc(p['attributes']['POSITION']).astype('f8'); 
        for lab,(y,z) in {'авто':(1.345,2.85),'зад':(1.345,-2.10),'нуль':(0,0)}.items():
            r=np.hypot(P[:,1]-y,P[:,2]-z); 
            for sd in (1,-1):
                q=P[(abs(r-0.512)<.03)&(P[:,0]*sd>0.05)]
                if len(q)>1500: h=np.histogram(q[:,0]*sd,bins=np.arange(0,2.7,.05)); k=h[0]>300; print(nm,g.J['materials'][p['material']]['name'],lab,sd,len(q),dict(zip(h[1][:-1][k].round(2).tolist(),h[0][k].tolist())),tr[:2])
