"""Стенд салона, качественный рендер: кабина (части 1–4) в пустой сцене, физическое небо и солнце, земля,
материалы с текстурой (зерно пластика, ткань, рифлёный коврик, стекло), автоэкспозиция по пробному кадру.
Запуск: python3 cab_render2.py -- OUTDIR views samples [res_x]
Виды: p7001 — как фото брошюры стр. 7 (панель, руль, педали, консоль); p7000 — как фото брошюры (сиденья, консоль);
      dash — панель крупно; cluster — щиток и руль; ped — педали; cons — консоль; doorL — обшивка левой двери."""
import sys, os, math, time
sys.path.insert(0, '/home/user/my-project/tools/blender')
import bpy
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
OUT, VIEWS, SAMPLES = argv[0], argv[1].split(','), int(argv[2])
RESX = int(argv[3]) if len(argv) > 3 else 1500
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
import mlib
from mlib import B
M = mlib.std_mats(); C = mlib.collection('cab')
import hd785_cab_body as HCB, hd785_cab_dash as HCD, hd785_cab_controls as HCC, hd785_cab_fit as HCF
HCB.build_cab_body(C, M); HCD.build_cab_dash(C, M); HCC.build_cab_controls(C, M); HCF.fit(C, M)
# под кабиной — только каркас и салон: детали под палубой (части 3) убрать из кадра
for o in list(C.all_objects):
    if o.type == 'MESH':
        zs = [v.co.z for v in o.data.vertices]
        if zs and max(zs) < 3.15:
            o.hide_render = True
scn = bpy.context.scene
scn.render.engine = 'CYCLES'
for nm in os.environ.get('HIDE', '').split(','):
    if nm and bpy.data.objects.get(nm):
        bpy.data.objects[nm].hide_render = True


# ---------------------------------------------------------------- материалы
def P(m):
    return m.node_tree.nodes.get('Principled BSDF')


def setin(b, k, v):
    if k in b.inputs:
        b.inputs[k].default_value = v


