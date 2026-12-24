# part.py <сцена> <выход> <коллекции,…> [regex лишних имён, убрать] — лёгкий файл из выбранных групп; имена без группы: фото-сценарий
import bpy,sys,re
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.preferences.filepaths.save_version=0
K=set(sys.argv[3].split(',')); rx=re.compile(sys.argv[4]) if len(sys.argv)>4 else None
bpy.data.batch_remove([o for o in bpy.data.objects if o.type=='MESH' and (not any(c.name in K for c in o.users_collection) or (rx and rx.search(o.name)))])
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2]); print('деталей',len(bpy.data.objects),'граней',sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'))
