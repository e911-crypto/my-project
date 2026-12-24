import bpy, sys, os, time, numpy as np, hd785_sdf as SD, hd785_tx_case as C, mlib
R=os.environ["R"]; bpy.ops.wm.read_factory_settings(use_empty=True); M=mlib.std_mats(); T=[float(x) for x in sys.argv[1].split(",")]
B=np.array([[430,-352,60],[565,-200,436]],float)
f=lambda P: np.maximum(C.case_field(P), np.maximum(B[0]-P,P-B[1]).max(1))
for q in T:
    s=time.time(); r=SD.cast_np(f,B[0]/1e3-.004,B[1]/1e3+.004,.0025,tooth=q); X,F=r[0],r[1]; P=X*1e3
    c=P[F].mean(1); g=SD._unit(SD.field_grad(f,c)); vn=SD._unit(SD.field_grad(f,P.astype(float))); ni=SD._unit(vn[F].sum(1)); A=P[F]; ar=np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1)/2; e=np.degrees(np.arccos(np.clip((g*ni).sum(1),-1,1))); k=((c>B[0]+4)&(c<B[1]-4)).all(1)
    print("зуб",q,"граней",len(F),"площадь >1° %.1f >2° %.1f >5° %.1f %%"%tuple(100*ar[k&(e>z)].sum()/ar[k].sum() for z in (1,2,5)),"%.0f с"%(time.time()-s),flush=True)
    co=bpy.data.collections.new("p%g"%q); bpy.context.scene.collection.children.link(co); me=bpy.data.meshes.new("tx_case@0@0"); V=np.stack([X[:,0],-X[:,2],X[:,1]],1); me.from_pydata(V.tolist(),[],F.tolist()); me.shade_smooth(); me.normals_split_custom_set_from_vertices(np.stack([vn[:,0],-vn[:,2],vn[:,1]],1).tolist()); o=bpy.data.objects.new("tx_case@0@0",me); co.objects.link(o); o.data.materials.append(M["steel"])
    bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/case/pat_%g.blend"%q); bpy.data.objects.remove(o)
