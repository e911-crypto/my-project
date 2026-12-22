"""Светлая серая модель, Cycles CPU: shot.py <blend> <out_prefix> '<json {имя:[cam_godot,target_godot,ortho_scale|0,W,H]}>' [regex показать] [SPP]"""
import bpy,sys,json,re,os,math
from mathutils import Vector
bl,out,vs=sys.argv[1:4]; rx=re.compile(sys.argv[4]) if len(sys.argv)>4 and sys.argv[4] else None; spp=int(sys.argv[5]) if len(sys.argv)>5 else 12
bpy.ops.wm.open_mainfile(filepath=bl); sc=bpy.context.scene
B=lambda p:Vector((p[0],-p[2],p[1]))
COL={'F':(0.80,0.80,0.80),'S':(0.62,0.66,0.72),'T':(0.95,0.72,0.25),'C':(0.55,0.75,0.45),'P':(0.85,0.40,0.30),'W':(0.45,0.45,0.47)}
def mat(n,c):
    m=bpy.data.materials.new(n); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Roughness'].default_value=0.7; return m
MM={k:mat('sh'+k,c) for k,c in COL.items()}
def cls(n):
    if n.startswith(('frame','rama')): return 'F'
    if n.startswith(('lever@','rychag@','tyaga@','piston_rod@','eye@')): return 'T'
    if n.startswith(('steer_cyl@','cyl_head@')): return 'C'
    if n.startswith(('pin','flag','bolt','kingpin','holder','key')): return 'P'
    if n.startswith(('tire','wheel','rim','шин')): return 'W'
    return 'S'
for o in bpy.data.objects:
    if o.type!='MESH': continue
    if rx and not rx.search(o.name): o.hide_render=True; continue
    o.data.materials.clear(); o.data.materials.append(MM[cls(o.name)])
    for p in o.data.polygons: p.material_index=0
sc.render.engine='CYCLES'; sc.cycles.samples=spp; sc.cycles.use_denoising=False; sc.cycles.max_bounces=3; sc.render.threads_mode='FIXED'; sc.render.threads=2
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=0.75
su=bpy.data.lights.new('s','SUN'); su.energy=2.0; so=bpy.data.objects.new('s',su); sc.collection.objects.link(so); so.rotation_euler=(0.75,0.15,0.7)
sc.view_settings.view_transform='Standard'; sc.view_settings.exposure=-0.15
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
for n,(c,t,os_,W,H) in json.loads(vs).items():
    co.location=B(c); d=B(t)-B(c); q=d.to_track_quat('-Z','Y'); co.rotation_euler=q.to_euler()
    if os_: cam.type='ORTHO'; cam.ortho_scale=os_
    else: cam.type='PERSP'; cam.lens=60
    cam.clip_end=100; sc.render.resolution_x,sc.render.resolution_y=W,H; sc.render.filepath='%s_%s.png'%(out,n); bpy.ops.render.render(write_still=True)
