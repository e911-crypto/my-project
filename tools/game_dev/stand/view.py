"""Проверочный вид помещения (Cycles, мелко): view.py <модуль> <вывод> x,y,z tx,ty,tz fov [x,y,z tx,ty,tz fov …]"""
import sys,time; sys.path.insert(0,'/home/user/my-project/tools/interiors'); t0=time.time()
import importlib,rlib,rm_wire,rm_mats,bpy,numpy as np,math; from mathutils import Vector
class SG(dict):
    def __missing__(s,k): return (0,0,1,1,1.0,0.7)
m,out=sys.argv[1:3]; C=importlib.import_module(m); R,D,l=C.build('/tmp/claude-0/s/718508550657/scratchpad/m48/ph_all',SG()); rm_wire.wire(R,C)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; B=lambda P:np.stack([P[:,0],-P[:,2],P[:,1]],1); mats=[]
for k in R.mats:
    q=bpy.data.materials.new(k); q.use_nodes=True; p=q.node_tree.nodes["Principled BSDF"]; M=rm_mats.MATS.get(k,{}); c=(0.25,0.22,0.18) if k.startswith("scan_") else tuple(float(v)**2.2 for v in M.get("c",(.5,.5,.5)))
    if 'lamp_arm' in k: c=(0.8,0.12,0.02)
    p.inputs["Base Color"].default_value=(*c,1); p.inputs["Roughness"].default_value=.5
    if M.get("glass"): p.inputs["Alpha"].default_value=.15
    mats.append(q)
V=sys.argv[3:]; P_,F_,M_,n=[],[],[],0
eye=[np.array(list(map(float,V[i].split(',')))) for i in range(0,len(V),3)]; lo=np.min(eye,0)-9; hi=np.max(eye,0)+9
for c in R.items:
    q=c["P"]; 
    if (q.max(0)<lo).any() or (q.min(0)>hi).any(): continue
    P_.append(q); F_.append(c["F"].astype(int)+n); M_.append(c["M"].astype(int)); n+=len(q)
P=np.concatenate(P_); F=np.concatenate(F_); M=np.concatenate(M_); me=bpy.data.meshes.new("a"); me.vertices.add(len(P)); me.vertices.foreach_set("co",B(P).astype("f4").ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index",F.ravel().astype("i4")); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start",np.arange(0,F.size,3,dtype="i4")); me.polygons.foreach_set("material_index",M.astype("i4")); [me.materials.append(q) for q in mats]; me.update(); sc.collection.objects.link(bpy.data.objects.new("a",me))
sc.render.engine="CYCLES"; sc.cycles.samples=12; sc.cycles.use_denoising=True; sc.cycles.max_bounces=2; sc.render.threads_mode='FIXED'; sc.render.threads=2; sc.render.resolution_x=1280; sc.render.resolution_y=720; sc.view_settings.view_transform='Standard'
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[1].default_value=0.3
for i in range(0,len(V),3):
    e=eye[i//3]; t=np.array(list(map(float,V[i+1].split(',')))); c=bpy.data.cameras.new("c"); c.angle=math.radians(float(V[i+2])); c.clip_start=.02; o=bpy.data.objects.new("c",c); a=B(e[None])[0]; b=B(t[None])[0]; o.location=a; o.rotation_euler=Vector(b-a).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o); sc.camera=o
    L=bpy.data.lights.new("p","AREA"); L.energy=90; L.size=1.2; lo_=bpy.data.objects.new("p",L); lo_.location=(a[0],a[1],e[1]+1.0); sc.collection.objects.link(lo_); L2=bpy.data.lights.new("q","POINT"); L2.energy=25; L2.shadow_soft_size=.3; l2=bpy.data.objects.new("q",L2); l2.location=a; sc.collection.objects.link(l2)
    sc.render.filepath="%s_%d.png"%(out,i//3); bpy.ops.render.render(write_still=True); lo_.hide_render=True; l2.hide_render=True; print(sc.render.filepath,"%.1f с"%(time.time()-t0))
