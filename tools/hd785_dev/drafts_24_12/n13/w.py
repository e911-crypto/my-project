import bpy,os,bmesh,math,sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.environ["R"]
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
for f in sys.argv[1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(f) as (a,d): d.objects=[n for n in a.objects if n.startswith("fwh_housing")]
    o=d.objects[0]; bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
    b=bmesh.new(); b.from_mesh(o.data); b.transform(o.matrix_world); t=BVHTree.FromBMesh(b); chi=len(b.verts)-len(b.edges)+len(b.faces)
    print(f[-26:],"верш",len(b.verts),"эйлер",chi,"дм3 %.2f"%(b.calc_volume()*1e3))
    for (cy,cz) in ((0.076,0.300),(-0.109,0.290)):
        print("  окно",cy,cz,"".join("#" if ins(t,Vector((x*1e-3,-cz,cy))) else "." for x in range(600,740,4)), "край", [sum(ins(t,Vector((0.645,-cz+r*math.cos(a),cy+r*math.sin(a)))) for a in [k*math.pi/12 for k in range(24)]) for r in (.03,.045,.05,.055,.06)])
    b.free()