def textured(m, base=None, rough=None, grain=0.0, grain_scale=1500.0, mottle=0.0, mottle_scale=40.0, weave=0.0,
             weave_scale=500.0, ribs=0.0, rib_period=0.025, sheen=0.0, coat=0.0, metal=None, spec=None, depth=0.00006,
             pleats=0.0, pleat_period=0.06, dust=0.0):
    nt = m.node_tree
    b = P(m)
    if base is not None:
        setin(b, 'Base Color', (*base, 1))
    if rough is not None:
        setin(b, 'Roughness', rough)
    if metal is not None:
        setin(b, 'Metallic', metal)
    if spec is not None:
        setin(b, 'Specular IOR Level', spec)
    setin(b, 'Sheen Weight', sheen)
    setin(b, 'Coat Weight', coat)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    height = None

    def add(h):
        nonlocal height
        if height is None:
            height = h
            return
        mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'ADD'
        nt.links.new(height, mx.inputs[0]); nt.links.new(h, mx.inputs[1]); height = mx.outputs[0]

    def scaled(node_out, k):
        mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = k
        nt.links.new(node_out, mu.inputs[0]); return mu.outputs[0]
    if grain > 0:
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = grain_scale
        nz.inputs['Detail'].default_value = 4.0
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); add(scaled(nz.outputs['Fac'], grain))
    if weave > 0:
        for ax in ('X', 'Z'):
            wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = ax
            wv.inputs['Scale'].default_value = weave_scale; wv.inputs['Distortion'].default_value = 0.6
            nt.links.new(tc.outputs['Object'], wv.inputs['Vector']); add(scaled(wv.outputs['Fac'], weave * 0.5))
    if ribs > 0:
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Y'
        wv.wave_profile = 'SIN'
        nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
        wv.inputs['Scale'].default_value = 0.628 / rib_period
        cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.55; cr.color_ramp.elements[1].position = 0.62
        nt.links.new(wv.outputs['Fac'], cr.inputs['Fac']); add(scaled(cr.outputs['Color'], ribs))
    if pleats > 0:                                     # прострочка: узкие канавки вдоль z с шагом pleat_period
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.wave_profile = 'SIN'
        wv.inputs['Scale'].default_value = 0.628 / pleat_period
        nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
        cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.0; cr.color_ramp.elements[1].position = 0.12
        nt.links.new(wv.outputs['Fac'], cr.inputs['Fac']); add(scaled(cr.outputs['Color'], pleats))
    if height is not None:
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.0
        bp.inputs['Distance'].default_value = depth
        nt.links.new(height, bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if mottle > 0 and base is not None:
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = mottle_scale; nz.inputs['Detail'].default_value = 6
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs['Factor'].default_value = mottle
        mx.inputs['A'].default_value = (*base, 1)
        cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.75, 0.75, 0.75, 1); cr.color_ramp.elements[1].color = (1.2, 1.2, 1.2, 1)
        nt.links.new(nz.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], mx.inputs['B'])
        res = mx.outputs['Result']
        if dust > 0:                                   # пыль: светлые пятна на тёмной поверхности
            nd = nt.nodes.new('ShaderNodeTexNoise'); nd.inputs['Scale'].default_value = 9.0; nd.inputs['Detail'].default_value = 8
            nt.links.new(tc.outputs['Object'], nd.inputs['Vector'])
            cd = nt.nodes.new('ShaderNodeValToRGB'); cd.color_ramp.elements[0].position = 0.45; cd.color_ramp.elements[1].position = 0.75
            nt.links.new(nd.outputs['Fac'], cd.inputs['Fac'])
            mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = dust
            nt.links.new(cd.outputs['Color'], mu.inputs[0])
            m2 = nt.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.blend_type = 'MIX'
            m2.inputs['B'].default_value = (0.16, 0.145, 0.12, 1)
            nt.links.new(mu.outputs[0], m2.inputs['Factor']); nt.links.new(res, m2.inputs['A']); res = m2.outputs['Result']
        nt.links.new(res, b.inputs['Base Color'])


MATS = {m.name: m for m in bpy.data.materials}
def mm(name):
    return MATS.get(name)
if mm('cab_plastic_grey'): textured(mm('cab_plastic_grey'), base=(0.40, 0.41, 0.41), rough=0.58, grain=0.6, grain_scale=2600, mottle=0.12, mottle_scale=30, spec=0.45)
if mm('cab_plastic_dark'): textured(mm('cab_plastic_dark'), base=(0.035, 0.036, 0.038), rough=0.6, grain=0.5, grain_scale=2600, mottle=0.1, spec=0.35)
if mm('cab_fabric_grey'): textured(mm('cab_fabric_grey'), base=(0.055, 0.057, 0.062), rough=0.95, weave=1.0, weave_scale=260, grain=0.5, grain_scale=700, mottle=0.3, mottle_scale=14, sheen=0.5, spec=0.2, depth=0.0002, pleats=2.5, pleat_period=0.055)
if mm('cab_fabric_light'): textured(mm('cab_fabric_light'), base=(0.40, 0.41, 0.41), rough=0.95, weave=1.0, weave_scale=420, grain=0.4, grain_scale=900, mottle=0.15, mottle_scale=18, sheen=0.4, spec=0.2, depth=0.00012)
if mm('cab_headliner'): textured(mm('cab_headliner'), base=(0.46, 0.46, 0.44), rough=0.97, grain=1.0, grain_scale=700, mottle=0.2, mottle_scale=25, sheen=0.3, spec=0.2, depth=0.0001)
if mm('cab_floor_mat'): textured(mm('cab_floor_mat'), base=(0.026, 0.026, 0.028), rough=0.75, ribs=1.0, rib_period=0.022, grain=0.15, grain_scale=1200, mottle=0.25, depth=0.0015, dust=0.35)
if mm('rubber'): textured(mm('rubber'), base=(0.03, 0.03, 0.032), rough=0.82, grain=0.4, grain_scale=1500)
if mm('steel_dark'): textured(mm('steel_dark'), base=(0.10, 0.10, 0.105), rough=0.42, metal=0.85, grain=0.2, grain_scale=3000)
if mm('cab_dial'): textured(mm('cab_dial'), base=(0.78, 0.78, 0.76), rough=0.45)
if mm('cab_lcd'): textured(mm('cab_lcd'), base=(0.004, 0.005, 0.007), rough=0.06, spec=0.7)
if mm('paint_yellow'): textured(mm('paint_yellow'), base=(0.85, 0.45, 0.0), rough=0.32, grain=0.15, grain_scale=1800, coat=0.35)
if mm('paint_black'): textured(mm('paint_black'), base=(0.03, 0.03, 0.033), rough=0.45, grain=0.2, grain_scale=1800)
g = mm('glass')
if g:
    b = P(g); setin(b, 'Base Color', (0.88, 0.95, 0.93, 1)); setin(b, 'Roughness', 0.015); setin(b, 'Transmission Weight', 1.0); setin(b, 'IOR', 1.52)
    g.use_backface_culling = False


