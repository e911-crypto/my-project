import bpy, bmesh, sys
import hd785_tc_valve as T, hd785_tc_internals as I, hd785_eng_lib as EL
o=I.mbool
def mb(bm,c,op="DIFFERENCE"):
    a=EL.vol(bm); vc=EL.vol(c); b=[tuple(round(f(v.co[i]*1e3 for v in c.verts),1) for f in (min,max)) for i in range(3)]
    try: r=o(bm,c,op)
    finally: print("%.0f -> %.0f резец %.0f"%(a,EL.vol(bm),vc),b)
    return r
I.mbool=mb
def shells(bm):
    seen=set(); out=[]
    for f in bm.faces:
        if f in seen: continue
        st=[f]; seen.add(f); V=0; n=0; lo=[9e9]*3; hi=[-9e9]*3
        while st:
            g=st.pop(); n+=1; vs=[v.co*1e3 for v in g.verts]
            for i in range(1,len(vs)-1): V+=vs[0].dot(vs[i].cross(vs[i+1]))/6
            for v in vs:
                for k in range(3): lo[k]=min(lo[k],v[k]); hi[k]=max(hi[k],v[k])
            for e in g.edges:
                for q in e.link_faces:
                    if q not in seen: seen.add(q); st.append(q)
        out.append((n,round(V),[(round(a,1),round(b,1)) for a,b in zip(lo,hi)]))
    return out
m0=mb
def mb2(bm,c,op="DIFFERENCE"):
    try: return m0(bm,c,op)
    finally: print("-> оболочки",shells(bm))
I.mbool=mb2
T.cover16_bm()
