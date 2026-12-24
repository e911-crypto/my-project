# облицовка: щит с лапами, болты 15, прокладки 16 → cw.blend; пьедесталы с болтами основания → ped.blend; площадки рамы отдельно → pads.blend
import bpy,os,bmesh,mlib
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
import hd785_cowl as C, hd785_ext_lib as X, hd785_radiator as RD, hd785_frame_v3 as F
R=os.environ["R"]; sc=bpy.context.scene
def rep(o):
    b=bmesh.new(); b.from_mesh(o.data); n=sum(not e.is_manifold for e in b.edges); v=b.calc_volume(signed=True)*1e6; b.free()
    P=[o.matrix_world@q.co for q in o.data.vertices]; r=lambda f:(round(min(map(f,P)),4),round(max(map(f,P)),4))
    print("%-46s x %s y %s z %s незамкн %d объём %.1f см³"%(o.name[:46],r(lambda p:p.x),r(lambda p:p.z),r(lambda p:-p.y),n,v))
def save(c,name):
    for q in list(sc.collection.children):
        if q!=c: sc.collection.children.unlink(q)
    bpy.data.libraries.write(R+"/tx/fx/"+name,{c},compress=True) if False else None
M=dict(X.mats(mlib.std_mats())); M["ext_yellow"]=M["yellow"]
cw=bpy.data.collections.new("cowl"); sc.collection.children.link(cw); C.build_cowl(cw,M)
pc=bpy.data.collections.new("cooling"); sc.collection.children.link(pc); M2=dict(M)
RD.build_radiator(pc,M2,chargeair=False)
KEEP=lambda n: n.startswith("pedestal@") or "@C0110-019004" in n or "01010-81645@C0110-019011" in n or "01643-31645@C0110-019011" in n
bpy.data.batch_remove([o for o in list(pc.objects) if not KEEP(o.name)])
fr=bpy.data.collections.new("pads"); sc.collection.children.link(fr); bm=bmesh.new(); F.pedestals(bm,1); F.pedestals(bm,-1); E=F._exterior(); me=bpy.data.meshes.new("pads"); bm.to_mesh(me); o=bpy.data.objects.new("pads",me); fr.objects.link(o)
bm=bmesh.new(); F.bumper(bm); me=bpy.data.meshes.new("bump"); bm.to_mesh(me); o=bpy.data.objects.new("bumper_probe",me); fr.objects.link(o)
bpy.context.view_layer.update()
for c in (cw,pc,fr):
    print(c.name,len(c.objects))
    for o in sorted(c.objects,key=lambda o:o.name):
        if not o.name.startswith("shim") or o.name.endswith(".001"): rep(o)
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/fx/cwp.blend",compress=True)
for c in (fr,):
    for o in list(c.objects): bpy.data.objects.remove(o)
    bpy.data.collections.remove(c)
for o in list(bpy.data.objects):
    if o.name.startswith("tmp"): bpy.data.objects.remove(o)
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/fx/cw.blend",compress=True); print("записано",{c.name:len(c.objects) for c in bpy.data.collections})
