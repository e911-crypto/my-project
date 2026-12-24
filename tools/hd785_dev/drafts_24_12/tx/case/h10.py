import bpy,re,numpy as np,hd785_tx_case as C
n=lambda s: float(s.replace("−","-").replace(",",".").replace("+","").strip())
AX={"+w":(0,0,1),"-w":(0,0,-1),"-v":(0,-1,0),"-u":(-1,0,0)}
for ln in open("docs/measure/tx_ctrl.md"):
    c=[x.strip() for x in ln.split("|")]
    if len(c)<9 or c[1] not in ("корпус","задний корпус"): continue
    try: p=np.array([n(c[3]),n(c[4]),n(c[5])])
    except ValueError: continue
    a=np.array(AX[c[6].replace("−","-")],float); d=float(c[7].split("×")[0].replace(",","."))/2; L=float(c[7].split("×")[1].split()[0].replace(",","."))
    f=(lambda q:C.case_field(q,ch=True)) if c[1]=="корпус" else C.rear_field
    t=np.arange(-30,45,.5); l=f(p+t[:,None]*a); s=t[l<0]; x=np.cross(a,[.3,.5,.8]); x/=np.linalg.norm(x); y=np.cross(a,x); th=np.radians(np.arange(0,360,30))
    W=[max(f(np.array([p+a*k+(d+2.5)*(np.cos(q)*x+np.sin(q)*y) for q in th]))) for k in (3,L*.5,L-2)]
    # радиус плоской бобышки: до какого r на глубине 2 мм есть металл
    rb=[r for r in range(5,30) if (f(np.array([p+a*2+r*(np.cos(q)*x+np.sin(q)*y) for q in th]))<0).all()]
    print("%-13s %-34s (%6.1f %6.1f %6.1f) %s лицо металла %s | стенка 2,5 мм на 3/½/дне: %s | r площадки %s"%(c[1],c[2][:34],*p,c[6],("%.1f…%.1f"%(s[0],s[-1]) if len(s) else "НЕТ"),["ok" if w<0 else "%.1f"%w for w in W],rb[-1] if rb else "—"))
