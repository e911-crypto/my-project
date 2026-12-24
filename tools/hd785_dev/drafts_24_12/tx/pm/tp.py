# насосы в сцену tf.blend (рама, двигатель, агрегат, опоры)
import bpy, os
R=os.environ["R"]; bpy.ops.wm.open_mainfile(filepath=R+"/tx/mnt/tf.blend")
for k in ("sh","bc","tc"):
    with bpy.data.libraries.load(R+"/tx/pm/pm_%s.blend"%k) as (a,b): b.objects=list(a.objects)
    c=bpy.data.collections.new("p_"+k); bpy.context.scene.collection.children.link(c); [c.objects.link(o) for o in b.objects if o and o.type=="MESH"]; print(k,len(c.objects))
bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/mnt/tf.blend",compress=True)
