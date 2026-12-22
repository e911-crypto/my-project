"""Проба исполнителя заявок на деталях двигателя из кэша: python3 treq.py req.json часть_имени[,…]"""
import sys;sys.path.insert(0,'/home/user/my-project/tools/blender');sys.path.insert(0,'/tmp/claude-0/s/704453742176/scratchpad/eng3/')
import _guard;_guard.cap(2400) if '--heavy' in sys.argv else _guard.cap(1200)
import bpy,json,time,numpy as np
from eq import *; import hd785_eng_req as Q
R=json.load(open(sys.argv[1])); C=bpy.data.collections.new('t');bpy.context.scene.collection.children.link(C)
for h in sys.argv[2].split(','):
    for i in find(h):
        v,t=vt(i); v=np.stack([v[:,0],-v[:,2],v[:,1]],1); me=bpy.data.meshes.new('m'); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.astype(np.float32).ravel()); me.loops.add(len(t)*3); me.loops.foreach_set('vertex_index',t.ravel().astype(np.int32)); me.polygons.add(len(t)); me.polygons.foreach_set('loop_start',np.arange(len(t),dtype=np.int32)*3); me.polygons.foreach_set('loop_total',np.full(len(t),3,np.int32)); me.update(calc_edges=True)
        o=bpy.data.objects.new(N[i],me); C.objects.link(o); o['mass']=1.0
        import bmesh; b=bmesh.new(); b.from_mesh(me); print(N[i][:60],'открытых до',sum(not e.is_manifold for e in b.edges),'объём см3 %.1f'%(b.calc_volume()*1e6)); b.free()
t0=time.time(); hs=sys.argv[2].split(','); Q.apply(C,[q for q in R if any(h in q['host'] or q['host'] in h for h in hs)]); print('%.0f c'%(time.time()-t0))
