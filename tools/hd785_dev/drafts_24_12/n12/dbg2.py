import bpy,json,os,bmesh,glob
R=os.environ["R"]; import eng_units as EU, hd785_eng_req as HR, hd785_eng_lib as L
bpy.ops.wm.open_mainfile(filepath=R+"/n12/housing.blend"); sc=bpy.context.scene; qs=[]
for f in glob.glob(R+"/n12/*.req.json"):
    d=json.load(open(f)); qs+=[x for x in d if str(x["host"]).startswith("fwh_housing")]
r=HR.apply(EU._All(sc),qs); print("ГОТОВО",r[0],"из",len(qs),"плохих",len(r[1]))
for q in r[1]: print("  ",str(q)[:200])
o=[x for x in bpy.data.objects if x.name.startswith("fwh_housing@")][0]; b=bmesh.new(); b.from_mesh(o.data); print("объём см3 %.1f открытых %d"%(b.calc_volume()/1e-6,L.open_edges(b)))
