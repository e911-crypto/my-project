"""Кадр модели камерой фото: pcam.py <blend> <out.png> <1591|1612|1584|1619> x0,y0,x1,y1 (пкс фото) [масштаб] — рядом с фото"""
import sys, bpy, math, numpy as np
from mathutils import Matrix, Vector
import cam3
bl,out,cn,box=sys.argv[1:5]; k=float(sys.argv[5]) if len(sys.argv)>5 else 3
x0,y0,x1,y1=map(float,box.split(','))
cam={'1591':cam3.c91,'1612':cam3.c12,'1584':cam3.c84,'1619':cam3.c19}[cn]
bpy.ops.wm.open_mainfile(filepath=bl); sc=bpy.context.scene
Rm=cam3.Ro.from_rotvec(cam.v[:3]).as_matrix()                # машинные (x,-y,-z) → камера (x вправо, y вниз, z вперёд)
F=np.diag([1,-1,-1.0]); B=np.array([[1,0,0],[0,0,-1],[0,1,0.0]])     # машинные → Blender: X=x, Y=-z, Z=y
Rwc=(Rm@F).T; ax=B@Rwc@np.diag([1,-1,-1.0]); C=B@cam.C
c=bpy.data.cameras.new('p'); o=bpy.data.objects.new('p',c); sc.collection.objects.link(o)
m=Matrix.Identity(4)
for i in range(3):
    for j in range(3): m[i][j]=ax[i,j]
    m[i][3]=C[i]
o.matrix_world=m; W,H=2016,1512; c.sensor_width=36; c.lens=cam.v[6]/W*36; c.clip_start=.05
sc.camera=o; r=sc.render; r.resolution_x=int(W*k); r.resolution_y=int(H*k); r.use_border=True; r.use_crop_to_border=True
r.border_min_x=x0/W; r.border_max_x=x1/W; r.border_min_y=1-y1/H; r.border_max_y=1-y0/H
r.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.use_denoising=False
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.75,.82,.9,1); w.node_tree.nodes['Background'].inputs[1].default_value=.9
for ob in list(sc.objects):
    if ob.type=='LIGHT': bpy.data.objects.remove(ob)
l=bpy.data.lights.new('s','SUN'); l.energy=3; l.angle=.03; lo=bpy.data.objects.new('s',l); sc.collection.objects.link(lo); lo.rotation_euler=(math.radians(50),0,math.radians(-25))
import os as _os
if _os.environ.get('SUNV'):
    from mathutils import Vector as _V
    _q=[float(t) for t in _os.environ['SUNV'].split(',')]; lo.rotation_euler=_V((_q[0],-_q[2],_q[1])).to_track_quat('Z','Y').to_euler(); l.energy=float(_os.environ.get('SUNE','4.5'))
r.filepath=out; sc.view_settings.view_transform='Standard'; bpy.ops.render.render(write_still=True)
from PIL import Image
import glob,os
ph=(glob.glob('/home/user/my-project/docs/reference/hd785_customer/IMG_%s*'%cn)+glob.glob('/home/user/my-project/docs/reference/hd785_site/*IMG_%s*'%cn))[0]; a=Image.open(ph).convert('RGB')
if a.size!=(W,H): a=a.resize((W,H))
a=a.crop((int(x0),int(y0),int(x1),int(y1))); b=Image.open(out).convert('RGB'); a=a.resize(b.size,3); s=Image.new('RGB',(b.width*2+10,b.height)); s.paste(a,(0,0)); s.paste(b,(b.width+10,0)); s.save(out.replace('.png','_cmp.png')); print(b.size)
