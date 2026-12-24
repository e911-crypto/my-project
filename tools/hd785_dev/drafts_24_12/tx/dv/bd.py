import bpy,os,time; import numpy as np, bmesh
import mlib; M=mlib.std_mats(); import hd785_hyd_demand as D
t=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True) if False else None
c=bpy.data.collections.new("hyd_demand"); bpy.context.scene.collection.children.link(c); o=D.build(c,M); bpy.context.view_layer.update()
bad=0
for x in o:
    b=bmesh.new(); b.from_mesh(x.data); e=sum(not q.is_manifold for q in b.edges); V=len(b.verts)-len(b.edges)+len(b.faces); b.free(); bad+=e>0
    if e: print("ОТКРЫТО",x.name,e)
    if x.name.split("@")[0][7:] in ("body1","cover3","spool2","block31","orifice28","orifice1","plug12","relief1","sflange25_0","plate15_0"): print("%-60s хи %d масса %.3f"%(x.name[:60],V,x["mass"]))
P=np.concatenate([np.array([x.matrix_world@v.co for v in x.data.vertices]) for x in o]); print("объектов",len(o),"основных",D.count_main(o),"каталог",D.CATALOG_QTY,"с дефектом",bad,"масса %.1f"%sum(x["mass"] for x in o),"габарит",P.min(0).round(3),P.max(0).round(3),"%.0f с"%(time.time()-t))
bpy.context.preferences.filepaths.save_version=0; bpy.ops.wm.save_as_mainfile(filepath=os.environ["R"]+"/tx/dv/dv.blend",compress=True)
