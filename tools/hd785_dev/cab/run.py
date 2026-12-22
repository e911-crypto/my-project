import os as _os, sys as _sys
_H = _os.path.dirname(_os.path.abspath(__file__)); _R = _os.path.normpath(_os.path.join(_H, "..", "..", "..")); _sys.path[:0] = [_os.path.join(_R, "tools", "blender"), _H]      # корень проекта — от места файла
import faulthandler; faulthandler.dump_traceback_later(400,exit=True)
import sys, os, time; os.environ["NORENDER"]="1"; pass
import bpy, bmesh, importlib, collections
for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
C=bpy.data.collections.new("cab_int"); bpy.context.scene.collection.children.link(C); t=time.time(); M={}
import mlib; M=mlib.std_mats()
for spec in sys.argv[2].split(","):
    m,f=spec.split(":"); n=len(C.objects); getattr(importlib.import_module(m),f)(C,M); print(spec,len(C.objects)-n,"%.0f c"%(time.time()-t),flush=True)
bad=0; vt=collections.Counter()
seen=set()
for o in C.objects:
    vt[o.name.split("@")[0].split(".")[0]]+=len(o.data.vertices)
    if o.data.name in seen: continue
    seen.add(o.data.name)
    b=bmesh.new(); b.from_mesh(o.data); bd=sum(e.is_boundary for e in b.edges); nm=sum(not e.is_manifold for e in b.edges); b.free()
    if bd or nm: bad+=1; print("OPEN",o.name,bd,nm) if bad<40 else None
print("деталей",len(C.objects),"OPEN",bad,"вершин",sum(vt.values()),"узлов",sum(1 for o in C.objects if o.get("joint"))); print(vt.most_common(14))
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1])
