import sys,os; sys.argv=['x','x','x','1']; sys.path.insert(0,os.environ['S']+'/ph')
import bpy,numpy as np
src=open(os.environ['S']+'/ph/treelod.py').read(); exec(src[:src.index("L = [p for p")].replace("P = load(n); ","")); 
M={}
SPEC={'shrub_01':(6000,1500),'shrub_02':(4200,1000),'shrub_04':(4200,1000),'flower_gazania':(900,220),'flower_ursinia':(1400,300),'periwinkle_plant':(1600,350),'dandelion_01':(420,90),'nettle_plant':(1500,350),'weed_plant_02':(700,160),'grass_bermuda_01':(400,60)}
for n,(a,b) in SPEC.items():
    P=load(n)
    for i,p in enumerate(P):
        v=p['v'].copy(); c=(v.min(0)+v.max(0))/2; h=v[:,1].max()-v[:,1].min(); low=v[v[:,1]<v[:,1].min()+max(.03,h*.06)]; v[:,0]-=low[:,0].mean(); v[:,2]-=low[:,2].mean()
        if n!='grass_bermuda_01': v[:,1]-=v[:,1].min()
        for l,t in enumerate((a,b)):
            q=dec(v,p['n'],p['uv'],p['f'],min(1,t/len(p['f']))); nn=q[1]/np.maximum(np.linalg.norm(q[1],axis=1,keepdims=True),1e-6); nn=nn*.6+np.array([0,.7,0]); nn/=np.linalg.norm(nn,axis=1,keepdims=True)
            hh=np.clip(q[0][:,1]/max(h,1e-3),0,1); cc=comps(q[3],len(q[0])); rn=rng.random(cc.max()+1)[cc]; col=np.column_stack([rn,hh**1.5,.45+.55*hh,np.ones(len(hh))])*255; M[f'{n}_{i}_l{l}']=[('p',q[0],nn,q[2],col.round(),q[3])]
        print(n,i,'габарит',(v.max(0)-v.min(0)).round(2),len(p['f']))
glbw.write(O+'plants.glb',M); print(os.path.getsize(O+'plants.glb')//1024,'КБ')
