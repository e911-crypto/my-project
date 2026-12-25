# props.py — уличные предметы городка: подробные модели с фасками (bmesh) и сканы Poly Haven; ось Y вверх, метры
import sys,os; sys.argv=['x','x','x','1']; S=os.environ['S']; sys.path.insert(0,S+'/ph')
src=open(S+'/ph/treelod.py').read(); exec(src[:src.index("L = [p for p")].replace("P = load(n); ",""))
import bmesh, math
from mathutils import Matrix, Vector
OBJ={}; CUR=None; UVW=[]; UVR=np.random.default_rng(3)
def begin(n): global CUR; CUR={}; OBJ[n]=CUR
def put(mat,V,F,smooth=None,N_=None,UV=None):      # грани-многоугольники → треугольники; нормали плоские либо сглаженные до 35°
    CUR.setdefault(mat,[]).append((V,F,N_,UV))
def emit(bm,mat,M=None,ang=35):
    if M is not None: bm.transform(M)
    if all(len(e.link_faces)==2 for e in bm.edges):      # замкнутое тело: нормали наружу; Blender у тонких плит иногда выворачивает их внутрь — проверка по знаку объёма
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); bm.normal_update()
        c0=sum((v.co for v in bm.verts),Vector())/len(bm.verts)
        if sum((f.calc_center_median()-c0).dot(f.normal)*f.calc_area() for f in bm.faces)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
    bmesh.ops.triangulate(bm,faces=bm.faces[:]); bm.normal_update(); V=[];N_=[];F=[]; c=math.cos(math.radians(ang))
    for f in bm.faces:
        i=len(V)
        for l in f.loops:
            n=Vector((0,0,0))
            for g in l.vert.link_faces:
                if g.normal.dot(f.normal)>c: n+=g.normal*g.calc_area()
            n=n.normalized() if n.length>1e-9 else f.normal; V.append(tuple(l.vert.co)); N_.append(tuple(n))
        F.append((i,i+1,i+2))
    bm.free(); V=np.array(V); N_=np.array(N_); CUR.setdefault(mat,[]).append((V,N_,np.array(F)))
    if mat=='wood':
        c=V-V.mean(0); a=np.linalg.eigh(c.T@c)[1][:,-1]; a=a/np.linalg.norm(a); b=np.cross(N_,a); o=UVR.random(2)*7; UVW.append(np.stack([c@a/1.8+o[0],(c*b).sum(1)/1.8+o[1]],1))
def T_(p=(0,0,0),r=(0,0,0)): return Matrix.Translation(p)@Matrix.Rotation(r[1],4,'Y')@Matrix.Rotation(r[0],4,'X')@Matrix.Rotation(r[2],4,'Z')
def box(mat,s,p,r=(0,0,0),b=.004,seg=2):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=s,verts=bm.verts)
    b=min(b,min(s)*.45)
    if b>0: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=b,segments=seg,profile=.7,affect='EDGES')
    emit(bm,mat,T_(p,r),30)
def cyl(mat,r0,r1,h,p,r=(0,0,0),n=20,b=.003,cap=True):   # r0 низ, r1 верх; ось Y
    pr=[(r0,0),(r1,h)]; 
    if b>0 and cap: pr=[(max(r0-b,1e-4),0),(r0,b),(r1,h-b),(max(r1-b,1e-4),h)]
    lathe(mat,pr,p,r,n,cap)
def lathe(mat,pr,p=(0,0,0),r=(0,0,0),n=20,cap=True,ang=38):
    bm=bmesh.new(); R_=[]
    for a in range(n): t=a*math.tau/n; R_.append([bm.verts.new((q[0]*math.cos(t),q[1],q[0]*math.sin(t))) for q in pr])
    for a in range(n):
        A=R_[a];B=R_[(a+1)%n]
        for i in range(len(pr)-1): bm.faces.new((A[i],A[i+1],B[i+1],B[i]))
    if cap: bm.faces.new([R_[a][0] for a in range(n)]); bm.faces.new([R_[a][-1] for a in reversed(range(n))])
    emit(bm,mat,T_(p,r),ang)
