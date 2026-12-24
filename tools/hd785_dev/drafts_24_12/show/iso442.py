# изометрия рис. 442: кадр группы деталей из br.blend; аргументы: выход, regex имён, dir (+1 спереди-слева)
import bpy,sys,re,math
from mathutils import Vector,Matrix
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); out,rx=sys.argv[2],re.compile(sys.argv[3]); px=float(sys.argv[4]) if len(sys.argv)>4 else 900
d=[float(q) for q in sys.argv[5].split(',')] if len(sys.argv)>5 else (1,1,1)
d=Vector((d[0],-d[2],d[1])).normalized(); O=[o for o in bpy.data.objects if o.type=='MESH']; K=[o for o in O if rx.search(o.name)]
for o in O: o.hide_render=o not in K
z=d; x=Vector((0,0,1)).cross(z).normalized(); y=z.cross(x); P=[o.matrix_world@v.co for o in K for v in o.data.vertices]
u=[p.dot(x) for p in P]; v=[p.dot(y) for p in P]; cu,cv=(min(u)+max(u))/2,(min(v)+max(v))/2; W,H=max(u)-min(u)+.04,max(v)-min(v)+.04
S=bpy.context.scene; c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=max(W,H); co=bpy.data.objects.new('c',c); S.collection.objects.link(co)
co.matrix_world=Matrix((( x.x,y.x,z.x,0),(x.y,y.y,z.y,0),(x.z,y.z,z.z,0),(0,0,0,1))); co.location=x*cu+y*cv+z*5; S.camera=co
S.render.resolution_x,S.render.resolution_y=int(px*W/max(W,H)),int(px*H/max(W,H)); S.render.engine='CYCLES'; S.cycles.samples=24; S.cycles.use_denoising=False
m=bpy.data.materials.new('g'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.62,.62,.62,1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.8
for o in K:
    o.data.materials.clear(); o.data.materials.append(m)
w=bpy.data.worlds.new('w'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.6; S.world=w
l=bpy.data.lights.new('s','SUN'); l.energy=2.2; lo=bpy.data.objects.new('s',l); lo.matrix_world=(x*-.5+y*.9+z*.8).to_track_quat('Z','Y').to_matrix().to_4x4(); S.collection.objects.link(lo)
S.view_settings.view_transform='Standard'; S.render.filepath=out; bpy.ops.render.render(write_still=True)
