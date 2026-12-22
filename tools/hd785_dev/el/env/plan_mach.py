"""Трассы жгута машины E0200 561-84-8A124 (рис. 228): узлы сняты с рисунка (173 пкс/м, привязка по гидробаку и лонжерону), трасса — по облаку сцены с новой рамой v3."""
import sys,json,time; sys.path.insert(0,(__import__("os").path.abspath(__file__+"/../../../../..")+"/tools/blender")); import bpy, plan; plan.G=0.015; from plan import *; import hd785_frame_dims as FD
A=lambda *p:np.array(p,float); T=time.time()
F=Field.cached("mach",[-2.0,1.0,-3.0],[2.1,4.0,4.6],r"^frame_weldment|hood_stud|mudguard"); print("поле",F.n,"%.0f c"%(time.time()-T),flush=True); NET={}
def net(name,R,pts,gap=.005,hug=.7,free=(.05,.05),step=.30,ends=(.10,.10),**kw):
    out=[]; t0=time.time()
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        q=F.path(a,b,R,gap,hug,(free[0] if i==0 else .03,free[1] if i==len(pts)-2 else .03))
        if q is None: print("НЕТ ПУТИ",name,i,a,b,"зазор",round(F.at(a),3),round(F.at(b),3),flush=True); return None
        out+=q if not out else q[1:]
    s=F.pull(out,R); Q=fil(s,max(.05,5*R)); L=float(lens(Q)[-1]); C=clips(F,Q,R,step,ends) if L>sum(ends)+.05 else []; NET[name]=dict(R=R,p=Q,clips=C,L=L,**kw)
    print(name,"длина %.2f"%L,"скоб",len(C),"без опоры",sum(c["n"] is None for c in C),"%.0f c"%(time.time()-t0),flush=True); return Q
def seg(s,x): B=min(((float(np.linalg.norm(a+(b-a)*t-x)),tuple(a+(b-a)*t)) for a,b in zip(s,s[1:]) for t in np.linspace(0,1,12)),key=lambda q:q[0]); return np.array(B[1])
def free_near(p,need,r=.12):
    """ближайшая свободная точка к p с зазором need"""
    best=None
    for d in off(r):
        q=np.array(p)+d*H*1.5
        if F.at(q)>=need:
            w=np.linalg.norm(q-p)
            if best is None or w<best[0]: best=(w,q)
    return best[1] if best else None
def ecu(sd,uv,h):
    import hd785_el_ecu as EC; f=EC.frame(sd); return np.array(f.p(EC.S_EC+52.0,uv[0],uv[1]+h/2+16)),np.array(f.d(0,1))
if __name__=="__main__":
    import hd785_el_ecu as EC
    XT=FD.RAIL_R_XI-.0002-.0045; xi=XT-.012-.0117; xr=XT-.012-.0082; ry=lambda z:FD.rail_top(z)-.245                                  # вдоль внутренней стенки левого лонжерона: y 1,897 при z 0,915 и 2,393 при z −1,87 (рис. 228)
    J1=A(.56,2.0,2.35); RA,RB,RB2,RC=A(xi,ry(1.75),1.75),A(xi,ry(-.4),-.4),A(xr,ry(-.55),-.55),A(xr,ry(-1.62),-1.62); RT_=A(.566,2.597,-2.01); RD=A(.50,2.30,-2.30); C1=A(1.038,2.55,2.656); cl=dict(clip="04434")
    tf=net("trunk_front",.0155,[A(1.02,2.05,3.85),A(1.02,2.17,3.5),C1,J1]); tu=net("trunk_up",.0155,[J1,A(.45,3.72,2.12),A(-.45,3.72,2.12),A(-.70,3.72,2.12)])
    t1=net("trunk_rail",.0105,[J1,RA,RB]); t2=net("trunk_rail_rear",.0070,[RB,RB2,RC,A(xr,2.53,-1.80),RT_,A(.56,2.56,-2.23),RD])
    for t in ("trunk_rail","trunk_rail_rear"):                                    # на лонжероне скобы стоят на бобышках 12 мм лотков — плоскость известна точно
        for c in NET[t]['clips']:
            z=c['c'][2]
            if -2.0<z<1.8 and abs(c['c'][0]-xi)<.012: c.update(n=np.array([-1.,0,0]),h=XT-c['c'][0],sink=.0035,sd=-1,on='harness_tray@561-06-8A650' if z>-.12 else 'harness_tray_rear@561-06-82660')
    for nm,src,R,via,e,d,k in (("SURL",t2,.004,[],(.78,2.138,-2.748),(0,0,-1),"dt3"),("SURR",t2,.004,[A(0,2.62,-2.02)],(-.78,2.138,-2.748),(0,0,-1),"dt3"),("STR",t1,.004,[],(1.17,1.600,.93),(0,1,0),"s2"),("REAR_LAMP",t2,.006,[],(.30,2.335,-2.32),(0,0,1),"dt8")):
        if src is None: continue
        e,d=A(*e),A(*d); q0=(via[0] if via else e+d*.06); q=seg(src[3:-3],q0); net(nm,R,[q]+via+[e+d*.045,e],step=.30,ends=(.08,.12),end=k,d=d,cut=[0,.036],tee=.012)
    for nm,sd,uv,h,R,k in (("J2P",1,EC.U60B,53,.0085,None),("J3P",1,EC.UPW,46,.0055,None),("J2C",-1,EC.U60B,53,.0085,None),("J3C",-1,EC.UPW,46,.0055,None)):
        a,d=ecu(sd,uv,h); src=tf if sd>0 else NET["J2P"]["p"] if "J2P" in NET else tf; q=seg(src[3:-3],a+d*.1); net(nm,R,[q,a+d*.05,a],step=.22,ends=(.10,.10),tee=.014,free=(.05,.07))
    print({k:(round(v["L"],2)) for k,v in NET.items()}); save("E0200",pn="561-84-8A124",fig="E0200-012001A",clip="04434",nets=NET)
