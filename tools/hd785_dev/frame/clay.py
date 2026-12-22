"""clay.py <blend> <out> — светлая глина, точная изометрия рис. 441, рядом сам рисунок в том же масштабе; второй кадр — сзади-слева"""
import bpy, os, sys, math
from mathutils import Vector
from PIL import Image
f,out=sys.argv[1:3]; bpy.ops.wm.open_mainfile(filepath=f); sc=bpy.context.scene
m=bpy.data.materials.new("clay"); m.use_nodes=True; p=m.node_tree.nodes["Principled BSDF"]; p.inputs["Base Color"].default_value=(0.62,0.62,0.60,1); p.inputs["Roughness"].default_value=0.75
m2=bpy.data.materials.new("part"); m2.use_nodes=True; p=m2.node_tree.nodes["Principled BSDF"]; p.inputs["Base Color"].default_value=(0.80,0.62,0.25,1); p.inputs["Roughness"].default_value=0.6
for o in bpy.data.objects:
    if o.type=='MESH': o.data.materials.clear(); o.data.materials.append(m2 if '@' in o.name else m)
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=0.75
l=bpy.data.lights.new("s",'SUN'); l.energy=2.6; l.angle=0.12; lo=bpy.data.objects.new("s",l); sc.collection.objects.link(lo); lo.rotation_euler=Vector((-0.75,0.35,-1.0)).to_track_quat('-Z','Y').to_euler()
sc.render.engine='CYCLES'; sc.cycles.samples=28; sc.cycles.use_denoising=True; sc.view_settings.view_transform='Standard'; sc.render.resolution_x,sc.render.resolution_y=1840,1440
cd=bpy.data.cameras.new("c"); cd.type='ORTHO'; cd.clip_end=60; co=bpy.data.objects.new("c",cd); sc.collection.objects.link(co); sc.camera=co
def shot(d,c,wd,name):
    d=Vector(d).normalized(); t=Vector((c[0],-c[2],c[1])); co.location=t+d*20; co.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); cd.ortho_scale=wd; sc.render.filepath=name; bpy.ops.render.render(write_still=True); print("кадр",name,flush=True)
shot((1,-1,1),(0.0,1.9145,1.40),7.557,out+'_441.png'); shot((1,1,0.7),(0.0,1.90,1.0),8.2,out+'_rear.png')
g=Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'ref','fig441.png')).convert('RGB').crop((15,140,1165,1040)).resize((1840,1440),Image.LANCZOS); a=Image.open(out+'_441.png').convert('RGB'); q=Image.new('RGB',(1840*2+24,1440),(255,255,255)); q.paste(g,(0,0)); q.paste(a,(1864,0)); q.save(out+'_pair.png'); print("ГОТОВО")