# ---------------------------------------------------------------- свет и окружение
w = bpy.data.worlds.new('w'); scn.world = w
nt = w.node_tree
nt.nodes.clear()
out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); sky = nt.nodes.new('ShaderNodeTexSky')
sky.sky_type = 'MULTIPLE_SCATTERING'
SUN_EL, SUN_AZ = math.radians(38), math.radians(205)
try:
    sky.sun_disc = False
    sky.sun_elevation = SUN_EL; sky.sun_rotation = SUN_AZ; sky.altitude = 400; sky.air_density = 1.0; sky.dust_density = 2.0
except Exception as e:
    print('sky', e)
nt.links.new(sky.outputs['Color'], bg.inputs['Color']); nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
bg.inputs['Strength'].default_value = float(os.environ.get('SKY', '3.0'))
ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = float(os.environ.get('SUN', '4.0')); ld.angle = math.radians(0.6); ld.color = (1.0, 0.96, 0.9)
so = bpy.data.objects.new('sun', ld); scn.collection.objects.link(so)
dvec = Vector((math.cos(SUN_EL) * math.sin(SUN_AZ), -math.cos(SUN_EL) * math.cos(SUN_AZ), math.sin(SUN_EL)))   # Blender: на солнце
so.rotation_euler = (-dvec).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0.0))
gp = bpy.context.active_object
gm = bpy.data.materials.new('ground'); gm.use_nodes = True
textured(gm, base=(0.20, 0.19, 0.17), rough=0.95, grain=1.0, grain_scale=60, mottle=0.4, mottle_scale=3, depth=0.004)
gp.data.materials.append(gm)

c = scn.cycles
c.device = 'CPU'; c.samples = SAMPLES; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.006
c.use_denoising = True
try:
    c.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass
c.max_bounces = 10; c.diffuse_bounces = 5; c.glossy_bounces = 5; c.transmission_bounces = 10; c.transparent_max_bounces = 16
c.caustics_reflective = False; c.caustics_refractive = False; c.blur_glossy = 1.0
scn.view_settings.view_transform = 'AgX'
try:
    scn.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass

V = {
    'p7001': ((1.86, 4.40, 3.18), (1.86, 3.56, 4.12), 15.5),
    'p7000': ((1.255, 4.30, 4.02), (2.12, 3.72, 3.02), 15.5),
    'dash': ((1.95, 4.10, 3.15), (1.95, 3.68, 4.10), 22),
    'cluster': ((2.21, 4.25, 3.12), (2.21, 3.86, 3.98), 28),
    'ped': ((2.02, 4.05, 3.35), (2.06, 3.33, 3.98), 24),
    'cons': ((1.55, 4.15, 3.05), (1.83, 3.45, 3.62), 24),
    'doorL': ((1.70, 4.05, 3.20), (2.64, 3.62, 3.48), 22),
    'aux': ((1.47, 4.05, 3.95), (1.47, 3.55, 3.20), 24),
}


