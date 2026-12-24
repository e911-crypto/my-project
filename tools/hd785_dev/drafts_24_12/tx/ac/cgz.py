import bpy,sys,os,numpy as np,math
from mathutils import Vector
R=os.environ["R"]; sc=bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc.render.engine="CYCLES"; sc.cycles.samples=24; sc.render.resolution_x=sc.render.resolution_y=800; sc.cycles.device="CPU"
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(.75,.8,.85,1); w.node_tree.nodes["Background"].inputs[1].default_value=.55
L=bpy.data.lights.new("s","SUN"); L.energy=1.6; L.use_shadow=False; L.angle=.05; lo=bpy.data.objects.new("s",L); sc.collection.objects.link(lo); lo.rotation_euler=(math.radians(50),math.radians(35),0)
m=bpy.data.materials.new("m"); m.use_nodes=True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.35,.36,.38,1); m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value=.5
c=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",c); sc.collection.objects.link(co); sc.camera=co; c.lens=170
eye=Vector((2.3,-3.3,2.2)); tg=Vector((0.96,-2.78,1.97)); co.location=eye; c.sensor_width=36; co.rotation_euler=(tg-eye).to_track_quat("-Z","Y").to_euler()
for tag in sys.argv[1:]:
    q=np.load(R+"/tx/ac/cg_%s.npz"%tag) if tag!="old" else None
    if q is None:
        import glob; q=np.load(sorted(glob.glob(R+"/frame_b18/cast/tower_L_*.npz"))[0]); X,F=q["V"],q["F"][:,:3]
    else: X,F=q["X"],q["F"]
    X=np.c_[X[:,0],-X[:,2],X[:,1]]; sc.render.resolution_x=1100; me=bpy.data.meshes.new(tag); me.from_pydata(X.tolist(),[],F.tolist()); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(40)); o=bpy.data.objects.new(tag,me); sc.collection.objects.link(o); me.materials.append(m)
    sc.render.filepath=R+"/tx/ac/cgz_%s.png"%tag; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(o)
