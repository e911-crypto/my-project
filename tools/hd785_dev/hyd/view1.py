import bpy,sys,os
from mathutils import Vector
sys.path.insert(0,__import__('os').environ['HD785_ROOT']+"/tools/hd785_dev/show"); import paint_lib
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); paint_lib.apply(bpy,[o for o in bpy.data.objects if not o.hide_render])
c=[float(v) for v in sys.argv[3].split(",")]; t=[float(v) for v in sys.argv[4].split(",")]; B=lambda p:Vector((p[0],-p[2],p[1]))
cd=bpy.data.cameras.new("v"); co=bpy.data.objects.new("v",cd); sc=bpy.context.scene; sc.collection.objects.link(co); co.location=B(c); co.rotation_euler=(B(t)-B(c)).to_track_quat("-Z","Y").to_euler(); cd.lens=float(sys.argv[5]); sc.camera=co; cd.clip_start=0.02
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(.75,.8,.85,1); w.node_tree.nodes["Background"].inputs[1].default_value=0.9
l=bpy.data.lights.new("s","SUN"); l.energy=3; l.angle=0.1; lo=bpy.data.objects.new("s",l); lo.rotation_euler=(B(t)-B([c[0]+1.0,c[1]+2.5,c[2]])).to_track_quat("-Z","Y").to_euler(); sc.collection.objects.link(lo)
sc.render.engine="CYCLES"; sc.cycles.samples=int(os.environ.get("SPP","16")); sc.cycles.use_denoising=True; sc.render.resolution_x,sc.render.resolution_y=int(os.environ.get("W","1100")),int(os.environ.get("H","750")); sc.view_settings.view_transform="Standard"; sc.render.filepath=sys.argv[2]; bpy.ops.render.render(write_still=True); print("OK")
