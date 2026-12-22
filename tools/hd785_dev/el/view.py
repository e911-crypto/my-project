"""Кадр узла: view.py файл выход камера цель объектив|oМАСШТАБ; HIDE=regex, ONLY=regex, POSE=node=v,…; o0.9 — ортогональная камера шириной 0,9 м"""
import bpy,sys,os,re
from mathutils import Vector
sys.path.insert(0,(__import__("os").path.abspath(__file__+"/../../../..")+"/tools/hd785_dev/show")); sys.path.insert(0,(__import__("os").path.abspath(__file__+"/../../../..")+"/tools/blender")); import paint_lib, hd785_ext_lib as X
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); sc=bpy.context.scene; O=[o for o in bpy.data.objects if o.type=="MESH"]
for o in O:
    if os.environ.get("HIDE") and re.search(os.environ["HIDE"],o.name): o.hide_render=True
    if os.environ.get("ONLY"): o.hide_render=not re.search(os.environ["ONLY"],o.name)
if os.environ.get("POSE"): X.pose(O,{k:float(v) for k,v in (q.split("=") for q in os.environ["POSE"].split(","))})
paint_lib.apply(bpy,[o for o in O if not o.hide_render])
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(.8,.84,.88,1); w.node_tree.nodes["Background"].inputs[1].default_value=1.0
B=lambda p:Vector((p[0],-p[2],p[1])); sc.render.engine="CYCLES"; sc.cycles.samples=int(os.environ.get("SPP","12")); sc.cycles.use_denoising=True; sc.cycles.max_bounces=3; sc.render.resolution_x,sc.render.resolution_y=int(os.environ.get("W","1100")),int(os.environ.get("H","800")); sc.view_settings.view_transform="Standard"; sc.render.use_persistent_data=True
l=bpy.data.lights.new("s","SUN"); l.energy=3; l.angle=0.15; lo=bpy.data.objects.new("s",l); sc.collection.objects.link(lo)
a=sys.argv[1:]; views=[a[i:i+4] for i in range(1,len(a),4)]
for k,(out,cc,tt,ln) in enumerate(views):
    c=[float(v) for v in cc.split(",")]; t=[float(v) for v in tt.split(",")]; cd=bpy.data.cameras.new("v"); co=bpy.data.objects.new("v",cd); sc.collection.objects.link(co); co.location=B(c); co.rotation_euler=(B(t)-B(c)).to_track_quat("-Z","Y").to_euler(); cd.clip_start=0.01; cd.clip_end=100
    if ln[0]=="o": cd.type="ORTHO"; cd.ortho_scale=float(ln[1:])
    else: cd.lens=float(ln)
    d=(B(t)-B(c)).normalized(); r=d.cross(Vector((0,0,1))).normalized(); lo.rotation_euler=(d*1.0+r*0.6-Vector((0,0,1))*0.9).to_track_quat("-Z","Y").to_euler()
    sc.camera=co; sc.render.filepath=out; bpy.ops.render.render(write_still=True)
print("OK")
