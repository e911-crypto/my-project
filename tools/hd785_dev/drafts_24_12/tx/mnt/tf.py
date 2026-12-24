# tf.py — ГТР + КПП + навеска (unit4, inner, c4, tc2) и опоры в осях машины вместе с рамой b12 и двигателем (ef.blend) -> tf.blend
import bpy, os, numpy as np, hd785_tx_mount as MN
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/mnt/ef.blend"); T=MN.to_machine()
def box(c):
    P=[]
    for o in c.objects:
        n=len(o.data.vertices); v=np.empty(n*3,np.float32); o.data.vertices.foreach_get("co",v); M=np.array(o.matrix_world); P.append(v.reshape(-1,3)@M[:3,:3].T+M[:3,3])
    P=np.concatenate([np.stack([p.min(0),p.max(0)]) for p in P if len(p)]); return P.min(0).round(3),P.max(0).round(3)
def app(f,name,mv):
    with bpy.data.libraries.load(f,link=False) as (a,b): b.objects=list(a.objects)
    c=bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    for o in b.objects:
        if o and o.type=="MESH": c.objects.link(o)
    bpy.context.view_layer.update(); print(name,len(c.objects),"как в файле",*box(c),flush=True)
    if mv:
        for o in c.objects: o.matrix_world=T@o.matrix_world
        bpy.context.view_layer.update(); print("   в машине",*box(c),flush=True)
app(R+"/tx/mnt/mt.blend","u_mount",False)
for n,f in (("u_tx","/tx/case/unit4.blend"),("u_inner","/tx/inner/inner.blend"),("u_ctrl","/tx/ctrl/c4.blend"),("u_tc","/tx/tc/tc2.blend")): app(R+f,n,True)
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/mnt/tf.blend",compress=True)
