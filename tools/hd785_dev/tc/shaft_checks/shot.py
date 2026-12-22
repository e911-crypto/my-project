import bpy,sys,math,re
from mathutils import Vector,Matrix
out,rx,D,c,w,W,H=sys.argv[1:8]; bpy.ops.wm.open_mainfile(filepath='units.blend'); sc=bpy.context.scene; r=re.compile(rx)
for o in bpy.data.objects: o.hide_render=not r.search(o.name)
G=lambda s:(lambda v:Vector((v[0],-v[2],v[1])))([float(t) for t in s.split(',')])
d=G(D).normalized(); t=G(c); cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=float(w); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); co.location=t+d*8; co.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); sc.camera=co; cam.clip_end=30
def mat(n,c,ro,me): 
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=c+(1,); b.inputs['Roughness'].default_value=ro; b.inputs['Metallic'].default_value=me; return m
P=[(re.compile('bolt|nipple|valve'),mat('b',(.75,.72,.62),.35,.6)),(re.compile('seal'),mat('s',(.12,.12,.13),.6,0)),(re.compile('cap'),mat('c',(.55,.60,.68),.45,.2)),(re.compile('spider'),mat('x',(.62,.50,.38),.5,.1)),(re.compile('coupling|damper_shaft|out_shaft'),mat('m',(.80,.66,.30),.5,.0)),(re.compile('.'),mat('y',(.66,.68,.70),.5,.0))]
for o in bpy.data.objects:
    if o.type=='MESH' and not o.hide_render:
        o.data.materials.clear(); o.data.materials.append(next(m for q,m in P if q.search(o.name.split('@')[0])))
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; wd.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); wd.node_tree.nodes['Background'].inputs[1].default_value=.75
l=bpy.data.lights.new('s','SUN'); l.energy=2.6; l.angle=.15; lo=bpy.data.objects.new('s',l); sc.collection.objects.link(lo); lo.rotation_euler=(-(d+Vector((.5,.2,.9)))).to_track_quat('-Z','Y').to_euler()
sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.use_denoising=True; sc.render.resolution_x,sc.render.resolution_y=int(W),int(H); sc.view_settings.view_transform='Standard'; sc.render.filepath=__import__('os').path.abspath(out); bpy.ops.render.render(write_still=True)
