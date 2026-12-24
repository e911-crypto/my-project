import bpy,json,os,glob,bmesh,math,numpy as np
R=os.environ["R"]; import eng_units as EU, hd785_eng_req as HR, hd785_eng_lib as L
from mathutils.bvhtree import BVHTree; from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=R+"/n12/housing.blend"); sc=bpy.context.scene
o=[x for x in bpy.data.objects if x.name.startswith("fwh_housing@")][0]
b=bmesh.new(); b.from_mesh(o.data); print("объём см3 %.1f открытых %d, вершин %d"%(b.calc_volume()/1e-6,L.open_edges(b),len(b.verts)))
qs=[]
for f in glob.glob(R+"/n12/*.req.json"):
    d=json.load(open(f)); d=d if isinstance(d,list) else d.get("reqs",[]); qs+=[(os.path.basename(f),x) for x in d if str(x["host"]).startswith("fwh_housing")]
print("заявок на картер:",len(qs)); 
for f,x in qs: print(" ",f,x["fig"],x["p"],x["r"],x.get("boss"),x["note"][:50])
mi=o.matrix_basis.inverted()
for f,x in qs:
    if "boss" not in x: continue
    for k in range(2):
        c=b.copy(); v0=abs(L.vol(c)); g=[(L.V(x["p"]),L.V(x["a"]),*x["boss"])]; t=HR._tool(g,mi,40,k); print("  резец",[round(q,4) for q in (min(v.co.x for v in t.verts),max(v.co.x for v in t.verts),min(v.co.y for v in t.verts),max(v.co.y for v in t.verts),min(v.co.z for v in t.verts),max(v.co.z for v in t.verts))])
        import hd785_sdf as SD; SD.bool_bm(c,t,"UNION"); print(x["p"],k,"открытых",L.open_edges(c),"прирост %.2f из %.2f см3"%((abs(L.vol(c))-v0)/1e3,math.pi*x["boss"][0]**2*x["boss"][1]/1e3)); c.free()
