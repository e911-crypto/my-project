"""overlay.py <blend> <объект> <префикс> — глубина и нормали лучами в трёх видах (план, бок слева, изометрия рис. 441), контуры поверх листов; масса по оболочкам"""
import bpy, os, sys, numpy as np, time
from mathutils import Vector
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); REF=os.path.join(HERE,'ref')
t0=time.time(); bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); o=bpy.data.objects[sys.argv[2]]; me=o.data; pre=sys.argv[3]
# ---- масса по оболочкам
n=len(me.vertices); C=np.empty(n*3); me.vertices.foreach_get('co',C); C=C.reshape(-1,3); E=np.empty(len(me.edges)*2,int); me.edges.foreach_get('vertices',E); E=E.reshape(-1,2)
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
k,lab=connected_components(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(n,n)),directed=False)
me.calc_loop_triangles(); T=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('vertices',T); T=T.reshape(-1,3); a,b,c=C[T[:,0]],C[T[:,1]],C[T[:,2]]
vol=np.bincount(lab[T[:,0]],np.einsum('ij,ij->i',a,np.cross(b,c))/6,k); lo=np.full((k,3),9.); hi=np.full((k,3),-9.); np.minimum.at(lo,lab,C); np.maximum.at(hi,lab,C); cnt=np.bincount(lab,minlength=k)
print("оболочек %d, сумма %.4f м³; самые большие:"%(k,vol.sum()))
for i in np.argsort(-np.abs(vol))[:34]: print("   %.4f м³ %5.0f кг | x %.3f…%.3f y %.3f…%.3f z %.3f…%.3f | %d"%(vol[i],vol[i]*7850,lo[i,0],hi[i,0],lo[i,2],hi[i,2],-hi[i,1],-lo[i,1],cnt[i]))
bad=np.zeros(len(E),int); fe=np.array([len(p.edge_keys) for p in me.polygons]).sum(); print("рёбер %d, полурёбер граней %d → незамкнутость %d"%(len(E),fe,2*len(E)-fe))
# ---- лучи
def scan(U,V,org,ru,rv,d,far=12.):
    H=np.full((len(V),len(U)),np.nan,np.float32); N=np.zeros((len(V),len(U),3),np.float32); d=Vector(d)
    for j,v in enumerate(V):
        for i,u in enumerate(U):
            p=org+ru*u+rv*v; ok,l,nn,_=o.ray_cast(p-d*far,d)
            if ok: H[j,i]=(l-p).dot(d); N[j,i]=nn
    return H,N
def edges(H,N,dz=0.012,cs=0.88):
    S=np.where(np.isnan(H),50.,H); e=np.zeros(H.shape,bool); e[:,1:]|=np.abs(np.diff(S,axis=1))>dz; e[1:]|=np.abs(np.diff(S,axis=0))>dz
    m=~np.isnan(H)                                                  # нормали сравнивать только там, где оба пиксела на модели: у фона нормаль нулевая, и весь фон закрашивался (22.12.2026)
    e[:,1:]|=(np.einsum('ijk,ijk->ij',N[:,1:],N[:,:-1])<cs)&m[:,1:]&m[:,:-1]; e[1:]|=(np.einsum('ijk,ijk->ij',N[1:],N[:-1])<cs)&m[1:]&m[:-1]; return e
from scipy.ndimage import distance_transform_edt as EDT, binary_dilation as DIL
def fit(bg,H,ppm,tag):
    """силуэт модели → ближайшая чёрная точка листа, мм (в плотных местах листа совпадение может быть случайным)"""
    m=~np.isnan(H); e=m&~(np.pad(m,1)[:-2,1:-1]&np.pad(m,1)[2:,1:-1]&np.pad(m,1)[1:-1,:-2]&np.pad(m,1)[1:-1,2:]); d=EDT(np.array(bg)>128)[e]*1000/ppm
    print("  совпадение %-22s точек %d | медиана %.0f мм, 75%% %.0f мм, 90%% %.0f мм, в пределах 20 мм — %.0f %%"%(tag,e.sum(),np.median(d),np.percentile(d,75),np.percentile(d,90),100*(d<=20).mean()),flush=True)
