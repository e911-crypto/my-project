# быстрая сверка новой сцены: кубы, число деталей узлов, втулки, сверление бака и кронштейна
import bpy,os,collections
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ["R"]+"/show/show_v14.blend",load_ui=False); bpy.context.view_layer.update()
O=[o for o in bpy.data.objects if o.type=="MESH"]; print("ИТОГ деталей",len(O),"кубов",sum(o.name.startswith("Cube") for o in O))
low=[o for o in O if min((o.matrix_world@Vector(q)).z for q in o.bound_box)<-0.05]; print("ИТОГ ниже земли",len(low),collections.Counter(o.name.split("@")[0].split(".")[0] for o in low).most_common(6))
for c in ("hyd_sh_filter","hyd_suction","hyd_demand","pto_pump_sh","power_tx","chassis"): print("ИТОГ",c,len(bpy.data.collections[c].objects))
print("ИТОГ втулки 561-40-61330/41120:",sum("561-40-61330" in o.name for o in O),sum("561-40-41120" in o.name for o in O),"| поддонов",sum("oil_pan@561-15-71960" in o.name for o in O),"| рам",sum(o.name.startswith("frame_weldment") for o in O),"| баков",[ (o.name[:24],bool(o.get("hyd_su_port"))) for o in O if o.name.startswith("hydtank@")])