def tube(mat,pts,rad,n=12,sq=False,cap=True):
    P=[Vector(p) for p in pts]; bm=bmesh.new(); rings=[]; up=Vector((0,1,0)); pr=None; m=len(P); rr=rad if isinstance(rad,(list,tuple)) else [rad]*m
    for i in range(m):
        d=((P[min(i+1,m-1)]-P[i]).normalized()+(P[i]-P[max(i-1,0)]).normalized()).normalized()
        if pr is None: a=up if abs(d.dot(up))<.95 else Vector((1,0,0)); u=(a-d*a.dot(d)).normalized()
        else: u=(pr-d*pr.dot(d)).normalized()
        pr=u; w=d.cross(u); k=4 if sq else n; of=math.pi/4 if sq else 0; q=rr[i]*(1.41421 if sq else 1); rings.append([bm.verts.new(P[i]+(u*math.cos(of+j*math.tau/k)+w*math.sin(of+j*math.tau/k))*q) for j in range(k)])
    for i in range(m-1):
        for j in range(len(rings[0])): k=(j+1)%len(rings[0]); bm.faces.new((rings[i][j],rings[i][k],rings[i+1][k],rings[i+1][j]))
    if cap: bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    emit(bm,mat,None,40)
def arc(c,r,a0,a1,n,pl='xy'): 
    o=[]
    for i in range(n+1): a=a0+(a1-a0)*i/n; x,y=r*math.cos(a),r*math.sin(a); o.append((c[0]+x,c[1]+y,c[2]) if pl=='xy' else (c[0],c[1]+y,c[2]+x) if pl=='zy' else (c[0]+x,c[1],c[2]+y))
    return o
def bolt(p,r=.012,h=.012,mat='zinc',R_=(0,0,0)): cyl(mat,r,r,h,p,R_,6,.0015); cyl(mat,r*.55,r*.55,h*2.1,p,R_,8,.001)
def prof(mat,pr,L,p,r=(0,0,0),thick=.0008):      # тонкий профиль [(y,z)…], вытянутый по x — профлист, желоб
    bm=bmesh.new(); A=[bm.verts.new((-L/2,q[0],q[1])) for q in pr]; B=[bm.verts.new((L/2,q[0],q[1])) for q in pr]
    for i in range(len(pr)-1): bm.faces.new((A[i],A[i+1],B[i+1],B[i]))
    bm2=bmesh.new(); A=[bm2.verts.new((-L/2,q[0]-thick,q[1])) for q in pr]; B=[bm2.verts.new((L/2,q[0]-thick,q[1])) for q in pr]
    for i in range(len(pr)-1): bm2.faces.new((B[i],B[i+1],A[i+1],A[i]))
    emit(bm,mat,T_(p,r),25); emit(bm2,mat,T_(p,r),25)
def corr(W,pitch=.115,h=.021,top=.05,sl=.012):      # трапеция С-21 по ширине W
    o=[]; z=-W/2
    while z<W/2-1e-6: o+= [(0,z),(0,min(z+pitch-top-2*sl,W/2)),(h,min(z+pitch-top-sl,W/2)),(h,min(z+pitch-sl,W/2))]; z+=pitch
    return [q for i,q in enumerate(o) if i==0 or q!=o[i-1]]+[(0,W/2)]
# ---------- фонари ----------
def lamp(H,arm):
    cyl('concrete',.24,.24,.10,(0,-.03,0),n=28,b=.012); box('steel',(.30,.014,.30),(0,.077,0),b=.002)
    for sx in(-1,1):
        for sz in(-1,1): bolt((sx*.115,.084,sz*.115),.015,.014)
    for a in range(4): box('steel',(.006,.09,.07),(math.cos(a*math.pi/2+.785)*.10,.128,math.sin(a*math.pi/2+.785)*.10),(0,-(a*math.pi/2+.785)+math.pi/2,0),b=.001)
    lathe('steel',[(.084,.084),(.082,.3),(.080,1.3),(.036,H)],n=24); box('steel',(.09,.36,.012),(0,.95,.077),b=.004); cyl('dark',.006,.006,.004,(0,1.09,.083),(math.pi/2,0,0),8,0)
    if arm>0:
        tube('steel',[(0,H-.02,0),(0,H+.12,0)]+[(0,H+.12+.35*math.sin(t),.35*(1-math.cos(t))) for t in np.linspace(.15,1.35,9)]+[(0,H+.524,arm-.42),(0,H+.519,arm-.29)],.030,16); y,z,tl=H+.55,arm,-.10
    else: cyl('steel',.044,.044,.16,(0,H-.03,0),n=18); y,z,tl=H+.15,.20,0.0
    M0=T_((0,y,z),(tl,0,0)); keep=dict(CUR); before={k:len(v) for k,v in CUR.items()}
    box('alu',(.24,.055,.56),(0,0,0),b=.02,seg=4); box('alu',(.20,.028,.40),(0,.036,-.03),b=.010,seg=3)
    for i in range(9): box('alu',(.004,.022,.30),((i-4)*.021,.058,.02),b=.001,seg=1)
    box('dark',(.205,.006,.40),(0,-.028,.05),b=.002); box('led',(.175,.004,.35),(0,-.0325,.05),b=.001); box('alu',(.075,.06,.12),(0,0,-.31),b=.014,seg=3)
    for i in range(4):
        for j in range(8): lathe('lens',[(.012,0),(.0105,-.004),(.006,-.0068),(.0001,-.0078)],(-.0645+i*.043,-.0345,-.11+j*.046),n=8,cap=False)
    for k,v in CUR.items():
        for i in range(before.get(k,0),len(v)): V,N_,F=v[i]; R3=np.array(M0.to_3x3()); v[i]=(V@R3.T+np.array(M0.translation),N_@R3.T,F)
