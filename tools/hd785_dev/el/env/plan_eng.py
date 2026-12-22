"""Трассы жгутов двигателя A6810 (8411 — левый, 8421 — правый): магистраль + ветви; результат — eng_routes.json (оси двигателя, мм)."""
import sys,json,time; sys.path.insert(0,(__import__("os").path.abspath(__file__+"/../../../../..")+"/tools/blender")); import bpy; from plan import *; import hd785_engine_pose as EP, hd785_el_ecu as EC
P=lambda x,y,z:np.array(EP.pt(x/1000,y/1000,z/1000)); 
def inv(p): dy,dz=p[1]-EP.Y0,p[2]-EP.Z0; return [round(float(v)*1000,1) for v in (-dy*EP._S-dz*EP._C,dy*EP._C-dz*EP._S,p[0])]
def ex(sd,uv,h,k=0.0): F=EC.frame(sd); u,v=uv; return np.array(F.p(EC.S_EC+52.0,u,v+h/2+16+k)),np.array(F.d(0,1))
skip=r"@E0|@W3|@E2|bar_|wp_tube1[48]|wcr_plate|harness|_H4|starter"
E=["u_st.npy","u_am.npy","u_ec.npy"]; T=time.time(); F=Field([-.66,1.45,2.0],[.66,2.75,4.05],skip); print("поле",F.n,"%.0f c"%(time.time()-T),flush=True)
NET={}
def net(name,R,pts,gap=.004,hug=.8,free=(.07,.05)):
    out=[]; 
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        q=F.path(a,b,R,gap,hug,(free[0] if i==0 else .012,free[1] if i==len(pts)-2 else .012))
        if q is None: print("НЕТ ПУТИ",name,i,inv(a),inv(b),"зазор",round(F.at(a),3),round(F.at(b),3)); return None
        out+=q if not out else q[1:]
    s=F.pull(out,R); L=sum(np.linalg.norm(np.array(b)-np.array(a)) for a,b in zip(s,s[1:])); cl=min(F.at(a+(b-a)*t) for a,b in zip(s[1:],s[2:-1]) for t in np.linspace(0,1,12)) if len(s)>4 else 0
    Q=fil(s,max(.03,5*R)); C=clips(F,Q,R,.18 if "trunk" in name else .22,(.10,.06) if "trunk" in name else (.07,.09)) if L>.17 else []
    NET[name]=dict(R=R,p=dump(Q),clips=dump(C),L=round(L,3)); print(name,"длина %.2f"%L,"зазор оси %.3f при R %.4f"%(cl,R),"скоб",len(C),"без опоры",sum(c["n"] is None for c in C),flush=True); return Q
def seg(s,x):                                                        # точка магистрали, ближайшая к заданной
    B=min(((float(np.linalg.norm(a+(b-a)*t-x)),tuple(a+(b-a)*t)) for a,b in zip(s,s[1:]) for t in np.linspace(0,1,20)),key=lambda q:q[0]); return np.array(B[1])
BL=BR=None
def side(sd,tag,trunk,br):
    a,d=ex(sd,EC.U60,53.0); a2=a+d*.05; s=net(tag+"_trunk",.0100 if sd>0 else .0090,[a,a2]+trunk)
    if s is None: return
    for n,R,e,dr in br:
        e=P(*e); dr=np.array(EP.vec(*dr)); q=seg(s[2:],e+dr*.05); net(tag+"_"+n,R,[q,e+dr*.045,e],free=(.03,.036))
if __name__=="__main__":
    BL=[("PFUEL_L",.004,(300,136,385),(0,0,1)),("POIL",.004,(189,292,365),(0,0,1)),("TOIL",.004,(189,255,365),(0,0,1)),("PS_OILF",.004,(189,218,352),(0,0,1)),("PCV1_L",.004,(-472,222,400),(0,1,0)),("PCV2_L",.004,(-514,222,400),(0,1,0)),("G_L",.004,(-486,40,478),(0,0,1)),("TFUEL_L",.004,(-511,520,470),(0,1,0)),("TWTR",.004,(-709,464,210),(1,0,0))]
    BR=[("NE",.004,(626,30,-342),(0,0,-1)),("PFUEL_R",.004,(300,136,-385),(0,0,-1)),("PCV1_R",.004,(-404,410,-544),(0,1,0)),("PCV2_R",.004,(-446,410,-544),(0,1,0)),("G_R",.004,(-419,243,-474),(0,0,-1)),("TFUEL_R",.004,(-654,508,-480),(0,0,-1)),("PIM",.004,(514,533,-460),(1,0,0)),("TIM",.004,(489,486,-552),(0,0,-1))]
    side(1,"L",[P(640,250,430),P(330,205,440),P(-150,195,330),P(-420,250,400)],BL)
    side(-1,"R",[P(640,250,-420),P(330,205,-450),P(-150,200,-460),P(-330,330,-440)],BR)
    KD=dict(PFUEL_L="s3",PFUEL_R="s3",POIL="s3",TOIL="s2",PS_OILF="ring",PCV1_L="s2",PCV2_L="s2",PCV1_R="s2",PCV2_R="s2",G_L="s3",G_R="s3",TFUEL_L="s2",TFUEL_R="s2",TWTR="s2",NE="s3",PIM="s3",TIM="s2"); DR=dict((n,dr) for n,R_,e,dr in BL+BR)
    for tag,pn,fig in (("L","6219-81-8411","A6810-004002"),("R","6219-81-8421","A6810-004003")):
        N={}
        for k,v in NET.items():
            if k[0]!=tag: continue
            n=k[2:]; v=dict(v); 
            if n!="trunk": v.update(end=KD[n],d=[float(x) for x in EP.vec(*DR[n])],tee=.009,cut=[.004,.0 if KD[n]=="ring" else .031])
            N["trunk_"+tag if n=="trunk" else n]=v
        save("A6810_"+tag,pn=pn,fig=fig,clip="600-051",nets=N)
