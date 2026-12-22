"""isoov.py blend out fig cx cy a(px/mm по оси) dx,dy,ds up(ось: +x,-x,+y) x0 y0 x1 y1 K obj[,obj] : рендер в изометрии каталога + линии рисунка красным"""
import bpy,sys,math
import numpy as np
from mathutils import Vector,Matrix
from PIL import Image
f,out,fig,cx,cy,a,D,up,x0,y0,x1,y1,K,obs=sys.argv[1:15]; cx,cy,a=float(cx),float(cy),float(a); x0,y0,x1,y1=(int(v) for v in (x0,y0,x1,y1)); K=int(K)
bpy.ops.wm.open_mainfile(filepath=f); sc=bpy.context.scene
for o in bpy.data.objects: o.hide_render=not any(o.name.startswith(n) for n in obs.split(','))
d=Vector([float(v) for v in D.split(',')]).normalized(); U={'+x':Vector((1,0,0)),'-x':Vector((-1,0,0)),'+y':Vector((0,1,0)),'+z':Vector((0,0,1))}[up]
u=(U-d*U.dot(d)).normalized(); r=u.cross(d); T=a/math.sqrt(2/3)*1000   # px/м в плоскости кадра
W,H=(x1-x0),(y1-y0); ox=((x0+x1)/2-cx)/T; oy=(cy-(y0+y1)/2)/T
c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=max(W,H)/T; c.clip_end=20; co=bpy.data.objects.new('c',c); sc.collection.objects.link(co); sc.camera=co
co.matrix_world=Matrix.Translation(r*ox+u*oy+d*5)@Matrix((r,u,d)).transposed().to_4x4()
m=bpy.data.materials.new('clay'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.62,.64,.68,1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.55
bpy.context.view_layer.material_override=m
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.55
l=bpy.data.lights.new('s','SUN'); l.energy=3; l.angle=.1; lo=bpy.data.objects.new('s',l); sc.collection.objects.link(lo); lo.matrix_world=Matrix((r,u,d)).transposed().to_4x4()@Matrix.Rotation(-0.7,4,'X')@Matrix.Rotation(-0.6,4,'Y')
sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.cycles.use_denoising=False; sc.render.resolution_x,sc.render.resolution_y=W*K,H*K; sc.view_settings.view_transform='Standard'; sc.render.film_transparent=False
sc.render.filepath=out; bpy.ops.render.render(write_still=True)
R=np.array(Image.open(out).convert('RGB')); F=Image.open('f%s.png'%fig).crop((x0,y0,x1,y1)).resize((W*K,H*K),Image.LANCZOS); F=np.array(F)
O=R.copy(); O[F<110]=(230,0,0); G=np.stack([F]*3,-1)
Image.fromarray(np.hstack([G,R,O])).save(out)
