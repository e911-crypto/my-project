"""Оболочка для проверок: hd785_cab_shell.build → shell.blend, проверка сеток."""
import os as _os, sys as _sys
_H = _os.path.dirname(_os.path.abspath(__file__)); _R = _os.path.normpath(_os.path.join(_H, "..", "..", "..")); _sys.path[:0] = [_os.path.join(_R, "tools", "blender"), _H]      # корень проекта — от места файла
import sys, os; os.environ["NORENDER"]="1"; pass
import bpy, bmesh, mlib, hd785_cab_shell as S
for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
C=bpy.data.collections.new("cab"); bpy.context.scene.collection.children.link(C); S.build(C,mlib.std_mats()); bad=0
for o in C.objects:
    b=bmesh.new(); b.from_mesh(o.data); n=sum(not e.is_manifold for e in b.edges)
    if o.name.split("@")[0] in ("cab_body","cab_door"): print(o.name,"V %.4f"%abs(b.calc_volume()),"вершин",len(b.verts))
    if n: bad+=1; print("OPEN",o.name,n)
    b.free()
bpy.ops.wm.save_as_mainfile(filepath="shell.blend"); print("деталей",len(C.objects),"OPEN",bad)
