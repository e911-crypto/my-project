import bpy, bmesh, math
import hd785_tc_internals as I, hd785_eng_lib as EL
import re
src=open(I.__file__,encoding="utf-8").read(); i=src.index("    bm = _axis([(-0.3905"); j=src.index("    k.ob(\"in_shaft\"")
body=src[i:j]
g=dict(I.__dict__); import hd785_couplings as K
import textwrap
steps=textwrap.dedent(body).replace("EL.boolean(bm, toothed","print('после шлицев',EL.vol(bm)/1e3, EL.open_edges(bm)); EL.boolean(bm, toothed").replace("mcut(bm","print('после венца',EL.vol(bm)/1e3,EL.open_edges(bm)); 0 and mcut(bm")
steps=steps.replace("sp = K.prism","print('тело',EL.vol(bm)/1e3,EL.open_edges(bm)); sp = K.prism")
g.update(K=K,P=I.U_PAD,rr=I.M_PTO*(48-1.25),rt=I.M_PTO*49,g0=(-0.4090,-0.4045),g1=(-0.3845,-0.3795)); exec(steps,g)
bm=g["bm"]; from mathutils.bvhtree import BVHTree; from mathutils import Vector
t=BVHTree.FromBMesh(bm)
for r in (0.0955,0.1075,0.12,0.14,0.05,0.02):
    o=Vector(I.B(-0.7,r*math.cos(0.3),r*math.sin(0.3))); L=[]
    while True:
        h=t.ray_cast(o,Vector((1,0,0)))
        if h[0] is None: break
        L.append(round(h[0].x*1e3,1)); o=h[0]+Vector((1e-5,0,0))
    print(r,L)
import numpy as np, hd785_sdf as SD
bmesh.ops.triangulate(bm,faces=bm.faces[:]); bm.verts.index_update(); F=np.array([[v.index for v in f.verts] for f in bm.faces]); print([len(s) for s in SD.shells(F,len(bm.verts))][:6])
