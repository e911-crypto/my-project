import bpy,bmesh,sys
from mlib import reset,std_mats,collection
import hd785_deck as DK, inspect
reset(); M=std_mats(); C=collection("deck")
o=DK.platform_outer(C,M), DK.platform_inner(C,M)
for k in o:
    b=bmesh.new(); b.from_mesh(k.data); print(k.name,len(k.data.vertices),'откр',sum(len(e.link_faces)!=2 for e in b.edges),'масса',k.get('mass_kg'),'объём',round(b.calc_volume(),5)); b.free()
bpy.ops.wm.save_as_mainfile(filepath='/tmp/claude-0/s/980377828174/scratchpad/w520/front/f_plat.blend')
