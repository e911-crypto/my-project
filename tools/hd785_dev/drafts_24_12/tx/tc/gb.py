"""gb.py — род корпуса клапана после каждой операции"""
import bpy, bmesh, sys, collections
import hd785_tc_valve as T, hd785_tc_internals as I, hd785_eng_lib as EL
def gen(bm):
    bm.verts.index_update(); seen=set(); n=0
    for f in bm.faces:
        if f in seen: continue
        n+=1; st=[f]; seen.add(f)
        while st:
            for e in st.pop().edges:
                for q in e.link_faces:
                    if q not in seen: seen.add(q); st.append(q)
    return n, n-(len(bm.verts)-len(bm.edges)+len(bm.faces))/2
o=I.mbool; op_=[None]
def mb(bm,c,op="DIFFERENCE"):
    b=[tuple(round(f(v.co[i]*1e3 for v in c.verts)) for f in (min,max)) for i in range(3)]; r=o(bm,c,op); g=gen(bm); print("#",g,"резец u %s w %s h %s"%(b[0],(-b[1][1],-b[1][0]),(b[2][0]-397,b[2][1]-397))); return r
I.mbool=mb
co=I.mcut
def one(bm,holes,seg=24):
    for h in holes: co(bm,[h],seg)
    return bm
I.mcut=one
bm=T.body_bm(); o_=bpy.data.objects.new("b",bpy.data.meshes.new("b")); bm.to_mesh(o_.data); print("итог",I.genus(o_))
