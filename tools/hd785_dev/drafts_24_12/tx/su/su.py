import bpy, bmesh, sys, time, os
import mlib, hd785_hyd_suction as H
t=time.time(); M=mlib.std_mats(); K=bpy.data.collections.new("hyd_suction"); bpy.context.scene.collection.children.link(K)
o=H.build(K,M); o.append(H.build_tank_pad(K,M))
for x in o: x["coll"]="hyd_suction"; x["hide"]=False
print("объектов",len(o),"основных",H.count_main(o),"каталог",H.CATALOG_QTY,"масса %.1f"%sum(x.get("mass",0) for x in o))
bad=0
for x in o:
    b=bmesh.new(); b.from_mesh(x.data); e=sum(1 for q in b.edges if not q.is_manifold); V,E,F=len(b.verts),len(b.edges),len(b.faces); vol=b.calc_volume(signed=True)*1e6; b.free()
    if e or vol<=0: bad+=1; print("BAD",x.name,e,vol)
    if any(k in x.name for k in ("tube81","bracket7","coupling13","tankpad","clip8")): print("%-44s V-E+F %d  %.1f см3 %.2f кг"%(x.name[:44],V-E+F,vol,x["mass"]))
print("плохих",bad,"%.0f с"%(time.time()-t))
bpy.data.libraries.write(sys.argv[-1],{K},compress=True)
