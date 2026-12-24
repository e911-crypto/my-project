import bpy, os, sys
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/case/unit4.blend")
for nm,f in (("inner","/tx/inner/inner.blend"),("ctrl","/tx/ctrl/c3.blend")):
    c=bpy.data.collections.new(nm); bpy.context.scene.collection.children.link(c)
    with bpy.data.libraries.load(R+f) as (s,d): d.objects=list(s.objects)
    for o in d.objects:
        if o and o.type=="MESH": c.objects.link(o)
bpy.context.view_layer.update(); print("деталей",sum(o.type=="MESH" for o in bpy.data.objects)); bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/case/all4.blend")
