import bpy, bmesh, sys, math
from mathutils import Vector
import hd785_frame_v3 as FV, hd785_frame_dims as D, hd785_ext_lib as XL
bpy.ops.wm.read_factory_settings(use_empty=True)
import hd785_mounts as MT, hd785_frontsupport as HFS, hd785_housing as HHS, hd785_wheel as HW
def rep(nm,bm):
    op=sum(1 for e in bm.edges if len(e.link_faces)!=2); P=[v.co for v in bm.verts]
    print(nm,'открытых рёбер',op,'объём %.5f м³'%bm.calc_volume(signed=True),'x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f'%(min(p.x for p in P),max(p.x for p in P),min(p.z for p in P),max(p.z for p in P),min(-p.y for p in P),max(-p.y for p in P)),flush=True)
c=bpy.data.collections.new('probe'); bpy.context.scene.collection.children.link(c); M={}
for s in (1,-1):
    bm=bmesh.new(); FV.engine_front_bracket(bm,s); rep('передний кронштейн %+d'%s,bm)
    me=bpy.data.meshes.new('fb'); bm.to_mesh(me); c.objects.link(bpy.data.objects.new('frame_front_bracket_%d'%s,me))
bm=bmesh.new()
for s in (1,-1): FV.rails(bm,s)
rep('лонжероны',bm); me=bpy.data.meshes.new('r'); bm.to_mesh(me); c.objects.link(bpy.data.objects.new('frame_rails',me))
bm=bmesh.new(); FV.bumper(bm); rep('бампер',bm); me=bpy.data.meshes.new('b'); bm.to_mesh(me); c.objects.link(bpy.data.objects.new('frame_bumper',me))
for s in (1,-1): m=FV.eng_rear_bracket(s); rep('задний кронштейн рамы %+d'%s,m); me=bpy.data.meshes.new('rb'); m.to_mesh(me); c.objects.link(bpy.data.objects.new('frame_rear_bracket_%d'%s,me))
import hd785_engine_pose as EP
XL_M=XL.mats({}) if hasattr(XL,'mats') else {}
class MM(dict):
    def __missing__(s,k): m=bpy.data.materials.new(k); s[k]=m; return m
M=MM(XL_M); cm=bpy.data.collections.new('mounts'); bpy.context.scene.collection.children.link(cm); MT.build_engine_mounts(cm,M)
ce=bpy.data.collections.new('eng'); bpy.context.scene.collection.children.link(ce); HFS.build_front_support(ce,M); bpy.context.view_layer.update()
T=EP.matrix()
for o in ce.objects: o.matrix_world=T@o.matrix_world
bpy.context.view_layer.update()
for k in (cm,ce):
    for o in k.objects:
        b=bmesh.new(); b.from_mesh(o.data); op=sum(1 for e in b.edges if len(e.link_faces)!=2)
        if op or 'bracket' in o.name or 'support' in o.name: 
            W=[o.matrix_world@v.co for v in o.data.vertices]; print(k.name,o.name[:46],'откр.',op,'масса %.2f'%o.get('mass',0),'x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f'%(min(p.x for p in W),max(p.x for p in W),min(p.z for p in W),max(p.z for p in W),min(-p.y for p in W),max(-p.y for p in W)))
bpy.ops.wm.save_as_mainfile(filepath='/tmp/claude-0/s/980377828174/scratchpad/w520/show/probe8.blend')
