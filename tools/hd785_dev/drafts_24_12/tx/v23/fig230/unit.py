import bpy,os,sys
import hd785_el_harness as EH, hd785_el_lib as E
bpy.ops.wm.read_factory_settings(use_empty=True)
from mlib import collection, std_mats
C=collection('electrical'); M=std_mats(); E.mats(M); EH.bolts(C,M,EH.G,EH.tower_box(C,M) if sys.argv[1]=='box' else EH.brackets(C,M)+EH.towers(C,M))
import bmesh
for o in C.objects:
    b=bmesh.new(); b.from_mesh(o.data); print(o.name,'откр',sum(not e.is_manifold for e in b.edges),'масса',round(o.get('mass',0),3)); b.free()
bpy.ops.wm.save_as_mainfile(filepath=os.environ['R']+'/fig230/%s.blend'%sys.argv[1])
