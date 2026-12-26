import bpy, sys, numpy as np
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sys.argv[1]); B=list(map(float,sys.argv[2].split(",")))
D={}
for o in bpy.context.scene.objects:
    if o.type!="MESH": continue
    P=np.array([o.matrix_world@Vector(c) for c in o.bound_box]); q=P.mean(0)
    if not all(B[i]<=q[i]<=B[i+3] for i in range(3)): continue
    m=o.data.materials[0].name if o.data.materials else "-"; D.setdefault(m,[]).append((o.name,len(o.data.polygons),P.min(0).round(0).tolist(),P.max(0).round(0).tolist()))
for m,l in sorted(D.items(),key=lambda q:-sum(x[1] for x in q[1])):
    mt=bpy.data.materials[m]; b=mt.node_tree.nodes.get("Principled BSDF"); print("##",m,len(l),sum(x[1] for x in l),[round(v,3) for v in b.inputs["Base Color"].default_value] if b else "", [n.image.name for n in mt.node_tree.nodes if n.type=="TEX_IMAGE"])
    for x in sorted(l,key=lambda x:-x[1])[:5]: print("   ",*x)
