import bpy,os
from collections import Counter
R=os.environ["R"]
for out,cols in (("cro",["hyd_crossover"]),("ste",["steer_tubes","cross"])):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(R+"/tx/xo/xo3.blend") as (a,b): b.collections=cols
    for c in b.collections: bpy.context.scene.collection.children.link(c)
    print("УЗЕЛ",out,len(bpy.data.objects),dict(Counter((o.name.split("@")+["",""])[2].split(".")[0][:40] for o in bpy.data.objects)))
    bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/xo/"+out+".blend",compress=True)
