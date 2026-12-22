"""Проверка шарниров на предельных углах: (i) вал с внутренними чашками вокруг оси внутренних цапф, (ii) крестовина с валом вокруг оси наружных цапф."""
import os as _o,sys as _s; _s.path[:0]=[_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","..","blender"),_o.path.dirname(_o.path.abspath(__file__))]
import bpy,sys,math,numpy as np; import mlib as ML
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True); M=ML.std_mats()
import hd785_couplings as K, hd785_shafts as H
DIRS=[Vector(d).normalized() for d in ((0.731,0.412,0.544),(-0.377,0.823,0.425),(0.291,-0.518,0.804),(-0.642,-0.335,-0.690),(0.517,0.683,-0.516))]
def inside(t,p):
    v=0
    for d in DIRS:
        n=0; q=p.copy()
        for _ in range(100):
            h=t.ray_cast(q,d)
            if h[0] is None: break
            n+=1; q=h[0]+d*1e-5
        v+=n%2
    return v>=4
def mk(bm,T):
    b=bm.copy(); b.transform(T); return b
def arr(bm):
    bm.verts.ensure_lookup_table(); V=np.array([v.co[:] for v in bm.verts]); F=[[v.index for v in f.verts] for f in bm.faces]; return V,F
def run(name,J,cpl,yoke,angs):
    cap,cr,nip,ndl,wsh,sel,bo,bi=H._parts(J); C=Matrix.Translation((0,0,J["face"]))   # центр крестовины над площадками
    fix=[("муфта",cpl.copy())]; cross=[("крестовина",mk(cr,C))]; mov=[("вилка",yoke)]
    for R in K.pair(False):
        fix.append(("чашка нар",mk(cap,C@R))); fix+= [("болт нар",mk(b,C@R)) for b in bo]
    for R in K.pair(True):
        mov.append(("чашка вн",mk(cap,C@R))); mov+=[("болт вн",mk(b,C@R)) for b in bi]
    for p,d in nip:
        n=H._nipple_bm(); z=Vector(d).normalized(); T=H._place(H._frame(z,Vector((0,0,1)) if abs(z.z)<.9 else Vector((1,0,0))),p); cross.append(("ниппель",mk(n,C@T)))
    F=[(n,)+arr(b) for n,b in fix]; X=[(n,)+arr(b) for n,b in cross]; Y=[(n,)+arr(b) for n,b in mov]
    def T(V,A): return V@np.array(A)[:3,:3].T+np.array(A)[:3,3]
    def cmp(A,B,tag):
        res={}
        for na,Va,Fa in A:
            ta=None; lo,hi=Va.min(0),Va.max(0)
            for nb,Vb,Fb in B:
                if (Vb.min(0)>hi+.03).any() or (Vb.max(0)<lo-.03).any(): continue
                ta=ta or BVHTree.FromPolygons(Va.tolist(),Fa); tb=BVHTree.FromPolygons(Vb.tolist(),Fb); ov=ta.overlap(tb); d=1
                for P,t,l,h in ((Vb,ta,lo,hi),(Va,tb,Vb.min(0),Vb.max(0))):
                    Q=P[((P>l-.03)&(P<h+.03)).all(1)]
                    for q in Q[::max(1,len(Q)//4000)]:
                        r=t.find_nearest(Vector(q)); d=min(d,r[3]) if r[0] is not None else d
                dep=0
                if ov:
                    for P,Fp,t,I in ((Va,Fa,tb,{k for f,_ in ov for k in Fa[f]}),(Vb,Fb,ta,{k for _,f in ov for k in Fb[f]})):
                        for k in list(I)[:600]:
                            q=Vector(P[k]); 
                            if inside(t,q): dep=max(dep,t.find_nearest(q)[3])
                k=(na,nb); e=res.get(k,(1,0,0)); res[k]=(min(e[0],d),max(e[1],dep),e[2]+len(ov))
        w=sorted(res.items(),key=lambda e:e[1][0])[:4]
        print("  %-26s"%tag,"; ".join("%s–%s %.1f%s"%(a,b,v[0]*1000,(" ПЕРЕСЕЧ %.2f мм (%d)"%(v[1]*1000,v[2]) if v[2] else "")) for (a,b),v in w),flush=True)
    c=Matrix.Translation((0,0,J["face"])); ci=c.inverted()
    print(name)
    for g in angs:
        for sg in ((1,) if g==0 else (1,-1)):
            A=c@Matrix.Rotation(math.radians(sg*g),4,'X')@ci; m=[(n,T(V,A),f) for n,V,f in Y]; cmp(F+X,m,"вал вокруг x %+d°"%(sg*g))
            if g: A=c@Matrix.Rotation(math.radians(sg*g),4,'Y')@ci; m=[(n,T(V,A),f) for n,V,f in X+Y]; cmp(F,m,"крестовина вокруг y %+d°"%(sg*g))
import bmesh
w=sys.argv[1]
def yk(bm,J): 
    T=Matrix.Translation((0,0,J["face"]))@H._head_T(J["face"],1); bm.transform(T); return bm
if 'T' in w:
    run('КПП вал',K.J_R,K.shaft_tx(),yk(K.yoke_rear_head('slip'),K.J_R),(8,9,10,11))
if 'F' in w:
    y=yk(K.yoke_front_half(),J:=K.J_F)
    run("ДЕМПФЕР 71140",K.J_F,K.flange_damper(),y.copy(),(0,3,6)); run("ГТР 79862",K.J_F,K.coupling_tc(),y,(0,3,6))
if 'R' in w:
    run("МОСТ 71231",K.J_R,K.coupling_axle(),yk(K.yoke_rear_head('end'),K.J_R),(0,12)); run("КПП вал",K.J_R,K.shaft_tx(),yk(K.yoke_rear_head('slip'),K.J_R),(0,12))
