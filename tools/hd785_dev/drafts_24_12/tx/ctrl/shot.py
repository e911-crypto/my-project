"""shot.py blend out.png az el [regex_hide] [cu,cv,cw,size мм] [w h] — глиняный кадр Cycles; az 0 = сзади (вид вдоль −u), 90 = слева (L.H.)."""
import bpy,sys,math,re,numpy as np
from mathutils import Vector
f,out,az,el=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]); hide=sys.argv[5] if len(sys.argv)>5 else ""; box=sys.argv[6] if len(sys.argv)>6 else ""; W,H=(int(sys.argv[7]),int(sys.argv[8])) if len(sys.argv)>8 else (1000,760)
bpy.ops.wm.open_mainfile(filepath=f); s=bpy.context.scene; P=[]
for o in s.objects:
    if o.type!="MESH": continue
    if hide and re.search(hide,o.name): o.hide_render=True; continue
    P+= [o.matrix_world@Vector(c) for c in o.bound_box]
P=np.array([p[:] for p in P]); 
if box: u,v,w,size=map(float,box.split(",")); C=np.array([u,-w,v])/1e3; size/=1e3
else: C=(P.min(0)+P.max(0))/2; size=None
a,e=math.radians(az),math.radians(el); d=np.array([math.cos(e)*math.cos(a),-math.cos(e)*math.sin(a),math.sin(e)])
z=Vector(d); x=Vector((0,0,1)).cross(z) if abs(d[2])<.999 else Vector((0,-1,0)); x.normalize(); y=z.cross(x)
if size is None: q=P-C; size=max(np.ptp(q@np.array(x)), np.ptp(q@np.array(y))*W/H)*1.05
cam=bpy.data.cameras.new("c"); cam.type="ORTHO"; cam.ortho_scale=size; co=bpy.data.objects.new("c",cam); s.collection.objects.link(co); s.camera=co
from mathutils import Matrix
m=Matrix((x,y,z)).transposed().to_4x4(); m.translation=Vector(C)+z*3; co.matrix_world=m; cam.clip_end=20
for dx,dy,en in ((-1.2,1.6,2.2),(1.5,.6,1.0)):
    l=bpy.data.lights.new("s","SUN"); l.energy=en; l.angle=.3; lo=bpy.data.objects.new("s",l); lo.matrix_world=(Matrix((x,y,z)).transposed()@Vector((dx,dy,1.6)).to_track_quat("Z","Y").to_matrix()).to_4x4(); s.collection.objects.link(lo)
w=bpy.data.worlds.new("w"); s.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes["Background"].inputs[1].default_value=.75
COL={"steel_dark":(.42,.44,.46),"zinc_plated":(.78,.76,.62),"rubber":(.03,.03,.03),"paint_black":(.06,.06,.065),"plastic_black":(.05,.05,.055),"bronze":(.6,.36,.12),"steel_light":(.75,.76,.78),"chrome":(.8,.8,.82),"hose":(.04,.04,.04)}
for mt in bpy.data.materials:
    if mt.use_nodes and "Principled BSDF" in mt.node_tree.nodes and mt.name in COL:
        b=mt.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value=(*COL[mt.name],1); b.inputs["Metallic"].default_value=0; b.inputs["Roughness"].default_value=.5
r=s.render; r.engine="CYCLES"; s.cycles.samples=14; s.cycles.use_denoising=True; r.resolution_x,r.resolution_y=W,H; r.film_transparent=False; s.view_settings.view_transform="Standard"; s.cycles.max_bounces=3; r.filepath=out; bpy.ops.render.render(write_still=True)
