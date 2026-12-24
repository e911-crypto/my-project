import bpy,os,sys,numpy as np
import mlib, hd785_el_starter as T
bpy.ops.wm.read_factory_settings(use_empty=True); c=bpy.data.collections.new("x"); bpy.context.scene.collection.children.link(c); M=mlib.std_mats()
try: T.E.mats(M)
except Exception as e: print(e)
T.mount_bracket(c,M); import bmesh
for o in c.objects:
    b=bmesh.new(); b.from_mesh(o.data); op=sum(1 for e in b.edges if len(e.link_faces)!=2); m=np.array(o.matrix_world); v=(np.array([q.co[:] for q in b.verts])@m[:3,:3].T+m[:3,3])*1e3; print(o.name[:52],"откр",op,v.min(0).round(1),v.max(0).round(1),round(b.calc_volume()*1e6,2)); b.free()
bpy.ops.wm.save_as_mainfile(filepath=os.environ["R"]+"/n13/mb.blend")