begin('lamp_road'); lamp(7.4,1.25)
begin('lamp_path'); lamp(4.2,0)
# ---------- скамья ----------
begin('bench')
for sx in(-.72,.72):
    tube('cast',[(sx,.012,.27),(sx,.05,.262),(sx,.30,.215),(sx,.405,.20)],.019,12); tube('cast',[(sx,.012,-.30),(sx,.06,-.285),(sx,.30,-.20),(sx,.42,-.165),(sx,.62,-.215),(sx,.86,-.285)],.019,12); tube('cast',[(sx,.395,.235),(sx,.405,.10),(sx,.398,-.05),(sx,.41,-.17)],.017,12); tube('cast',[(sx,.20,.236),(sx,.215,0),(sx,.19,-.235)],.012,10)
    tube('cast',[(sx,.405,.215),(sx,.55,.245),(sx,.635,.20),(sx,.645,.05),(sx,.64,-.12),(sx,.625,-.215)],.016,12); box('wood',(.055,.026,.34),(sx,.668,.02),b=.008)
    for z in(.27,-.30): box('cast',(.09,.010,.09),(sx,.006,z),b=.003); bolt((sx+.028,.010,z+.022),.007,.007); bolt((sx-.028,.010,z-.022),.007,.007)
for i in range(5):
    z=.20-i*.085; y=.427-.012*math.sin(i/4*math.pi); box('wood',(1.80,.036,.072),(0,y,z),(-.02,0,0),b=.006)
    for sx in(-.72,.72): cyl('zinc',.008,.007,.004,(sx,y+.018,z),n=10,b=.001)
for i in range(4): y=.56+i*.088; box('wood',(1.80,.072,.030),(0,y,-.170-(y-.45)*.275),(-.28,0,0),b=.006)
tube('cast',[(-.72,.21,0),(.72,.21,0)],.010,8)
# ---------- урна ----------
begin('bin')
cyl('concrete',.21,.20,.07,(0,0,0),n=28,b=.012); cyl('dark',.03,.03,.10,(0,.07,0),n=12); lathe('bin_paint',[(.150,.13),(.158,.135),(.175,.70),(.182,.715),(.176,.722),(.168,.71),(.150,.16),(.0,.155)],n=32,cap=False)
for i in range(22): a=i*math.tau/22; box('bin_paint',(.022,.50,.005),(math.cos(a)*.1725,.43,math.sin(a)*.1725),(0,-a+math.pi/2,0),b=.0015,seg=1)
for y in(.17,.69): lathe('bin_paint',[(.170+(y-.17)*.02,y-.016),(.181+(y-.17)*.02,y-.012),(.181+(y-.17)*.02,y+.012),(.170+(y-.17)*.02,y+.016)],n=32,cap=False)
for a in(.4,.4+math.tau/3,.4+2*math.tau/3): tube('bin_paint',[(math.cos(a)*.165,.70,math.sin(a)*.165),(math.cos(a)*.165,.86,math.sin(a)*.165)],.007,8)
lathe('bin_paint',[(.215,.855),(.222,.862),(.19,.895),(.10,.922),(.0001,.930)],n=32,cap=False); lathe('bin_paint',[(.0001,.918),(.10,.910),(.19,.884),(.215,.855)],n=32,cap=False); lathe('dark',[(.0001,.62),(.145,.62)],n=24,cap=False)
# ---------- ограда: столб, полотно 2,5 м, калитка ----------
begin("fence_post"); cyl('concrete',.13,.15,.10,(0,-.05,0),n=20,b=.014); cyl('steel',.030,.030,2.32,(0,-.02,0),n=16); lathe('steel',[(.034,2.29),(.035,2.315),(.022,2.338),(.0001,2.345)],n=16,cap=False)
for y in(.22,1.2,2.12): lathe('zinc',[(.030,y-.012),(.034,y-.010),(.034,y+.010),(.030,y+.012)],n=14,cap=False); box('zinc',(.014,.020,.016),(.040,y,0),b=.002)
for s in(-1,1): tube('steel',[(0,2.27,0),(0,2.52,.0),(0,2.62,.17)],.011,8) if s>0 else None
begin('fence_rail'); tube('steel',[(-1.25,2.20,0),(1.25,2.20,0)],.019,12)
for y in(.12,1.18): tube('zinc',[(-1.25,y,.012),(1.25,y,.012)],.0022,5,cap=False)
for i,(y,z) in enumerate(((2.40,.0),(2.52,.0),(2.61,.155))): 
    tube('zinc',[(-1.25+j*.3125,y-.006*math.sin(j/8*math.pi),z) for j in range(9)],.0016,4,cap=False)
    for j in range(16): x=-1.17+j*.156; a=j*1.9; tube('zinc',[(x-.006,y+.014*math.cos(a),z+.014*math.sin(a)),(x+.006,y-.014*math.cos(a),z-.014*math.sin(a))],.0012,3,cap=False); tube('zinc',[(x+.006,y+.014*math.sin(a),z-.014*math.cos(a)),(x-.004,y-.014*math.sin(a),z+.014*math.cos(a))],.0012,3,cap=False)
