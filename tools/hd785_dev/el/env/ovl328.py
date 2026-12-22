"""Наложение силуэта узла на листы стр. 328 (C4H15020): ovl328.py файл.blend L|B выход.png x0,y0,x1,y1(пкс листа) масштаб — вид слева (x вправо назад, y вверх) или сзади (z влево: левый борт слева). Оси двигателя."""
import bpy,sys,os,numpy as np; sys.path.insert(0,(__import__("os").path.abspath(__file__+"/../../../../..")+"/tools/blender")); from PIL import Image,ImageDraw; import hd785_engine_pose as EP, math, re
f,w,out,box,k=sys.argv[1:6]; box=tuple(map(int,box.split(","))); k=float(k); sk=re.compile(os.environ.get("SKIP","$^"))
bpy.ops.wm.open_mainfile(filepath=f); D=(__import__("os").environ["HD785_WORK"]+"/eng3/"); S,C=math.sin(math.radians(5.07)),math.cos(math.radians(5.07)); Y0,Z0=1.829,3.104
im=Image.open(D+("oL.png" if w=="L" else "oB.png")).convert("RGB"); L=Image.new("RGB",im.size,(255,255,255)); dr=ImageDraw.Draw(L)
ox,oy,s=(818,472,910) if w=="L" else (650,650,1250); pal=[(40,90,230),(220,60,40),(30,150,70),(170,60,190),(230,140,20),(0,150,170)]; R={}
for o in bpy.data.objects:
    if o.type!="MESH" or sk.search(o.name) or not o.data.vertices: continue
    v=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get("co",v); v=v.reshape(-1,3); M=np.array(o.matrix_world); v=v@M[:3,:3].T+M[:3,3]; x,y,z=v[:,0],v[:,2],-v[:,1]
    dy,dz=y-Y0,z-Z0; xe,ye,ze=-dy*S-dz*C,dy*C-dz*S,x; u=(xe if w=="L" else -ze); P=np.stack([ox+u*s,oy-ye*s],1)
    c=pal[hash(o.name.split("@")[0])%6]; e=np.empty(len(o.data.edges)*2,int); o.data.edges.foreach_get("vertices",e)
    n=np.empty(len(o.data.polygons)*3); o.data.polygons.foreach_get("normal",n)
    for a,b in e.reshape(-1,2)[::max(1,len(e)//2//4000)]: dr.line([tuple(P[a]),tuple(P[b])],fill=c)
    t=o.name.split("@")[0]; q=np.array([xe.min(),xe.max(),ye.min(),ye.max(),ze.min(),ze.max()])*1000; R[t]=np.array([min(R[t][i],q[i]) if i%2==0 else max(R[t][i],q[i]) for i in range(6)]) if t in R else q
a=np.asarray(im).astype(float); b=np.asarray(L).astype(float); m=(b.min(2)<250)[...,None]; r=np.where(m,b*.55+255*.45,255); r=np.where(a<110,a,np.minimum(r,a)); I=Image.fromarray(r.astype("uint8")).crop(box); I.resize((int(I.width*k),int(I.height*k)),Image.LANCZOS).save(out)
if os.environ.get("BB"):
    for t,q in sorted(R.items()):
        if re.search(os.environ["BB"],t): print("%-28s x %5.0f…%5.0f y %5.0f…%5.0f z %5.0f…%5.0f"%(t,*q))
