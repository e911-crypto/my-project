import bpy,os,math,numpy as np, hd785_turbo_cast as TC
R=os.environ["R"]
with bpy.data.libraries.load(R+"/n8/u/exh.blend") as (s,d): d.objects=[n for n in s.objects if n.startswith("turbo_housing_turbine")]
for o in d.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update(); A=np.radians(TC.O_HOLES)
for o in d.objects:
    W=np.array([(o.matrix_world@v.co)[:] for v in o.data.vertices])*1e3; P=np.stack([W[:,0],W[:,2],-W[:,1]],1); s=1 if P[:,2].mean()>0 else -1
    c=np.array([796.5,139.6]) if s>0 else np.array([805.5,-158.7]); xo=TC.T_OUT-22
    Q=P[(P[:,0]>xo-9)&(P[:,0]<xo+.5)][:,1:]-c; print(s,"торец",xo,"точек",len(Q), "ось z,y: центр по кругу 59.5:", )
    best=(-1,)
    for m in (1,-1):
        for f in np.radians(np.arange(0,360,.5)):
            C=TC.RBC_O*np.stack([np.sin(m*A+f),np.cos(m*A+f)],1); dd=np.hypot(Q[:,None,0]-C[None,:,0],Q[:,None,1]-C[None,:,1]).min(1); sc=int((np.abs(dd-TC.R_TAP_O)<.35).sum())-3*int((dd<3.6).sum())
            if sc>best[0]: best=(sc,m,math.degrees(f))
    print("   счёт, зеркало, поворот:",best,"углы от +z к +y:",[round((best[1]*a+best[2])%360,1) for a in TC.O_HOLES])
