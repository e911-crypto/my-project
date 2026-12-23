"""Свести в осях двигателя: emix.py <out> <файл>[:h[sgn,i]] … — ':h1,0' = файл в осях головки (ставится матрицей головки); каждый файл — своя коллекция по имени файла."""
import bpy,sys,os
import hd785_head as HH
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
for a in sys.argv[2:]:
    f,_,h=a.partition(":h"); n=os.path.basename(f)[:-6]; c=bpy.data.collections.new(n); sc.collection.children.link(c)
    with bpy.data.libraries.load(f) as (s,d): d.objects=list(s.objects)
    M=HH.head_matrix(*(int(q) for q in h.split(","))) if h else None
    for o in d.objects:
        if o is None or o.type!="MESH": continue
        c.objects.link(o)
    bpy.context.view_layer.update()
    if M:
        for o in c.objects: o.matrix_world=M@o.matrix_world
    print(n,len(c.objects))
bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1])
