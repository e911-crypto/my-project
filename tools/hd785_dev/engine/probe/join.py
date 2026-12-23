import bpy,sys,os
import hd785_engine_pose as EP
U=os.environ["R"]+"/n8/u/"; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; Mi=EP.matrix().inverted()
sys.path.insert(0,"tools/hd785_dev/engine"); import eng_units as EU
for n in sys.argv[2:]:
    c=bpy.data.collections.new(n); sc.collection.children.link(c)
    with bpy.data.libraries.load(U+n+".blend") as (s,d): d.objects=list(s.objects)
    for o in d.objects:
        if o is not None and o.type=="MESH": c.objects.link(o)
    bpy.context.view_layer.update()
    if EU.UNITS.get(n,(0,"e"))[1]=="m":
        for o in c.objects: o.matrix_world=Mi@o.matrix_world
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1])
