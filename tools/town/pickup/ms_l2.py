import bpy, sys, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
for f in ("l2_body","l2_in"): bpy.ops.import_scene.gltf(filepath=f"out/{f}.glb")
def box(o,mat=None):
    me=o.data; v=np.empty(len(me.vertices)*3); me.vertices.foreach_get("co",v); v=v.reshape(-1,3); v=np.c_[v[:,0],v[:,2],-v[:,1]]
    if mat:
        idx=[i for i,m in enumerate(me.materials) if m.name.split(".")[0]==mat]; s=set()
        for p in me.polygons:
            if p.material_index in idx: s.update(p.vertices)
        if not s: return None
        v=v[list(s)]
    return "%s … %s" % (np.round(v.min(0),4).tolist(),np.round(v.max(0),4).tolist())
for o in sorted(bpy.data.objects,key=lambda o:o.name):
    if o.type!="MESH": continue
    if o.name.startswith(("door","hood","tailgate","glass_f","bumper","rbump_c","seat_l","trim_fl","fog_l")): print("#",o.name,box(o))
    for m in ("plate_f","plate_r","lcd","lcdk","dial","glass_bulb"):
        if any(q.name.split(".")[0]==m for q in o.data.materials): print("#   ",o.name,m,box(o,m))
