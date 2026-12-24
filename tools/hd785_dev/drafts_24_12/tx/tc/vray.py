import bpy,os,numpy as np
from mathutils import Vector as V
R=os.environ["R"]; bpy.ops.wm.read_factory_settings(use_empty=True)
for f in ("tx/tc/valve.blend","tx/ctrl/c3.blend"):
    with bpy.data.libraries.load(R+"/"+f) as (a,d): d.objects=list(a.objects)
    for o in d.objects:
        if o and o.type=="MESH": bpy.context.scene.collection.objects.link(o); o["src"]=f
bpy.context.view_layer.update(); val=[o for o in bpy.data.objects if o.get("src","").startswith("tx/tc")]
def bb(o): 
    P=np.array([o.matrix_world@v.co for v in o.data.vertices])*1e3; return P.min(0),P.max(0)
B={o.name:bb(o) for o in val}
big=sorted(val,key=lambda o:-np.prod(B[o.name][1]-B[o.name][0]))[:5]
for o in big: print(o.name[:60],"u,−w,v",B[o.name][0].round(1),B[o.name][1].round(1))
print("винты клапана сверху:"); 
for o in bpy.data.objects:
    if "6144-11-5630" in o.name or "01010-81055" in o.name: l,h=bb(o); print("  ",o.name[:46],"u %.1f w %.1f v %.1f…%.1f"%((l[0]+h[0])/2,-(l[1]+h[1])/2,l[2],h[2]))
def top(u,w):
    r=[]
    for o in val:
        i=o.matrix_world.inverted(); ok,p,n,_=o.ray_cast(i@V((u/1e3,-w/1e3,.6)),(i.to_3x3()@V((0,0,-1))).normalized())
        if ok: q=o.matrix_world@p; r.append((q.z*1e3,o.name[:44],round((o.matrix_world.to_3x3()@n).z,2)))
    return max(r) if r else None
for u,w in ((-122,-112.5),(-225,-114.5),(-137.3,-158.9),(-235.7,-158.9)): print((u,w),top(u,w))
print("карта верха (v) по w −60…−170, u −90…−260"); 
for w in range(-60,-171,-10): print(w,[round(t[0]) if (t:=top(u,w)) else 0 for u in range(-90,-261,-10)])