# ---------- контейнер ТБО 1,1 м³ ----------
begin('waste_bin')
def ring(mat,secs,p=(0,0,0),r=.05,n=5,cap=True):
    bm=bmesh.new(); R_=[]
    for (y,w,d) in secs:
        q=[]
        for (sx,sz,a0) in((1,1,0),(-1,1,math.pi/2),(-1,-1,math.pi),(1,-1,1.5*math.pi)):
            for i in range(n+1): a=a0+i/n*math.pi/2; q.append(bm.verts.new((sx*(w/2-r)+r*math.cos(a),y,sz*(d/2-r)+r*math.sin(a))))
        R_.append(q)
    for i in range(len(R_)-1):
        for j in range(len(R_[0])): k=(j+1)%len(R_[0]); bm.faces.new((R_[i][k],R_[i][j],R_[i+1][j],R_[i+1][k]))
    if cap: bm.faces.new(R_[0])
    emit(bm,mat,T_(p),38)
ring('waste_paint',[(.20,1.06,.76),(.24,1.10,.80),(.62,1.20,.90),(1.02,1.27,.98),(1.03,1.34,1.05),(1.09,1.34,1.05),(1.09,1.25,.96),(.30,1.08,.78)])
for x in(-.36,-.12,.12,.36):
    for sz in(-1,1): box('waste_paint',(.05,.72,.022),(x,.63,sz*(.452)),(sz*-.113,0,0),b=.008)
for i,z in enumerate(np.linspace(-.5,.5,2)): pass
P_=[(1.095+.20*math.sin(t),-.545*math.cos(t)) for t in np.linspace(.02,math.pi-.02,17)]; prof('waste_lid',P_,1.36,(0,0,0),thick=.012)
for sx in(-.68,.68):
    bm=bmesh.new(); v=[bm.verts.new((sx,q[0],q[1])) for q in P_]; bm.faces.new(v if sx>0 else v[::-1]); emit(bm,'waste_lid')
    cyl('zinc',.022,.022,.11,(sx+(.0 if sx>0 else -.0),.98,0),(0,0,-math.copysign(math.pi/2,sx)),14); tube('dark',[(sx*.96,.86,-.30),(sx*1.03,.86,-.28),(sx*1.03,.86,.28),(sx*.96,.86,.30)],.012,8)
box('waste_lid',(.50,.03,.05),(0,1.13,.56),b=.010)
for sx in(-.43,.43):
    for sz in(-.29,.29): box('zinc',(.10,.012,.10),(sx,.195,sz),b=.002); box('zinc',(.006,.11,.06),(sx-.026,.14,sz+.01),b=.001); box('zinc',(.006,.11,.06),(sx+.026,.14,sz+.01),b=.001); lathe('rubber',[(.055,-.02),(.088,-.017),(.095,-.008),(.095,.008),(.088,.017),(.055,.02)],(sx,.095,sz+.02),(0,0,math.pi/2),20,cap=True)