def cam(vn):
    cpos, tgt, lens = V[vn]
    cd = bpy.data.cameras.new('cam_' + vn); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = 0.01
    co = bpy.data.objects.new('cam_' + vn, cd); scn.collection.objects.link(co)
    co.location = B(*cpos); dv = B(*tgt) - co.location
    co.rotation_euler = dv.to_track_quat('-Z', 'Y').to_euler()
    cd.dof.use_dof = True; cd.dof.focus_distance = dv.length; cd.dof.aperture_fstop = float(os.environ.get('FSTOP', '5.6'))
    return co


def lum(path):
    """Средняя яркость салона: середина кадра по ширине, нижние 70 % (окна вверху не учитываются)."""
    im = bpy.data.images.load(path)
    w_, h_ = im.size
    px = np.array(im.pixels[:]).reshape(h_, w_, 4)[:, :, :3]
    bpy.data.images.remove(im)
    px = px[: int(h_ * 0.7), int(w_ * 0.2): int(w_ * 0.8)]
    L = 0.2126 * px[..., 0] + 0.7152 * px[..., 1] + 0.0722 * px[..., 2]
    return float(np.percentile(L, 96))


def fill_light(cpos, tgt):
    """Мягкий заполняющий свет над камерой (как софтбокс фотографа брошюры): прямоугольник 1,2 × 0,6 м."""
    ld = bpy.data.lights.new('fill', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = 2.0; ld.size_y = 1.2
    ld.energy = float(os.environ.get('FILL', '90')); ld.color = (1.0, 0.97, 0.93)
    lo = bpy.data.objects.new('fill', ld); scn.collection.objects.link(lo)
    p = Vector(cpos) + Vector((0, 0.10, 0)) - (Vector(tgt) - Vector(cpos)).normalized() * 0.35
    lo.location = B(*p)
    lo.rotation_euler = (B(*tgt) - lo.location).to_track_quat('-Z', 'Y').to_euler()
    return lo


TARGET = float(os.environ.get('TARGET', '0.80'))
for vn in VIEWS:
    for o in [o for o in scn.objects if o.name.startswith('fill')]:
        bpy.data.objects.remove(o, do_unlink=True)
    scn.camera = cam(vn)
    if os.environ.get('FILL', '90') != '0':
        fill_light(V[vn][0], V[vn][1])
        # рассеянный свет под потолком (отражённый от обивки и стёкол) — как в салоне на снимке брошюры
        lc = bpy.data.lights.new('fill_roof', 'AREA'); lc.shape = 'RECTANGLE'; lc.size = 1.2; lc.size_y = 0.9
        lc.energy = float(os.environ.get('ROOF', '120')); lc.color = (1.0, 0.98, 0.95)
        lr = bpy.data.objects.new('fill_roof', lc); scn.collection.objects.link(lr); lr.location = B(1.925, 4.58, 3.30)
    # проба экспозиции: малый кадр, 16 выборок
    scn.render.resolution_x, scn.render.resolution_y = 300, 200
    scn.view_settings.exposure = 0.0
    c.samples = 16
    pth = os.path.join(OUT, '_probe.png'); scn.render.filepath = pth
    bpy.ops.render.render(write_still=True)
    L = max(lum(pth), 1e-4)
    ev = math.log2(TARGET / L) if 'EV' not in os.environ else float(os.environ['EV'])
    scn.view_settings.exposure = max(-3.0, min(3.0, ev))
    c.samples = SAMPLES
    scn.render.resolution_x, scn.render.resolution_y = RESX, int(RESX * 2 / 3)
    scn.render.filepath = os.path.join(OUT, vn + '.png')
    t1 = time.time(); bpy.ops.render.render(write_still=True)
    print('вид', vn, 'экспозиция %.2f' % scn.view_settings.exposure, '%.0f с' % (time.time() - t1), flush=True)