def over(bg,e,out,rot=None,crop=None):
    a=np.array(bg).astype(float); a=np.stack([140+a*.45]*3,-1); a[e]=(20,60,235); q=Image.fromarray(a.clip(0,255).astype(np.uint8)); q=q.crop(crop) if crop else q; q=q.transpose(rot) if rot else q; q.save(out); print(out,q.size,"%.0f c"%(time.time()-t0),flush=True)
K,C0=243.8,542.3; s=1.0; pv=Image.open(os.path.join(REF,'p208_9JY03222.png')).convert('L')
def bgcrop(im,b): q=im.crop(b); return q.resize((int(q.width*s),int(q.height*s)),Image.LANCZOS)
b=(130,370,955,2340); bg=bgcrop(pv,b); U=[(b[0]+(i+.5)/s-C0)/K for i in range(bg.width)]; V=[-2.01+(b[1]+(j+.5)/s-607.24)/K for j in range(bg.height)]
H,N=scan(U,V,Vector((0,0,0)),Vector((1,0,0)),Vector((0,-1,0)),(0,0,-1)); fit(bg,H,K*s,'план, стр. 208'); over(bg,edges(H,N),pre+'plan.png',Image.ROTATE_90)
b=(1290,370,1900,2340); bg=bgcrop(pv,b); U=[2.37-(b[0]+(i+.5)/s-1494.27)/K for i in range(bg.width)]; V=[-2.01+(b[1]+(j+.5)/s-607.24)/K for j in range(bg.height)]
H,N=scan(U,V,Vector((0,0,0)),Vector((0,0,1)),Vector((0,-1,0)),(-1,0,0)); fit(bg,H,K*s,'бок, стр. 208'); over(bg,edges(H,N),pre+'left.png',Image.ROTATE_270)
fv=Image.open(os.path.join(REF,'p159_9JY03190.png')).convert('L'); b=(26,1543,640,2150); s=1.8; bg=bgcrop(fv,b); U=[(b[0]+(i+.5)/s-147)/257. for i in range(bg.width)]; V=[3.135-(b[1]+(j+.5)/s-1560.5)/257. for j in range(bg.height)]   # стр. 159, вид спереди: левый борт справа
H,N=scan(U,V,Vector((0,0,0)),Vector((1,0,0)),Vector((0,0,1)),(0,1,0)); fit(bg,H,257*s,'спереди, стр. 159'); over(bg,edges(H,N),pre+'front.png')
# изометрия: пиксель (px,py) → точка плоскости взгляда
from isofit import s as S3; im=Image.open(os.path.join(REF,'fig441.png')).convert('L'); s=1.3; b=(15,140,1165,1040); bg=bgcrop(im,b); sc,u0,v0=S3; r3=np.sqrt(3); f=np.sqrt(2/3)
ru=Vector((1,1,0)).normalized(); up=Vector((-1,1,2)).normalized(); d=Vector((-1,1,-1)).normalized(); k_=sc/f          # в изометрии рисунка 1 м вдоль оси = sc пкс, в проекции — f
U=[(b[0]+(i+.5)/s-u0)/k_ for i in range(bg.width)]; V=[-(b[1]+(j+.5)/s-v0)/k_ for j in range(bg.height)]
H,N=scan(U,V,Vector((0,0,0)),ru,up,d); fit(bg,H,sc*s,'рис. 441'); over(bg,edges(H,N,0.012,0.86),pre+'441.png'); np.savez_compressed(pre+'iso.npz',H=H,N=N)
L=np.array([0.35,-0.55,0.75]); L/=np.linalg.norm(L); g=np.where(np.isnan(H),255,(95+150*np.clip(N@L,0,1))); g[edges(H,N,0.02,0.80)&~np.isnan(H)]*=0.55
cl=Image.fromarray(g.astype(np.uint8)); fg=bgcrop(im,b); w=Image.new('L',(cl.width+fg.width+20,cl.height),255); w.paste(fg,(0,0)); w.paste(cl,(fg.width+20,0)); w.save(pre+'pair441.png'); print("готово %.0f c"%(time.time()-t0))
