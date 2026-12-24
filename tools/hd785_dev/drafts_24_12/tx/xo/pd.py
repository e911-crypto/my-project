import bpy,os,numpy as np
R=os.environ["R"]
with bpy.data.libraries.load(R+"/show/show_v16.blend") as (a,b): b.collections=[c for c in a.collections if c in ("cooling","cowl","front_support")]
for c in b.collections: bpy.context.scene.collection.children.link(c)
bpy.context.view_layer.update(); n=0
for o in bpy.context.scene.objects:
    if o.type!="MESH" or not len(o.data.vertices): continue
    P=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get("co",P); P=P.reshape(-1,3); M=np.array(o.matrix_world); P=P@M[:3,:3].T+M[:3,3]; P=np.c_[P[:,0],P[:,2],-P[:,1]]
    l,h=P.min(0),P.max(0)
    if h[0]>0.84 and l[0]<1.10 and h[1]>1.33 and l[1]<1.42 and h[2]>4.40 and l[2]<4.96:
        n+=1; print("%-46s x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f"%(o.name[:46],l[0],h[0],l[1],h[1],l[2],h[2]))
print(n)
