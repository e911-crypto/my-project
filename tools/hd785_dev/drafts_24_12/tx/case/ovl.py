# наложение линий модели на виды мануала: ovl.py <blend> <вид K|Y|Z|S> <a0,a1,v0,v1> <имя> [regex скрыть] [px/мм]
import bpy, os, sys, re, numpy as np, mathutils as mu
R=os.environ["R"]; f,vw,box,name=sys.argv[1:5]; hide=sys.argv[5] if len(sys.argv)>5 else "$^"; q=float(sys.argv[6]) if len(sys.argv)>6 else 3.0
a0,a1,v0,v1=map(float,box.split(",")); bpy.ops.wm.open_mainfile(filepath=f); sc=bpy.context.scene
for o in bpy.data.objects:
    if o.type=="LIGHT" or (o.type=="MESH" and re.search(hide,o.name)): o.hide_render=True
VW={"K":("v_K.png",(365,582),1,mu.Vector((0,-1,0)),mu.Vector((1,0,0))),"Y":("v_Y.png",(1152,598),-1,mu.Vector((0,1,0)),mu.Vector((-1,0,0))),
    "Z":("v_Z.png",(642,598),1,mu.Vector((-1,0,0)),mu.Vector((0,-1,0))),"S":("v_S.png",(642,582),-1,mu.Vector((1,0,0)),mu.Vector((0,1,0)))}
png,(ox,oy),sx,d,rt=VW[vw]                                     # d — откуда смотрит зритель, rt — вправо на листе
up=mu.Vector((0,0,1)); m=mu.Matrix((rt,up,d)).transposed().to_4x4()
am=(a0+a1)/2; vm=(v0+v1)/2; ax={"K":mu.Vector((1,0,0)),"Y":mu.Vector((1,0,0)),"Z":mu.Vector((0,-1,0)),"S":mu.Vector((0,-1,0))}[vw]
m.translation=ax*am*1e-3+up*vm*1e-3+d*3.0+(mu.Vector((0.5,0,0)) if vw in "ZS" else mu.Vector((0,0,0)))
c=bpy.data.cameras.new("c"); c.type="ORTHO"; c.ortho_scale=max(a1-a0,v1-v0)*1e-3; c.clip_end=10; co=bpy.data.objects.new("c",c); sc.collection.objects.link(co); co.matrix_world=m; sc.camera=co
W,H=int((a1-a0)*q),int((v1-v0)*q); r=sc.render; r.engine="CYCLES"; r.resolution_x=W; r.resolution_y=H; r.resolution_percentage=100; sc.cycles.samples=1; sc.cycles.use_denoising=False; sc.cycles.max_bounces=0; r.threads_mode="FIXED"; r.threads=4
mt=bpy.data.materials.new("n"); mt.use_nodes=True; nt=mt.node_tree; nt.nodes.clear(); g=nt.nodes.new("ShaderNodeNewGeometry"); cm=nt.nodes.new("ShaderNodeCameraData"); em=nt.nodes.new("ShaderNodeEmission"); mm=nt.nodes.new("ShaderNodeVectorMath"); mm.operation="MULTIPLY_ADD"; mm.inputs[1].default_value=(.5,.5,.5); mm.inputs[2].default_value=(.5,.5,.5)
ou=nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(g.outputs["Normal"],mm.inputs[0]); nt.links.new(mm.outputs[0],em.inputs[0]); nt.links.new(em.outputs[0],ou.inputs[0]); sc.view_layers[0].material_override=mt
sc.view_layers[0].use_pass_z=True; r.image_settings.file_format="OPEN_EXR"; r.image_settings.color_depth="32"; r.filepath=R+"/tx/case/_n.exr"; sc.view_settings.view_transform="Raw"
sc.world=sc.world or bpy.data.worlds.new("w"); sc.world.use_nodes=False; sc.world.color=(0,0,0); bpy.ops.render.render(write_still=True)
im=bpy.data.images.load(R+"/tx/case/_n.exr"); im.colorspace_settings.name="Non-Color"; P=np.array(im.pixels[:],np.float32).reshape(im.size[1],im.size[0],4)[::-1,:,:3]
g1=np.abs(np.diff(P,axis=0,prepend=P[:1])).max(2); g2=np.abs(np.diff(P,axis=1,prepend=P[:,:1])).max(2); E=np.maximum(g1,g2)>.14
from PIL import Image
s=Image.open(R+"/tx/"+png).convert("L"); k=.9555
xs=[ox+sx*a*k for a in (a0,a1)]; ys=[oy-v*k for v in (v1,v0)]
# левый край рендера: для вида с sx -1 слева большее значение оси
xl,xr=min(xs),max(xs); src=s.transform((W,H),Image.EXTENT,(xl,ys[0],xr,ys[1]),Image.BICUBIC); A=np.stack([np.asarray(src)]*3,2).copy(); A=(A*.55+255*.45).astype(np.uint8); A[E]=(230,0,0); Image.fromarray(A).save(R+"/tx/case/ovl_%s.png"%name); print("OVL",W,H,E.mean())