box('white',(.36,.16,.002),(0,.66,.468),(-.113,0,0),b=0)
# ---------- навес ограждения площадки ТБО: стойки и профлист ----------
begin('screen')      # секция 2,0 м, лицо в +z
for x in(-1.0,1.0): box('steel',(.06,2.0,.06),(x,1.0,0),b=.006)
for y in(.25,1.80): box('steel',(2.0,.04,.03),(0,y,.02),b=.004)
bm=None; pr=corr(2.0); PV=[(q[0],q[1]) for q in pr]
prof('sheet_green',PV,1.75,(0,1.02,-.035),(0,0,0)); V,N_,F=CUR['sheet_green'][0]
def turn(k,i): V,N_,F=CUR[k][i]; V=V-np.array([0,1.02,-.035]); CUR[k][i]=(np.stack([V[:,2],V[:,0]+1.02,V[:,1]-.035-.0],1),np.stack([N_[:,2],N_[:,0],N_[:,1]],1),F)
turn('sheet_green',0); turn('sheet_green',1); box('steel',(2.06,.03,.075),(0,1.91,-.025),b=.004)
# ---------- остановка ----------
begin('shelter')     # 4,2 × 1,55, вход в −z… лицо в +z
W,Dp,Hh=4.2,1.55,2.45
for x in(-W/2+.05,0,W/2-.05): box('frame',(.08,Hh,.08),(x,Hh/2,-Dp/2+.05),b=.006); box('frame',(.06,.10,Dp),(x,Hh+.02,0),b=.006); box('steel',(.16,.010,.16),(x,.005,-Dp/2+.05),b=.002); [bolt((x+a*.055,.010,-Dp/2+.05+b_*.055),.009,.009) for a in(-1,1) for b_ in(-1,1)]
for x in(-W/2+.05,W/2-.05): box('frame',(.08,Hh,.08),(x,Hh/2,Dp/2-.18),b=.006); box('frame',(.05,.05,Dp-.30),(x,.30,-.06),b=.005); box('frame',(.05,.05,Dp-.30),(x,2.15,-.06),b=.005); box('glass',(.010,1.78,Dp-.34),(x,1.225,-.06),b=.001,seg=1)
for y in(.30,2.15): box('frame',(W-.15,.05,.05),(0,y,-Dp/2+.05),b=.005)
for i in range(4): box('glass',(W/4-.06,1.78,.010),((i-1.5)*(W/4-.02),1.225,-Dp/2+.05),b=.001,seg=1)
for z in(-Dp/2+.02,0,Dp/2-.02): box('frame',(W+.1,.05,.04),(0,Hh+.09,z),b=.004)
prof('sheet_blue',[(q[0],q[1]) for q in corr(W+.3)],Dp+.35,(0,Hh+.118,.03),(0,math.pi/2,0)); box('frame',(W+.32,.16,.012),(0,Hh+.10,Dp/2+.20),b=.003); box('frame',(W+.32,.10,.012),(0,Hh+.09,-Dp/2-.14),b=.003)
for sx in(-1,1): box('frame',(.012,.13,Dp+.35),(sx*(W/2+.155),Hh+.10,.03),b=.003)
for i in range(4): box('wood',(W-1.5,.034,.082),(-.35,.455,-.60+i*.094),b=.006)
for x in(-1.6,-.35,.9): box('frame',(.05,.43,.05),(x,.22,-.46),b=.005); box('frame',(.05,.04,.40),(x,.425,-.46),b=.005)
box('alu',(.62,.90,.03),(1.62,1.35,-Dp/2+.10),b=.006); box('led_dim',(1.1,.03,.10),(0,Hh-.03,0),b=.006)
# ---------- курительный навес ----------
begin('smoke')
W,Dp,Hh=3.2,2.2,2.40
for sx in(-1,1):
    for sz in(-1,1): box('frame',(.08,Hh,.08),(sx*(W/2-.05),Hh/2,sz*(Dp/2-.05)),b=.006); box('steel',(.16,.010,.16),(sx*(W/2-.05),.005,sz*(Dp/2-.05)),b=.002)
    box('frame',(.06,.10,Dp+.2),(sx*(W/2-.05),Hh+.05,0),b=.005)
