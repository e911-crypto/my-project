import bpy,os,bmesh
bpy.ops.wm.open_mainfile(filepath=os.environ["R"]+"/tx/dv/dv.blend")
import hd785_hyd_demand as D; import numpy as np
o=[x for x in bpy.data.objects if "relief1@" in x.name][0]; b=bmesh.new(); b.from_mesh(o.data)
for e in b.edges:
    if not e.is_manifold:
        for v in e.verts: p=(np.array(v.co)-D.O)*1000; print([round(float(q),3) for q in (p@D.EU,p@D.EV-D.RLF[0],p@D.EW-D.RLF[1])], len(e.link_faces), round(e.calc_length()*1e6,2),"мкм")
