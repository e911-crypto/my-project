# join.py <out> [ctrl.blend] [tc.blend] — корпус unit4 + внутренности + наружное навесное + ГТР + опоры
import bpy, os, sys
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/case/unit4.blend")
for nm,f in (("inner","/tx/inner/inner.blend"),("ctrl","/tx/ctrl/"+sys.argv[2]),("tc","/tx/tc/"+sys.argv[3]),("mount","/tx/mnt/mt.blend")):
    c=bpy.data.collections.new(nm); bpy.context.scene.collection.children.link(c)
    with bpy.data.libraries.load(R+f) as (s,d): d.objects=list(s.objects)
    for o in d.objects:
        if o and o.type=="MESH": c.objects.link(o)
    if nm=="mount":                                # mt.blend — в осях машины, остальное — в осях агрегата
        import hd785_tx_mount as MN; bpy.context.view_layer.update(); TI=MN.to_machine().inverted()
        for o in c.objects: o.matrix_world=TI@o.matrix_world
    print(nm,len(c.objects))
bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1],compress=True)
