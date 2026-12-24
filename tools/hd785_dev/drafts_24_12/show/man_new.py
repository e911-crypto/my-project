# новый левый коллектор с шильдиком -> отдельный файл; сверка со старым из сцены
import sys,bpy,bmesh,numpy as np
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
import hd785_intake as IN, hd785_engine_pose as EP, hd785_block as HB
import inspect
src=[l for l in open('/home/user/my-project/tools/hd785_dev/show/replace_engine.py',encoding='utf8') if 'materials' in l or 'mats' in l]; print(''.join(src)[:600])
class MM(dict):
    def __missing__(s,k): m=bpy.data.materials.new(k); s[k]=m; return m
M=MM(); c=bpy.data.collections.new('blk'); bpy.context.scene.collection.children.link(c); T=EP.matrix()
IN.HW._fig(IN.FIG); out=IN._bank(c,M,+1); bpy.context.view_layer.update()
for o in out:
    if 'manifold@6219' in o.name or 'nameplate' in o.name:
        bm=bmesh.new(); bm.from_mesh(o.data); op=sum(len(e.link_faces)!=2 for e in bm.edges); chi=len(bm.verts)-len(bm.edges)+len(bm.faces)
        w=np.array([(T@o.matrix_world@v.co)[:] for v in bm.verts]); print(o.name[:52],'открытых',op,'эйлер',chi,'V %.4f дм3'%(bm.calc_volume()*1e3),w.min(0).round(3),w.max(0).round(3)); bm.free()
    o.matrix_world=T@o.matrix_world
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1])
