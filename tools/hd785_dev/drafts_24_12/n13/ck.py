import bpy,os,bmesh,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import hd785_housing as HHS, hd785_frontsupport as FS
R=os.environ["R"]; bpy.ops.wm.read_factory_settings(use_empty=True)
for u in ("housing","fsupport","waterpump"):
    with bpy.data.libraries.load(R+"/n13/%s.blend"%u) as (a,d): d.objects=[n for n in a.objects if n.startswith(("fwh_housing","rear_support_bracket","wp_bracket27"))]
    for o in d.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update(); T={}
for o in bpy.data.objects:
    b=bmesh.new(); b.from_mesh(o.data); b.transform(o.matrix_world); co=[v.co for v in b.verts]
    chi=len(b.verts)-len(b.edges)+len(b.faces); print(o.name[:44],"верш",len(co),"откр",sum(len(e.link_faces)!=2 for e in b.edges),"эйлер",chi,"дм3 %.2f"%(b.calc_volume()*1e3),[ (round(min(c[i] for c in co),4),round(max(c[i] for c in co),4)) for i in range(3)])
    T[o.name]=BVHTree.FromBMesh(b); b.free()
H=[t for n,t in T.items() if n.startswith("fwh")][0]
def ins(t,p):
    n=0
    for d in (Vector((.31,.52,.79)),Vector((-.71,.3,.63)),Vector((.2,-.9,.38))):
        k=0;q=p.copy();d=d.normalized()
        while True:
            h=t.ray_cast(q,d)
            if h[0] is None: break
            k+=1;q=h[0]+d*1e-6
        n+=k%2
    return n>=2
for s in (1,-1):   # модульная z=s*..., Blender Y=-z
    for x,y in HHS.MNT_B:
        r=[]
        for dz in (0.004,0.012,0.020,0.028,0.033):
            r.append(sum(ins(H,Vector((x+0.0125*math.cos(a),-s*(HHS.PAD_Z[1]-dz),y+0.0125*math.sin(a)))) for a in [k*math.pi/6 for k in range(12)]))
        w=sum(ins(H,Vector((x+0.0175*math.cos(a),-s*(HHS.PAD_Z[1]-0.001),y+0.0175*math.sin(a)))) for a in [k*math.pi/6 for k in range(12)])
        print("L.H." if s>0 else "R.H.",x,y,"металл вокруг резьбы по глубине",r,"площадка",w,"из 12")
B=[t for n,t in T.items() if n.startswith("wp_bracket27")][0]
for y,d in FS.NUT32:
    x=HHS.MNT_X-FS.E_G-0.004
    print("кронштейн 27, болт",y,d,{r:sum(ins(B,Vector((x,HHS.PAD_Z[1]+d+r*1e-3*math.cos(a),y+r*1e-3*math.sin(a)))) for a in [k*math.pi/8 for k in range(16)]) for r in (4,7,9,11,14)})
