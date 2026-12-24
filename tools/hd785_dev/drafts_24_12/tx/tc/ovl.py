"""ovl.py <файл.blend> sec|front|side|rear [пкс/мм] — наложение узла на 9JB03518 (сечение w = 0) и виды 9JB03517 (контуры рендера): лист чёрный, модель красная → ov_<вид>.png;
также отклонения: для каждой точки контура модели — расстояние до ближайшей линии листа (мм), и наоборот."""
import bpy, sys, os, numpy as np, math
from PIL import Image
T="/tmp/claude-0/s/980377828174/scratchpad/w520/tx/tc/"; bl,what=sys.argv[1],sys.argv[2]; s=float(sys.argv[3]) if len(sys.argv)>3 else 2.4
bpy.ops.wm.open_mainfile(filepath=bl); coll=bpy.data.collections["tc"]; import uvt, vw
def dist(maskA,maskB):
    """расстояния (пкс) от точек A до ближайшей точки B"""
    import cv2; d=cv2.distanceTransform((~maskB).astype(np.uint8),cv2.DIST_L2,5); return d[maskA]
def rep(red,sheet,name,s):
    d=dist(red,sheet)/s; print("%s: точек контура модели %d; до линии листа: медиана %.1f мм, 75 %% %.1f, 90 %% %.1f, 95 %% %.1f"%(name,len(d),np.median(d),*np.percentile(d,(75,90,95))))
    e=dist(sheet,red)/s; print("   лист → модель: медиана %.1f мм, 75 %% %.1f, 90 %% %.1f"%(np.median(e),*np.percentile(e,(75,90))))
if what=="sec":
    u0,u1,v0,v1=-520.,30.,-365.,480.; uvt.crop(u0,u1,v0,v1,s,"_o"); im=np.array(Image.open(T+"_o.png").convert("L")); H,W=im.shape; sheet=im<110; from PIL import ImageDraw
    R=Image.new("L",(W,H),0); d=ImageDraw.Draw(R)
    for o in coll.objects:
        me=o.data; n=len(me.vertices); V=np.empty(n*3); me.vertices.foreach_get("co",V); V=V.reshape(-1,3)@np.array(o.matrix_world)[:3,:3].T+np.array(o.matrix_world)[:3,3]; V=V*1e3; L=np.stack([V[:,0],V[:,2],-V[:,1]],1); q=L[:,2]-0.013
        if q.min()>0 or q.max()<0: continue
        me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get("vertices",t); t=t.reshape(-1,3); a=q[t]; t=t[(a.min(1)<0)&(a.max(1)>0)]
        for tri in t:
            p=[]
            for i,j in ((0,1),(1,2),(2,0)):
                A,B=tri[i],tri[j]
                if (q[A]<0)!=(q[B]<0): k=q[A]/(q[A]-q[B]); g=L[A]+(L[B]-L[A])*k; p.append(((g[0]-u0)*s,(v1-g[1])*s))
            if len(p)==2: d.line([p[0],p[1]],fill=255,width=1)
    red=np.array(R)>0
else:
    B={"front":(-440,440,-365,485),"rear":(-440,440,-365,485),"side":(-520,30,-365,485)}[what]; vw.crop(what,*B,s,"_o"); im=np.array(Image.open(T+"_o.png").convert("L")); H,W=im.shape; sheet=im<110
    sc=bpy.context.scene; sc.render.engine="CYCLES"; sc.cycles.device="CPU"; sc.cycles.samples=1; sc.cycles.use_denoising=False; sc.cycles.pixel_filter_type="BLACKMAN_HARRIS"; sc.cycles.filter_width=0.01; sc.render.threads_mode="FIXED"; sc.render.threads=3
    sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=W,H,100; sc.view_settings.view_transform="Raw"; sc.render.image_settings.file_format="PNG"; sc.render.image_settings.color_depth="16"; sc.cycles.max_bounces=0
    cam=bpy.data.cameras.new("c"); cam.type="ORTHO"; cam.ortho_scale=max(W,H)/s/1e3; cam.clip_end=10; co=bpy.data.objects.new("c",cam); sc.collection.objects.link(co); sc.camera=co; from mathutils import Matrix
    ca,cb=(B[0]+B[1])/2e3,(B[2]+B[3])/2e3
    # оси Blender: x=u, y=−w, z=v
    if what=="front": right,up,back,p=(0,-1,0),(0,0,1),(-1,0,0),(-3,-ca,cb)
    elif what=="rear": right,up,back,p=(0,1,0),(0,0,1),(1,0,0),(3,ca,cb)
    else: right,up,back,p=(1,0,0),(0,0,1),(0,-1,0),(ca,-3,cb)
    m=Matrix.Identity(4)
    for i in range(3): m[i][0],m[i][1],m[i][2],m[i][3]=right[i],up[i],back[i],p[i]
    co.matrix_world=m
    def mat(kind):
        x=bpy.data.materials.new(kind); x.use_nodes=True; t=x.node_tree; t.nodes.clear(); o=t.nodes.new("ShaderNodeOutputMaterial"); e=t.nodes.new("ShaderNodeEmission"); t.links.new(e.outputs[0],o.inputs[0])
        if kind=="n":
            g=t.nodes.new("ShaderNodeNewGeometry"); a=t.nodes.new("ShaderNodeVectorMath"); a.operation="MULTIPLY_ADD"; a.inputs[1].default_value=(.5,.5,.5); a.inputs[2].default_value=(.5,.5,.5); t.links.new(g.outputs["Normal"],a.inputs[0]); t.links.new(a.outputs[0],e.inputs[0])
        else:
            g=t.nodes.new("ShaderNodeCameraData"); a=t.nodes.new("ShaderNodeMath"); a.operation="MULTIPLY_ADD"; a.inputs[1].default_value=0.5; a.inputs[2].default_value=-1.0; t.links.new(g.outputs["View Z Depth"],a.inputs[0]); t.links.new(a.outputs[0],e.inputs[0])
        return x
    P={}
    for kind in ("n","z"):
        bpy.context.view_layer.material_override=mat(kind); sc.render.filepath=T+"_%s_%s.png"%(kind,what); bpy.ops.render.render(write_still=True); import cv2; P[kind]=cv2.imread(sc.render.filepath,-1).astype(np.float32)/65535
    N=P["n"][:,:,:3]; Z=P["z"][:,:,0]*2.0*1e3; e=np.zeros((H,W),bool)                                       # глубина, мм
    for ax in (0,1):
        dn=np.abs(np.diff(N,axis=ax)).max(2)>0.16; dz=np.abs(np.diff(Z,axis=ax))>2.2; q=dn|dz
        if ax==0: e[:-1]|=q
        else: e[:,:-1]|=q
    red=e
rep(red,sheet,what,s); out=np.stack([im]*3,2); g=out.copy(); g[sheet]=(0,0,0); g[~sheet]=(255,255,255); g[red&~sheet]=(235,40,40); g[red&sheet]=(20,120,40); Image.fromarray(g).save(T+"ov_%s.png"%what); print(T+"ov_%s.png"%what,g.shape)
