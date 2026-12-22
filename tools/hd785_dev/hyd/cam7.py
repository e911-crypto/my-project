from cam6 import *
class C3(C2):
    def __init__(s,n,f,wp=0.35):
        super().__init__(n,wp=wp); sg,e1,e2=EL[n]; P={'1619':P1619,'1621':P1621,'1584':P1584}[n]; P=[p for p in P if abs(p[0][1]-1.345)>.01 and p[0][1]!=3.10]
        X=np.array([p[0] for p in P],float)*[1,-1,-1]; U=np.array([full(n,p[1]) for p in P]); c1=circ(sg,2.417,2.85)*[1,-1,-1]; c2=circ(sg,2.357,-2.10)*[1,-1,-1]
        def el(q,e):
            (cx,cy),(a,b),t=e; t=np.radians(t); d=q-[cx,cy]; x=d[:,0]*np.cos(t)+d[:,1]*np.sin(t); y=-d[:,0]*np.sin(t)+d[:,1]*np.cos(t); r=np.hypot(x/(a/2),y/(b/2)); return (r-1)*np.hypot(x,y)/r
        full_v=lambda w: np.r_[w,f]
        res=lambda w: np.r_[wp*(s.pr_(full_v(w),X)-U).ravel(), el(s.pr_(full_v(w),c1),e1), el(s.pr_(full_v(w),c2),e2)]
        best=None
        with contextlib.redirect_stdout(io.StringIO()): o=getattr(cam4,'c'+n[2:])
        for v0 in (o.v[:6],s.v[:6]):
            v0=v0.copy(); v0[5]*=f/ (o.v[6] if v0[5]==o.v[5] else s.v[6]); r=least_squares(res,v0,loss='soft_l1',f_scale=4.0)
            if best is None or r.cost<best.cost: best=r
        s.v=full_v(best.x); R,_=cv2.Rodrigues(s.v[:3]); s.R=R; s.C=(-(R.T@s.v[3:6]))*[1,-1,-1]; e=res(best.x); m=2*len(P)
        s.info='%s f=%.0f C=(%.2f %.2f %.2f) цена %.0f точки %.1f пкс, закраины перед %.1f зад %.1f'%(n,f,*s.C,best.cost,np.sqrt(((e[:m]/wp)**2).mean()*2),np.sqrt((e[m:m+24]**2).mean()),np.sqrt((e[m+24:]**2).mean()))
if __name__=='__main__':
    N={'верх зад':(1032,874),'верх перед':(951.5,873),'низ зад':(1031,960),'низ перед':(951,960),'щуп':(991.5,902.5)}
    for f in (1036,1200,1344,1500):
        k=C3('1621',f); print(k.info)
        for x in (1.517,1.70):
            q={a:k.at(p,'x',x) for a,p in N.items()}; print('  x %.3f: длина %.3f, z %.3f…%.3f, y низ %.3f, кромка скоса %.3f, щуп y %.3f z %.3f'%(x,q['верх перед'][2]-q['верх зад'][2],q['верх зад'][2],q['верх перед'][2],(q['низ зад'][1]+q['низ перед'][1])/2,(q['верх зад'][1]+q['верх перед'][1])/2,q['щуп'][1],q['щуп'][2]))
    T={'верх зад':((849.5,836),(980,824)),'датчик':((887.5,942),(1028.5,925)),'скоба верх зад':((883,869),(1021,858)),'скоба верх перед':((944,872),(1082,857)),'горловина центр':((976,989),(1118,965)),'скоба низ зад':((877,973),(1023,953)),'скоба низ перед':((938,973),(1085,951))}
    for f1 in (750,815,930):
        a=C3('1584',f1); b=C3('1619',1344); print(a.info); print(b.info)
        for t,(p,q) in T.items(): X,e=tri((a,p),(b,q)); print('  %-18s'%t,np.round(X,3),e)
        for x in (-1.72,-1.87):
            q=[b.at(p,'x',x) for p in ((980,824),(1146,818),(985,1031),(1155,1029))]; print('   1619 x %.2f: углы (z;y)'%x,[(round(float(v[2]),3),round(float(v[1]),3)) for v in q])
