import bpy, bmesh, hd785_tc_internals as I, hd785_eng_lib as EL
for z in (108,):
    bm=I.cover_bm(z); o=bpy.data.objects.new("pto_cover%d"%z,bpy.data.meshes.new("b")); bm.to_mesh(o.data); print("крышка",z,I.genus(o),"%.2f кг"%(EL.vol(bm)*7.2e-6),flush=True)
bpy.ops.wm.save_as_mainfile(filepath="cvs.blend",compress=True)
