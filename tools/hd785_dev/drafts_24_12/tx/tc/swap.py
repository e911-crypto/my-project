"""swap.py — подставить свежие пробы корпусов в копию сборки №1 (проверка до второй сборки) → sw.blend"""
import bpy, os
bpy.ops.wm.open_mainfile(filepath="tc.blend"); c=bpy.data.collections["tc"]
for f,m in (("cp_rear","561-13-83111"),("cp_pto","561-13-71010")):
    if not os.path.exists(f+".blend") or os.path.getmtime(f+".blend")<os.path.getmtime("tc.blend"): print("нет свежего",f); continue
    with bpy.data.libraries.load(f+".blend") as (s,d): d.meshes=list(s.meshes)
    o=[o for o in c.objects if m in o.name][0]; me=max(d.meshes,key=lambda q:len(q.polygons)); old=o.data; 
    for k in old.materials: me.materials.append(k)
    o.data=me; print("замена",o.name,len(me.polygons))
bpy.ops.wm.save_as_mainfile(filepath="sw.blend")
