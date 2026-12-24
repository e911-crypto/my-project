import sys,bpy,bmesh,math
import hd785_cabin_base as CB, hd785_engine_plate as EP
bpy.ops.wm.read_factory_settings(use_empty=True)
M={}; sc=bpy.context.scene
def col(n):
    c=bpy.data.collections.new(n); sc.collection.children.link(c); return c
f=CB.Fr((0,1,0),(0,0,-1),(0,1,0)); a=col('name'); EP.build_name(a,M,f,sys.argv[2])
b=col('label'); g=CB.Fr((0,1.0,-0.5),(0,0,-1),(0,1,0)); EP.build_adapter(b,M,g); EP.build_label(b,M,g.sub(EP.LAB[0],EP.LAB[1],EP.AT),sys.argv[2])
bpy.context.view_layer.update()
for o in sc.objects:
    bm=bmesh.new(); bm.from_mesh(o.data); op=sum(len(e.link_faces)!=2 for e in bm.edges); w=[o.matrix_world@v.co for v in bm.verts]
    d=[(max(p[i] for p in w)-min(p[i] for p in w))*1e3 for i in range(3)]; print(o.name[:46],'граней',len(bm.faces),'открытых',op,'об. %.3f см3'%(bm.calc_volume()*1e6),['%.1f'%x for x in d],'масса %.4f'%o.get('mass',0)); bm.free()
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1])
