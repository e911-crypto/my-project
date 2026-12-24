import bpy,os,json,bmesh
R=os.environ["R"]; import eng_units as EU, hd785_eng_req as HR
bpy.ops.wm.open_mainfile(filepath=R+"/sim/st/eng_t2.blend"); sc=bpy.context.scene; bpy.context.view_layer.update()
q=[x for x in json.load(open(R+"/n12/harness.req.json")) if x["host"].startswith("gearcase")]
done,bad=HR.apply(EU._All(sc),q); print("ГОТОВО",done,"из",len(q),"плохих",len(bad))
for o in bpy.data.objects:
    if o.type=="MESH" and o.name.startswith(("gearcase","fwh_housing")):
        b=bmesh.new(); b.from_mesh(o.data); e=sum(len(k.link_faces)!=2 for k in b.edges); print(o.name,"открытых",e,"объём дм3 %.2f"%(abs(b.calc_volume())*1e3)); b.free()
bpy.context.preferences.filepaths.save_version=0; bpy.ops.wm.save_as_mainfile(filepath=R+"/sim/st/eng_ac.blend"); print("записано",len(sc.objects))