for z in(-Dp/2,0,Dp/2): box('frame',(W+.2,.05,.05),(0,Hh+.125,z),b=.004)
prof('sheet_blue',corr(W+.5),Dp+.5,(0,Hh+.155,0),(0,math.pi/2,0))
for s in(-1,1): box('frame',(W+.52,.12,.012),(0,Hh+.13,s*(Dp/2+.25)),b=.003); box('frame',(.012,.12,Dp+.5),(s*(W/2+.255),Hh+.13,0),b=.003)
for y in(.35,1.95): box('frame',(W-.15,.05,.05),(0,y,-Dp/2+.05),b=.005)
for i in range(3): box('glass',((W-.2)/3-.03,1.55,.010),((i-1)*(W-.2)/3,1.15,-Dp/2+.05),b=.001,seg=1)
for sx in(-1,1):
    for i in range(3): box('wood',(.082,.034,1.55),(sx*(W/2-.20-i*.094),.455,-.05),b=.006)
    for z in(-.62,.52): box('frame',(.30,.04,.05),(sx*(W/2-.29),.425,z),b=.005); box('frame',(.05,.42,.05),(sx*(W/2-.29),.21,z),b=.005)
cyl('steel',.14,.14,.62,(0,.02,.0),n=24,b=.006); lathe('dark',[(.150,.62),(.150,.66),(.125,.665),(.120,.635),(.0001,.632)],n=24,cap=False); lathe('sand',[(.0001,.652),(.122,.650)],n=24,cap=False)
# ---------- беседка ----------
begin('gazebo')
R0=2.35
for i in range(6):
    a=i*math.tau/6; b_=a+math.tau/12; x,z=math.cos(a)*R0,math.sin(a)*R0; box('wood',(.12,2.35,.12),(x,1.25,z),(0,-a,0),b=.010); box('steel',(.15,.08,.15),(x,.06,z),(0,-a,0),b=.003)
    mx,mz=math.cos(b_)*R0*.866,math.sin(b_)*R0*.866; ry=-b_+math.pi/2; box('wood',(R0+.05,.14,.06),(mx,2.40,mz),(0,ry,0),b=.006)
    for sg in(-1,1):
        tx,tz=-math.sin(b_)*sg,math.cos(b_)*sg; tube('wood',[(mx+tx*(R0/2-.07),1.95,mz+tz*(R0/2-.07)),(mx+tx*(R0/2-.42),2.33,mz+tz*(R0/2-.42))],.030,4,sq=True)
    if i!=4:
        box('wood',(R0-.12,.045,.10),(mx,.92,mz),(0,ry,0),b=.008); box('wood',(R0-.12,.045,.06),(mx,.22,mz),(0,ry,0),b=.006)
        for j in range(11): t=(j-5)*.19; box('wood',(.07,.66,.022),(mx-math.sin(b_)*t,.56,mz+math.cos(b_)*t),(0,ry,0),b=.004)
        k=.80
        for q in range(3): box('wood',((R0*(k-q*.045))*.92,.032,.092),(math.cos(b_)*R0*.866*(k-q*.052),.46,math.sin(b_)*R0*.866*(k-q*.052)),(0,ry,0),b=.005)
        for sg in(-.7,.7): box('wood',(.06,.44,.24),(math.cos(b_)*R0*.866*.745-math.sin(b_)*sg,.22,math.sin(b_)*R0*.866*.745+math.cos(b_)*sg),(0,ry,0),b=.005)
    # кровля: скат из гибкой черепицы рядами, стропила
    e=R0+.42; A=Vector((math.cos(a)*e,2.36,math.sin(a)*e)); B_=Vector((math.cos(a+math.tau/6)*e,2.36,math.sin(a+math.tau/6)*e)); C=Vector((0,3.62,0)); tube('wood',[tuple(A*.99+Vector((0,-.03,0))),(0,3.55,0)],.034,4,sq=True); rows=13
    for q in range(rows):
        t0,t1=q/rows,min(1,(q+1.12)/rows); n_=(B_-A).cross(C-A).normalized(); n_=n_ if n_.y>0 else -n_; P0=[A.lerp(C,t0)+n_*.020,B_.lerp(C,t0)+n_*.020,B_.lerp(C,t1)+n_*.007,A.lerp(C,t1)+n_*.007]; bm=bmesh.new(); vs=[bm.verts.new(p) for p in P0]; lo=[bm.verts.new(p-n_*.011) for p in P0[:2]]; f=bm.faces.new(vs); f.normal_update(); 
        if f.normal.dot(n_)<0: f.normal_flip()
        bm.faces.new((lo[0],lo[1],vs[1],vs[0])); emit(bm,'shingle')
    bm=bmesh.new(); vs=[bm.verts.new(p) for p in(A-Vector((0,.0,0)),B_,C-Vector((0,.02,0)))]; f=bm.faces.new(vs); f.normal_update(); 
    if f.normal.y>0: f.normal_flip()
    emit(bm,'wood')
