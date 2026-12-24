import bpy,os,collections
bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"],load_ui=False); bpy.context.view_layer.update()
from mathutils import Vector
print("COLS="+",".join(c.name for c in bpy.data.collections if c.objects))
d=collections.defaultdict(list)
for o in bpy.data.objects:
    if o.type=="MESH" and len(o.data.vertices):
        q=[o.matrix_world@Vector(b) for b in o.bound_box]; c=sum(q,Vector())/8
        d[(o.name.split("@")[1] if "@" in o.name else o.name, round(c.x,3),round(c.y,3),round(c.z,3))].append(o.name)
    if "561-40-61330" in o.name or "561-40-41120" in o.name: print("ВТУЛКА",o.name,[round(v,3) for v in c])
D={k:v for k,v in d.items() if len(v)>1}; print("ДУБЛИ в одной точке:",len(D)); [print("   ",v) for v in list(D.values())[:15]]
