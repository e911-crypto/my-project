import bpy,os,math,sys,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=os.environ["R"]
bpy.ops.wm.open_mainfile(filepath=R+"/tx/xo/xo3.blend")
with bpy.data.libraries.load(R+"/tx/xo/xn.blend") as (a,b): b.collections=["near"]
near=b.collections[0]; import re
bpy.data.batch_remove([o for o in near.objects if re.search(r"@H3410-03600[13]",o.name)]); bpy.context.scene.collection.children.link(near); bpy.context.view_layer.update()
import steer_kin as K, hd785_hyd_crossover as X
r=K.Rig(); print("группы",{k:len(v) for k,v in r.g.items()})
for d in (0,10,20,29,35,-10,-18.5,-23):
    mv,out=r.moves(math.radians(d)); s=[]
    for (sx,k),p in X.FL_P.items():
        q=K.G(mv["BAR_"+("L" if sx>0 else "R")]@K.Bv(p)); s.append("%s%d (%.0f,%.0f,%.0f)"%("L" if sx>0 else "R",k,*[(q[i]-p[i])*1000 for i in range(3)]))
    print("УГОЛ",d,"правое %.1f ход L %.0f R %.0f мм"%(math.degrees(out["thR"]),out["ext_L"]*1000,out["ext_R"]*1000),"сдвиг фланцев мм:"," ".join(s))
D=[Vector(d).normalized() for d in ((.3,.5,.81),(-.7,.2,.68),(.1,-.9,.42))]
def ins(T,p):
    c=0
    for d in D:
        n=0;q=p.copy()
        while n<60:
            h=T.ray_cast(q,d)
            if h[0] is None: break
            n+=1;q=h[0]+d*1e-6
        c+=n%2
    return c>=2
st=[o for o in bpy.data.objects if o.type=="MESH" and not any(o in v for v in r.g.values()) and "hyd_crossover" not in [c.name for c in o.users_collection]]
hos=[o for o in bpy.data.objects if o.type=="MESH" and "hyd_crossover" in [c.name for c in o.users_collection] and "@07088" not in o.name]
def tr(o,m): return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
TS={o.name:(o,tr(o,o.matrix_world)) for o in st+hos}
for d in (0,10,20,29,35,-10,-18.5,-23):
    mv,_=r.moves(math.radians(d)); res={}
    for s in "LR":
        A=[o for o in r.g["BAR_"+s]]; oth=[(o,tr(o,mv[k]@r.base[o.name])) for k in ("LEV","TIE_"+s,"KN_"+s) for o in r.g[k]]+list(TS.values())
        for a in A:
            m=mv["BAR_"+s]@r.base[a.name]; ta=tr(a,m)
            for b,tb in oth:
                if not ta.overlap(tb): continue
                dm=0;pp=None
                for v in a.data.vertices:
                    p=m@v.co; h=tb.find_nearest(p,0.05)
                    if h[0] is not None and h[3]>max(dm,3e-4) and ins(tb,p): dm=h[3];pp=p
                mb=r.base[b.name] if b.name in r.base else b.matrix_world
                if dm>5e-4: res[(a.name[:38],b.name[:38])]=(round(dm*1000,1),tuple(round(t,3) for t in K.G(pp)))
    print("КАСАНИЯ",d,len(res)); 
    for k,v in sorted(res.items(),key=lambda t:-t[1][0])[:6]: print("    ",k,v)
