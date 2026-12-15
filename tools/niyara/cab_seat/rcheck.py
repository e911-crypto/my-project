"""Проверочный рендер позы (для себя): python rcheck.py -- in.blend outprefix views [samples] [res]
views: side (слева, борт двери снят), front (спереди, через лобовое), top, handL, handR, feet"""
import bpy, sys, math, os, json, numpy as np
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False)
pref, views = a[1], a[2].split(','); smp = int(a[3]) if len(a) > 3 else 16; res = int(a[4]) if len(a) > 4 else 640
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = smp; c.use_denoising = True
sc.render.resolution_x = res; sc.render.resolution_y = int(res * 0.75); sc.render.film_transparent = False
try: sc.view_settings.view_transform = 'AgX'
except Exception: sc.view_settings.view_transform = 'Filmic'
sc.view_settings.exposure = float(os.environ.get('EXPO', '0.0'))
GZ = json.load(open(a[0] + '.json')).get('gaze_check') if os.path.exists(a[0] + '.json') else None
def eyes():
    c = [np.array(bpy.data.objects[k].matrix_world)[:3, 3] for k in ('eyeA', 'eyeB')]; return (c[0] + c[1]) / 2
EM = eyes()
def gaze_dir():
    # средняя ось взгляда по отчёту (pitch/yaw) — тот же расчёт, что в pose.py
    p = np.mean([GZ[k]['pitch_deg'] for k in ('eyeA', 'eyeB')]); y = np.mean([GZ[k]['yaw_deg'] for k in ('eyeA', 'eyeB')])
    p, y = math.radians(p), math.radians(y); return np.array([math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)])
if GZ:
    # земля и метка цели взгляда (для вида глазами водителя)
    D = gaze_dir(); t = EM[2] / max(1e-6, -D[2]); T = EM + D * t
    mm = bpy.data.materials.new('mark'); mm.use_nodes = True; mm.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (0.9, 0.05, 0.05, 1)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.25, depth=2.0, location=(T[0], T[1], 1.0)); mk = bpy.context.object; mk.name = 'zz_mark'; mk.data.materials.append(mm)
    print('ЦЕЛЬ ВЗГЛЯДА (Blender)', T.round(2), 'дальность по земле', round(float(np.hypot(*(T - EM)[:2])), 1))
for o in bpy.data.objects:
    if o.type == 'LIGHT': o.hide_render = True
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
w.node_tree.nodes['Background'].inputs[0].default_value = (0.8, 0.85, 0.9, 1)
def light(name, loc, en, size=1.0):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = en; ld.size = size; o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o)
    o.location = loc; d = Vector((2.21, -3.3, 4.0)) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return o
# ---- дневной естественный свет: солнце (лампа Sun) + небо (Hosek–Wilkie) + грунт; стёкла кабины пропускают свет ----
# Солнце: спереди-слева от машины (со стороны кабины), высота 45° (ОЦЕНКА — ясный день). Яркость неба подстраивается
# пробным кадром так, чтобы зенит имел яркость SKY_Z (отношение солнце:небо как в ясный день).
SUN_G = np.array([0.45, 0.707, 0.55]); SUN_G /= np.linalg.norm(SUN_G); SUN_B = np.array([SUN_G[0], -SUN_G[2], SUN_G[1]])
nt = w.node_tree; bg = nt.nodes['Background']; sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'HOSEK_WILKIE'
sky.sun_direction = SUN_B.tolist(); sky.turbidity = 2.5; sky.ground_albedo = 0.25
nt.links.new(sky.outputs['Color'], bg.inputs['Color'])
def sky_zenith():
    s0 = (sc.render.resolution_x, sc.render.resolution_y, c.samples, sc.camera, sc.view_settings.view_transform, sc.render.image_settings.file_format)
    cz = bpy.data.objects.new('cz', bpy.data.cameras.new('cz')); sc.collection.objects.link(cz); cz.location = (0, 0, 50); cz.rotation_euler = (0, 0, 0)
    sc.camera = cz; sc.render.resolution_x = sc.render.resolution_y = 8; c.samples = 4; sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.filepath = '/tmp/claude-0/s/980377828174/scratchpad/ny/_sky.exr'
    bg.inputs[1].default_value = 1.0; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(sc.render.filepath); px = np.array(im.pixels[:]).reshape(-1, 4)[:, :3].mean(); bpy.data.images.remove(im)
    sc.render.resolution_x, sc.render.resolution_y, c.samples, sc.camera, sc.view_settings.view_transform, sc.render.image_settings.file_format = s0
    bpy.data.objects.remove(cz); return float(px)
z0 = sky_zenith(); bg.inputs[1].default_value = float(os.environ.get('SKY_Z', '0.9')) / max(z0, 1e-6)
sd = bpy.data.lights.new('sun', 'SUN'); sd.energy = float(os.environ.get('SUN', '4.5')); sd.angle = np.radians(0.53); sd.color = (1.0, 0.96, 0.9)
so = bpy.data.objects.new('sun', sd); sc.collection.objects.link(so); so.rotation_euler = Vector(SUN_B.tolist()).to_track_quat('Z', 'Y').to_euler()
print('СВЕТ: небо зенит %.3f -> сила фона %.3f, солнце %.1f Вт/м2, направление на солнце (Godot) %s' % (z0, bg.inputs[1].default_value, sd.energy, SUN_G.round(3)))
for m in bpy.data.materials:
    if m.name == 'glass':
        gt = m.node_tree; gt.nodes.clear(); out = gt.nodes.new('ShaderNodeOutputMaterial'); mx = gt.nodes.new('ShaderNodeMixShader')
        tr = gt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (0.86, 0.91, 0.90, 1)
        gl = gt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.02
        fr = gt.nodes.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.52
        gt.links.new(fr.outputs[0], mx.inputs[0]); gt.links.new(tr.outputs[0], mx.inputs[1]); gt.links.new(gl.outputs[0], mx.inputs[2]); gt.links.new(mx.outputs[0], out.inputs['Surface'])
