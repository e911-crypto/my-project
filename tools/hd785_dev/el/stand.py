import sys, os, time; os.environ["NORENDER"]="1"; sys.path.insert(0,(__import__("os").path.abspath(__file__+"/../../../..")+"/tools/blender"))
import bpy, bmesh, importlib; import mlib; M=mlib.std_mats(); import hd785_ext_lib as _X; _X.mats(M)
for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
C=bpy.data.collections.new(__import__("os").environ.get("COLL","cab")); bpy.context.scene.collection.children.link(C); t=time.time()
for spec in sys.argv[2].split(","):
    m,f=spec.split(":"); getattr(importlib.import_module(m),f)(C,M); print(spec,len(C.objects),"%.0f c"%(time.time()-t),flush=True)
for o in C.objects:
    b=bmesh.new(); b.from_mesh(o.data); bd=sum(e.is_boundary for e in b.edges); nm=sum(not e.is_manifold for e in b.edges); b.free()
    if bd or nm: print("OPEN",o.name,bd,nm)
print("MASS %.0f"%sum(o.get("mass",0) for o in C.objects),"VERTS",sum(len(o.data.vertices) for o in C.objects))
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1])