cyl('wood',.62,.62,.045,(0,.76,0),n=36,b=.010); cyl('wood',.07,.07,.74,(0,.02,0),n=16); cyl('wood',.30,.30,.04,(0,.02,0),n=24); lathe('shingle',[(.20,3.58),(.12,3.66),(.0001,3.72)],n=12,cap=False)
# ---------- указатель, пожарный щит ----------
begin('post_sign'); cyl('concrete',.12,.12,.06,(0,-.02,0),n=20,b=.010); cyl('steel',.030,.030,2.75,(0,0,0),n=16); lathe('steel',[(.033,2.74),(.033,2.765),(.0001,2.785)],n=16,cap=False)
begin('fire_shield')
for x in(-.62,.62): box('red',(.05,2.05,.05),(x,1.02,-.035),b=.005)
box('red',(1.34,1.02,.022),(0,1.44,0),b=.004); box('white',(1.24,.92,.002),(0,1.44,.012),b=0); box('red',(1.12,.80,.003),(0,1.43,.0135),b=0)
tube('wood',[(-.45,1.05,.045),(-.45,1.80,.045)],.015,10); box('red',(.012,.16,.16),(-.45,1.74,.05),b=.003); tube('steel',[(-.30,1.02,.04),(-.30,1.84,.04)],.009,8); tube('steel',[(-.30,1.80,.04),(-.24,1.83,.04),(-.23,1.76,.04)],.007,8)
tube('wood',[(-.14,1.30,.045),(-.14,1.85,.045)],.016,10); box('steel',(.20,.27,.004),(-.14,1.16,.045),b=.0015); tube('red',[(.02,1.04,.045),(.02,1.80,.045)],.011,8); tube('steel',[(.02,1.80,.045),(.02,1.86,.045)],[.010,.002],8)
for x in(.24,.48): lathe('red',[(.0001,1.02),(.02,1.05),(.125,1.30),(.130,1.305),(.122,1.30),(.0001,1.08)],(x-.0,0,.14),n=24,cap=False); tube('steel',[(x-.12,1.31,.14),(x,1.45,.13),(x+.12,1.31,.14)],.004,6)
box('red',(.95,.62,.60),(1.35,.33,.08),b=.010); box('red',(1.0,.045,.66),(1.35,.665,.09),(.05,0,0),b=.008); box('dark',(.10,.02,.05),(1.35,.60,.40),b=.004)

# ---------- колесоотбойник, столбик, турникет, вазон, табличка ----------
begin('wheel_stop')
bm=bmesh.new(); pr=[(-.075,0),(-.075,.045),(-.045,.10),(.045,.10),(.075,.045),(.075,0)]; A=[bm.verts.new((-.875,q[1],q[0])) for q in pr]; B_=[bm.verts.new((.875,q[1],q[0])) for q in pr]
for i in range(5): bm.faces.new((A[i],A[i+1],B_[i+1],B_[i]))      # гранями наружу
bm.faces.new(A); bm.faces.new(B_[::-1]); emit(bm,'rubber')
for x in(-.62,-.21,.21,.62):
    for s_ in(-1,1): box('yellow',(.16,.052,.003),(x,.0735,s_*.0615),(-s_*.503,0,0),b=0)
for x in(-.7,0,.7): cyl('zinc',.014,.014,.006,(x,.098,0),n=10,b=.001)
begin('bollard'); cyl('steel',.10,.10,.012,(0,0,0),n=20,b=.002); cyl('yellow',.057,.057,.95,(0,.01,0),n=22,b=.012)
for y in(.28,.62): cyl('dark',.0578,.0578,.12,(0,y,0),n=22,b=0)
begin('turnstile')
box('stainless',(.30,.98,.24),(-.62,.49,0),b=.018,seg=3); box('dark',(.27,.012,.21),(-.62,.986,0),b=.004); box('stainless',(.10,.14,.14),(-.45,.88,0),b=.02,seg=3)
for a in range(3):
    t=a*math.tau/3+math.pi/2; d=(math.cos(.61)*1.0,math.sin(t)*.62,math.cos(t)*.62) if False else None
    ax=Vector((1,-.0,0)); q=Vector((0,math.sin(t),math.cos(t))); v=(ax*.62+q*.78).normalized() if a else Vector((1,0,0)); p0=Vector((-.41,.88,0)); tube('stainless',[tuple(p0),tuple(p0+v*.50)],.018,12)
