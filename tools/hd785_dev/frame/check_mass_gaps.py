"""check_mass_gaps.py <blend> <рама> — масса по оболочкам (полости вычитаются), незамкнутость, зазор каждой позиции каталога до рамы и до соседей"""
import bpy, sys, numpy as np, time
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.spatial import cKDTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); w=bpy.data.objects[sys.argv[2]]
def arr(o):
    me=o.data; n=len(me.vertices); C=np.empty(n*3); me.vertices.foreach_get('co',C); C=C.reshape(-1,3); M=np.array(o.matrix_world); C=C@M[:3,:3].T+M[:3,3]
    me.calc_loop_triangles(); T=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('vertices',T); return C,T.reshape(-1,3)
C,T=arr(w); n=len(C); E=np.r_[T[:,:2],T[:,1:],T[:,[2,0]]]; k,lab=connected_components(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(n,n)),directed=False)
S=np.sort(E,1); u,cn=np.unique(S,axis=0,return_counts=True); print("открытых рёбер (после триангуляции): %d"%(cn!=2).sum())
a,b,c=C[T[:,0]],C[T[:,1]],C[T[:,2]]; vol=np.bincount(lab[T[:,0]],np.einsum('ij,ij->i',a,np.cross(b,c))/6,k)
lo=np.full((k,3),9.); hi=np.full((k,3),-9.); np.minimum.at(lo,lab,C); np.maximum.at(hi,lab,C); cnt=np.bincount(lab,minlength=k)
G={}
def g(i):
    x0,x1,y0,y1,z0,z1=lo[i,0],hi[i,0],lo[i,2],hi[i,2],-hi[i,1],-lo[i,1]; m=max(abs(x0),abs(x1))
    if cnt[i]>100000: return "литьё башни" if z1>3 else ("литьё хвоста" if z0<-2 else "литьё живота")
    if cnt[i]>8000 and z0<-1.4 and z1<-1.4: return "литьё хвоста, полость" 
    if cnt[i]>8000 and y0<1.5 and -1<z0<0.2 and z1<0: return "литьё живота, полость"
    if cnt[i]>15000: return "уши B / C, вилки тяг"
    if z1<=1.87 and z0<-1.4: return "короб сзади"
    if z0>3.2 and m<0.86: return "короб спереди"
    if z0>4.2: return "стойки, бампер, пьедесталы"
    return "прочее"
for i in range(k): q=G.setdefault(g(i),[0,0.0]); q[0]+=1; q[1]+=vol[i]
for n_,(m,v) in sorted(G.items(),key=lambda q:-abs(q[1][1])): print("  %-28s %3d тел  %+.4f м³ %+6.0f кг"%(n_,m,v,v*7850))
print("  сумма по знаку оболочек: %.4f м³ = %.0f кг"%(vol.sum(),vol.sum()*7850))
# ---- зазоры: точки по треугольникам рамы и вершины деталей
def pts(C,T,h=0.012):
    a,b,c=C[T[:,0]],C[T[:,1]],C[T[:,2]]; A=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2; m=np.minimum(np.ceil(A/(h*h)).astype(int),20000); i=np.repeat(np.arange(len(T)),m); r=np.random.default_rng(1).random((len(i),2)); s=r.sum(1)>1; r[s]=1-r[s]; return np.r_[C,a[i]+(b-a)[i]*r[:,:1]+(c-a)[i]*r[:,1:]]
F=cKDTree(pts(C,T)); L=[o for o in bpy.data.objects if o.type=='MESH' and '@' in o.name and o!=w]; P=[pts(*arr(o),h=0.006) for o in L]; Kt=[cKDTree(p) for p in P]; box=np.array([np.r_[p.min(0),p.max(0)] for p in P]); D=[float(F.query(p)[0].min()) for p in P]
par=list(range(len(L)+1)); 
def fd(i):
    while par[i]!=i: i=par[i]
    return i
for i in range(len(L)):
    if D[i]<0.012: par[fd(i)]=fd(len(L))
for i in range(len(L)):
    for j in range(i+1,len(L)):
        if (box[i,:3]<=box[j,3:]+.006).all() and (box[j,:3]<=box[i,3:]+.006).all() and fd(i)!=fd(j) and Kt[i].query(P[j])[0].min()<0.006: par[fd(i)]=fd(j)
H=[i for i in range(len(L)) if fd(i)!=fd(len(L))]; print("позиций %d, не связаны с рамой ни прямо, ни через соседей: %d"%(len(L),len(H)))
for i in H: c0=(box[i,:3]+box[i,3:])/2; print("   %-46s x %+.3f y %.3f z %+.3f | до рамы %.0f мм"%(L[i].name[:46],c0[0],c0[2],-c0[1],1000*D[i]))
print("кронштейны 118002: зазор до рамы, мм:",[(L[i].name.split('@')[1],round(1000*D[i],1)) for i in range(len(L)) if L[i].name.startswith('bracket@')])
