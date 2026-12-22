# cu.py <blend> <out.png> cx,cy,cz tx,ty,tz фокус [солнце x,y,z] [W,H,spp] — светлый крупный план (машинные оси)
import bpy,sys,math
from mathutils import Vector as V, Matrix
b,out=sys.argv[1:3]; f=lambda s:[float(t) for t in s.split(',')]; m=lambda p:V((p[0],-p[2],p[1]))
C,T=m(f(sys.argv[3])),m(f(sys.argv[4])); L=float(sys.argv[5]); sv=f(sys.argv[6]) if len(sys.argv)>6 else [-.5,.7,-.6]; W,H,n=(int(t) for t in (sys.argv[7] if len(sys.argv)>7 else '1200,800,40').split(','))
bpy.ops.wm.open_mainfile(filepath=b); sc=bpy.context.scene
for o in list(sc.objects):
    if o.type in('LIGHT','CAMERA'): bpy.data.objects.remove(o)
c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o; c.lens=L; c.clip_start=.02; d=(C-T); o.matrix_world=Matrix.Translation(C)@d.to_track_quat('Z','Y').to_matrix().to_4x4()
l=bpy.data.lights.new('s','SUN'); l.energy=2.6; l.angle=.03; q=bpy.data.objects.new('s',l); sc.collection.objects.link(q); q.rotation_euler=m(sv).to_track_quat('Z','Y').to_euler()
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; g=w.node_tree.nodes['Background'].inputs; g[0].default_value=(.75,.82,.9,1); g[1].default_value=1.0
r=sc.render; r.engine='CYCLES'; r.threads_mode='FIXED'; r.threads=2; sc.cycles.samples=n; sc.cycles.use_denoising=True; r.resolution_x=W; r.resolution_y=H; r.resolution_percentage=100; r.use_border=False; sc.view_settings.view_transform='Standard'; r.filepath=out; bpy.ops.render.render(write_still=True)
