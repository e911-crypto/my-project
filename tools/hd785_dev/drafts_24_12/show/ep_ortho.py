# ортокадр шильдика и наклейки в масштабе выпрямленных снимков (1 пкс = 1 пкс rt)
import sys,bpy,math
from mathutils import Matrix, Vector as V
import hd785_engine_plate as EP
b,out,esn=sys.argv[1:4]; bpy.ops.wm.open_mainfile(filepath=b); sc=bpy.context.scene
l=bpy.data.lights.new('s','SUN'); l.energy=2.2; q=bpy.data.objects.new('s',l); sc.collection.objects.link(q); q.rotation_euler=V((1,.35,.6)).to_track_quat('Z','Y').to_euler()
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.57,.6,1); w.node_tree.nodes['Background'].inputs[1].default_value=.9
c=bpy.data.cameras.new('c'); c.type='ORTHO'; o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o
r=sc.render; r.engine='CYCLES'; r.threads_mode='FIXED'; r.threads=2; sc.cycles.samples=24; sc.cycles.use_denoising=False; r.resolution_percentage=100; sc.view_settings.view_transform='Standard'
f=EP.CB.Fr((0,1,0),(0,0,-1),(0,1,0)); g=EP.CB.Fr((0,1.0,-0.5),(0,0,-1),(0,1,0)).sub(EP.LAB[0],EP.LAB[1],EP.AT)
for n,fr,k,cx,cy,W,H in (('name',f,EP.K,EP.CX,EP.CY,1700,870),('label',g,EP.LK,EP.LX,EP.LY,1170,625)):
    r.resolution_x,r.resolution_y=W,H; c.ortho_scale=W*k; m=lambda p:V((p[0],-p[2],p[1]))
    C=fr.at((W/2-cx)*k,(cy-H/2)*k,0.5); u,v,nn=m(fr.u),m(fr.v),m(fr.n)
    o.matrix_world=Matrix.Translation(m(C))@Matrix((u,v,nn)).transposed().to_4x4(); r.filepath='%s_%s.png'%(out,n); bpy.ops.render.render(write_still=True)
