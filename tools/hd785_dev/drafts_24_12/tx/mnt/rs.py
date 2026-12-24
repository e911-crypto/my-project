import bpy, bmesh, sys, os, math
import mlib, hd785_frontsupport as FS, hd785_wheel as HW, hd785_housing as HHS
bpy.ops.wm.read_factory_settings(use_empty=True); M=mlib.std_mats()
src=open(FS.__file__).read(); i0=src.index("def build_front_support"); 
c=bpy.data.collections.new("rs"); bpy.context.scene.collection.children.link(c)
FS.build_front_support(c,M)
for o in list(c.objects):
    if o.name.startswith("rear_support_bracket"):
        bm=bmesh.new(); bm.from_mesh(o.data); op=sum(1 for e in bm.edges if len(e.link_faces)!=2)
        # оболочки
        seen=set(); n=0
        for v in bm.verts:
            if v in seen: continue
            n+=1; st=[v]; seen.add(v)
            while st:
                a=st.pop()
                for e in a.link_edges:
                    b=e.other_vert(a)
                    if b not in seen: seen.add(b); st.append(b)
        chi=len(bm.verts)-len(bm.edges)+len(bm.faces); w=o.matrix_world
        co=[w@v.co for v in bm.verts]; f=lambda k:(round(min(p[k] for p in co),4),round(max(p[k] for p in co),4))
        print("REAR",o.name,"верш",len(bm.verts),"откр",op,"оболочек",n,"род",(2*n-chi)/2,"объём см3",round(bm.calc_volume()*1e6,1),"кг",round(o.get("mass",0),2),"x",f(0),"Y",f(1),"Z",f(2)); bm.free()
print("деталей",len(c.objects)); bpy.ops.wm.save_as_mainfile(filepath=os.environ["R"]+"/tx/mnt/rs.blend",compress=True)
