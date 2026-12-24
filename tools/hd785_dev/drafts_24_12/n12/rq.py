import bpy,os,sys,json,bmesh
R=os.environ["R"]; import eng_units as EU, hd785_eng_req as HR
bpy.ops.wm.open_mainfile(filepath=R+"/sim/st/eng_t.blend"); sc=bpy.context.scene; bpy.context.view_layer.update()
done_h=("cylinder_block","fwh_housing","gearcase","rear_support_bracket")
q=[x for x in json.load(open(R+"/n12/harness.req.json")) if not x["host"].startswith(done_h)]
done,bad=HR.apply(EU._All(sc),q); print("ГОТОВО",done,"из",len(q),"плохих",len(bad)); hs={x["host"] for x in q}
for o in bpy.data.objects:
    if o.type=="MESH" and any(o.name.startswith(h) for h in hs):
        b=bmesh.new(); b.from_mesh(o.data); e=sum(len(k.link_faces)!=2 for k in b.edges); b.free()
        if e: print("НЕЗАМКНУТО",o.name,e)
bpy.context.preferences.filepaths.save_version=0; bpy.ops.wm.save_as_mainfile(filepath=R+"/sim/st/eng_ab.blend"); print("записано",len(sc.objects))
