import sys, time, bpy, bmesh
sys.path.insert(0, '/home/user/my-project/tools/blender')
import mlib as ML, hd785_transmission as HT
t=time.time()
ML.reset(); M=ML.std_mats(); coll=ML.collection("transmission")
HT.build_transmission(coll, M)
print("BUILD s", round(time.time()-t,1))
obs=[o for o in coll.objects if o.type=='MESH']
print("N", len(obs))
bad=[]
for o in obs:
    bm=bmesh.new(); bm.from_mesh(o.data)
    nm=sum(1 for e in bm.edges if not e.is_manifold); bd=sum(1 for e in bm.edges if e.is_boundary)
    V,E,F=len(bm.verts),len(bm.edges),len(bm.faces)
    bm.free()
    if nm or bd: bad.append((o.name,nm,bd))
print("BAD", len(bad)); [print("  ",b) for b in bad[:40]]
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