gm0 = bpy.data.materials.new('ground_dirt'); gm0.use_nodes = True; pbn = gm0.node_tree.nodes['Principled BSDF']; pbn.inputs[0].default_value = (0.36, 0.31, 0.25, 1); pbn.inputs['Roughness'].default_value = 0.95
bpy.ops.mesh.primitive_plane_add(size=600, location=(0, -60, 0)); gp0 = bpy.context.object; gp0.name = 'zz_ground_day'; gp0.data.materials.append(gm0)
cam = bpy.data.objects.get('c') or bpy.data.objects.new('c', bpy.data.cameras.new('c'))
if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
sc.camera = cam; cam.data.type = 'PERSP'; cam.data.clip_start = 0.005; cam.data.sensor_fit = 'AUTO'; cam.data.sensor_width = 36.0
def look(loc, tgt, lens=35):
    cam.location = loc; d = Vector(tgt) - Vector(loc); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
def hide_if(fn):
    hid = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith(('g_', 'head', 'eye', 'canth', 'bun', 'brow', 'lash', 'scalp', 'zz_')): continue
        if not len(o.data.vertices): continue
        M = np.array(o.matrix_world); V = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        if fn(V.min(0), V.max(0), o.name): o.hide_render = True; hid.append(o)
    return hid
def unhide(h):
    for o in h: o.hide_render = False
V = {
 'side':  ((4.2, -3.35, 4.05), (2.21, -3.35, 3.9), 30, lambda lo, hi, n: hi[0] > 2.56 or 'Cab Body' in n or lo[2] > 4.55),
 'front': ((2.15, -5.2, 4.35), (2.21, -3.2, 3.95), 32, lambda lo, hi, n: lo[1] < -3.95 or 'Cab Body' in n or lo[2] > 4.55 or (hi[1] < -3.85 and lo[2] > 3.6)),
 'top':   ((2.25, -3.35, 5.6), (2.21, -3.35, 3.7), 30, lambda lo, hi, n: lo[2] > 4.3 or 'Cab Body' in n),
 'handL': ((2.75, -3.30, 4.25), (2.42, -3.68, 3.99), 45, lambda lo, hi, n: hi[0] > 2.56 or 'Cab Body' in n or lo[2] > 4.55),
 'handR': ((1.72, -3.25, 4.30), (2.00, -3.68, 3.99), 45, lambda lo, hi, n: 'Cab Body' in n or lo[2] > 4.55 or (hi[0] < 1.95 and lo[2] > 3.5)),
 'feet':  ((2.9, -3.2, 3.75), (2.15, -3.85, 3.35), 30, lambda lo, hi, n: hi[0] > 2.56 or 'Cab Body' in n or lo[2] > 4.55),
}
if GZ: V['face'] = (tuple(EM + gaze_dir() * 1.9), tuple(EM), 110, V['front'][3])   # камера на линии взгляда: глаза — в объектив
V['pedals'] = ((1.96, -3.80, 4.25), (1.99, -3.97, 3.35), 28, lambda lo, hi, n: lo[2] > 3.80 or 'Cab Body' in n)
V['pedside'] = ((1.45, -3.95, 3.55), (2.0, -3.95, 3.40), 30, lambda lo, hi, n: (hi[0] < 1.95 and lo[2] < 3.9 and hi[1] > -4.2) or 'Cab Body' in n or lo[2] > 4.0)
V['handLf'] = ((2.56, -4.30, 4.17), (2.42, -3.69, 3.97), 50, V['front'][3])
V['handRf'] = ((1.86, -4.30, 4.17), (2.00, -3.69, 3.97), 50, V['front'][3])
HEADOBJ = ('head', 'eye', 'canth', 'bun', 'brow', 'lash', 'scalp')
for v in views:
    if v == 'pov':                                     # вид глазами водителя: камера в точке между глазами по оси взгляда
        D = gaze_dir(); h = [o for o in bpy.data.objects if o.name.startswith(HEADOBJ) or o.name.startswith('g_') or (o.type == 'MESH' and any(m is not None and m.name == 'glass' for m in o.data.materials))]
        for o in h: o.hide_render = True
        look(tuple(EM + D * 0.02), tuple(EM + D * 10), 18)
        sc.render.filepath = pref + '_' + v + '.png'; bpy.ops.render.render(write_still=True); unhide(h); print('КАДР', sc.render.filepath); continue
    loc, tgt, lens, fn = V[v]; h = hide_if(fn); look(loc, tgt, lens)
    sc.render.filepath = pref + '_' + v + '.png'; bpy.ops.render.render(write_still=True); unhide(h); print('КАДР', sc.render.filepath)