for z in(-.75,.75): tube('stainless',[(.42,0,z),(.42,1.02,z)],.021,12)
tube('stainless',[(.42,1.02,-.75),(.42,1.02,.75)],.021,12); tube('stainless',[(.42,.55,-.75),(.42,.55,.75)],.016,10); tube('stainless',[(-.62,0,-.75),(-.62,1.02,-.75),(-.62,1.02,-.12)],.021,12); tube('stainless',[(-.62,0,.75),(-.62,1.02,.75),(-.62,1.02,.12)],.021,12)
box('led_green',(.05,.05,.004),(-.62,.93,.121),b=.001); box('dark',(.09,.13,.02),(-.62,.80,.125),b=.004)
begin('tub'); lathe('concrete',[(.22,0),(.24,.02),(.32,.46),(.345,.47),(.345,.53),(.33,.54),(.295,.54),(.285,.50),(.0001,.50)],n=40); lathe('soil',[(.0001,.51),(.287,.505)],n=28,cap=False)
begin('ac_bracket')
for x in(-.30,.30): box('frame',(.03,.03,.42),(x,-.33,-.02),b=.002); box('frame',(.03,.42,.03),(x,-.15,-.225),b=.002); tube('frame',[(x,-.33,.14),(x,-.02-.40,-.22)],.012,4,sq=True)
tube('white',[(.40,-.18,-.02),(.47,-.18,-.10),(.47,-.18,-.24)],.016,8); tube('white',[(.40,-.10,-.02),(.45,-.10,-.10),(.45,-.10,-.24)],.022,8)
# ---------- сканы ----------
def scan(name,src,node,tri,scl=1.0):
    for p in load(src):
        if p['node']!=node and node!='*': continue
        v,n_,uv,f=dec(p['v'],p['n'],p['uv'],p['f'],min(1,tri/len(p['f']))); n_=n_/np.maximum(np.linalg.norm(n_,axis=1,keepdims=True),1e-6); SC.setdefault(name,[]).append((p['mat'],v*scl,n_,uv,None,f))
SC={}
scan('ac_l0','exterior_aircon_unit','*',2600); scan('cam','security_camera_01','*',2500); scan('walllamp','industrial_wall_lamp','*',1600); scan('ubox1','utility_box_01','*',2400); scan('ubox2','utility_box_02','*',3000); scan('manhole','water_manhole_cover','*',3000); scan('picnic','wooden_picnic_table','*',3500); scan('barrier','concrete_road_barrier','*',2600)
import json; js=json.load(open(D+'exterior_aircon_unit/exterior_aircon_unit.gltf')); print([n['name'] for n in js['nodes']])
SC['ac_l0']=[q for q in SC['ac_l0']][:2]
ac=np.concatenate([q[1] for q in SC['ac_l0']]); o_=np.array([(ac[:,0].max()+ac[:,0].min())/2,(ac[:,1].max()+ac[:,1].min())/2,(ac[:,2].max()+ac[:,2].min())/2]); SC['ac_l0']=[(q[0],q[1]-o_)+q[2:] for q in SC['ac_l0']]      # центр блока
M={}; wi=0
for n,d in OBJ.items():
    pr=[]
    for mat,L in d.items():
        V=np.concatenate([q[0] for q in L]); N_=np.concatenate([q[1] for q in L]); o=0; F=[]
        for q in L: F.append(np.asarray(q[2])+o); o+=len(q[0])
        F=np.concatenate(F); UV=None
        if mat=='wood': UV=np.concatenate(UVW[wi:wi+len(L)]); wi+=len(L)
        k=np.round(np.column_stack([V*2e4,N_*200]+([UV*3e3] if UV is not None else []))).astype(np.int64); _,ix,inv=np.unique(k,axis=0,return_index=True,return_inverse=True); pr.append((mat,V[ix],N_[ix],UV[ix] if UV is not None else None,None,inv.reshape(-1)[F]))
    M[n]=pr; vv=np.concatenate([q[1] for q in pr]); print(n,'тр',sum(len(q[5]) for q in pr),'габарит',(vv.max(0)-vv.min(0)).round(2),'низ',vv[:,1].min().round(3),[q[0] for q in pr])
for n,pr in SC.items(): M['s_'+n]=pr; vv=np.concatenate([q[1] for q in pr]); print('s_'+n,'тр',sum(len(q[5]) for q in pr),'габарит',(vv.max(0)-vv.min(0)).round(2),vv.min(0).round(2),[q[0] for q in pr])
glbw.write(O+'props.glb',M); print(os.path.getsize(O+'props.glb')//1024,'КБ')
