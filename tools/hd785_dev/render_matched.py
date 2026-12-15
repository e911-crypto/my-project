"""Рендер полной машины (сборка full51) камерой, подобранной под фото.
  python3 render_matched.py -- <cam.json> <out.png> [samples]
cam.json: {"W":2016,"H":1512,"cam":[x,y,z],"target":[x,y,z],"lens":мм (сенсор 36 мм по ширине),"roll":град}
Координаты Godot (x — левый борт/кабина +, y — вверх, z — вперёд). Проекция (та же, что у подбора камеры):
  fw=(T−C)/|T−C|; right=norm(fw×(0,1,0)); up=right×fw; roll r: R=right·cos r+up·sin r; U=−right·sin r+up·cos r;
  u=W/2+f·((P−C)·R)/((P−C)·fw), v=H/2−f·((P−C)·U)/((P−C)·fw), f=lens/36·W.
Цилиндры подъёма не ставятся (пересобираются по каталогу T3130)."""
import sys, os, math, json, time
sys.path.insert(0, '/tmp/claude-0/s/704453742176/scratchpad/bodyfix3'); sys.path.insert(0, '/home/user/my-project/tools/blender')
import bpy
from mathutils import Matrix, Vector
import body_views as BV
D = '/tmp/claude-0/s/704453742176/scratchpad/full51'
args = sys.argv[sys.argv.index('--') + 1:]
cj = json.load(open(args[0])); out = args[1]; samples = int(args[2]) if len(args) > 2 else 20
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene; scn.render.engine = 'CYCLES'
parts = BV.place(BV.imp(D + '/hd785_chassis.glb'), Matrix.Identity(4))
parts += BV.place(BV.imp(D + '/hd785_body.glb'), BV.T(BV.B(*BV.PIV)))
for sx in (-1, 1):
    flip = Matrix.Rotation(math.pi, 4, 'Z') if sx < 0 else Matrix.Identity(4)
    parts += BV.place(BV.imp(D + '/hd785_wheel_front.glb'), BV.T(BV.B(sx * BV.FX, BV.R - 0.04, BV.FZ)) @ flip)
    parts += BV.place(BV.imp(D + '/hd785_wheel_inner.glb'), BV.T(BV.B(sx * BV.RX[0], BV.R - 0.04, BV.RZ)) @ flip)
    parts += BV.place(BV.imp(D + '/hd785_wheel_outer.glb'), BV.T(BV.B(sx * BV.RX[1], BV.R - 0.04, BV.RZ)) @ flip)
BV.remap_materials(parts); BV.ground(); BV.world(scn, 0.9)
BV.sun(scn, (0.45, 0.80, -0.40), 4.0, 1.2); BV.softbox(scn, (0.0, 22.0, 0.0), 60.0, 2500.0)
c = scn.cycles; c.device = 'CPU'; c.samples = samples; c.use_adaptive_sampling = True; c.use_denoising = True
c.max_bounces = 6; c.diffuse_bounces = 3; c.glossy_bounces = 4
W, H = cj.get('W', 2016), cj.get('H', 1512)
scn.render.resolution_x, scn.render.resolution_y = W, H; scn.render.resolution_percentage = 100
scn.view_settings.view_transform = 'AgX'; scn.view_settings.exposure = -0.35
C = Vector(cj['cam']); T = Vector(cj['target']); r = math.radians(cj.get('roll', 0.0))
fw = (T - C).normalized(); right = fw.cross(Vector((0, 1, 0))).normalized(); up = right.cross(fw)
R = right * math.cos(r) + up * math.sin(r); U = -right * math.sin(r) + up * math.cos(r)
cd = bpy.data.cameras.new('cam'); cd.lens = cj['lens']; cd.sensor_width = 36.0; cd.sensor_fit = 'HORIZONTAL'
cd.clip_start = 0.05; cd.clip_end = 2000.0
co = bpy.data.objects.new('cam', cd); scn.collection.objects.link(co); scn.camera = co
bx, by, bz = BV.B(*R), BV.B(*U), BV.B(*(-fw))
co.matrix_world = Matrix(((bx[0], by[0], bz[0], 0), (bx[1], by[1], bz[1], 0), (bx[2], by[2], bz[2], 0), (0, 0, 0, 1)))
co.location = BV.B(*C)
scn.render.filepath = out; t = time.time(); bpy.ops.render.render(write_still=True)
print('RENDER OK', out, '%.0f s' % (time.time() - t), flush=True)
