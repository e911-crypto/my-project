import bpy,os,time,re,collections
R=os.environ["R"]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
import mlib, hd785_stairway as W
M=mlib.std_mats(); t=time.time(); c=bpy.data.collections.new("stairway"); bpy.context.scene.collection.children.link(c)
W.build_with_pads(c,M); bpy.context.view_layer.update(); print("ИТОГ лестница",len(c.objects),"%.0f с"%(time.time()-t),dict(collections.Counter(k.name for o in bpy.data.objects for k in o.users_collection)))
new=collections.Counter(re.sub(r"\.\d{3}$","",o.name) for o in bpy.data.objects)
bpy.ops.wm.save_as_mainfile(filepath=R+"/tx/fx/st.blend",compress=True)
gd=collections.Counter(); rs=collections.Counter()
for f,q in (("gd",gd),("rs",rs)):
    with bpy.data.libraries.load(R+"/tx/fx/%s.blend"%f) as (a,b): q.update(re.sub(r"\.\d{3}$","",n) for n in a.objects)
