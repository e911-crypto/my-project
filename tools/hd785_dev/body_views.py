"""Студийный рендер HD785-7 из GLB-выгрузок (Cycles, CPU). Не использует mlib.preview.

Что исправлено относительно mlib.preview:
  * материалы пересобираются заново по имени (тег детали из выгрузки), а не через умножение на COLOR_0;
  * COLOR_0 в выгрузках шасси, кузова и колёс — серый запечённый AO (среднее 0.45-0.93), он не умножается:
    затенение даёт сам Cycles (иначе краска темнеет и грязнеет — «бурый кузов»);
  * свет: солнце с тенями + большой верхний софтбокс + нейтральный градиент мира; отражения от лака и стекла;
  * цветовое управление задаётся аргументом --vt (AgX / Filmic / Standard), без вмешательства в цвет материалов.

Запуск (из любой папки, python3 без -I, т.к. bpy лежит в PYTHONPATH):
  PYTHONPATH=<scratchpad>/bpy_site python3 render_studio.py -- --out DIR [--views a,b] [--res W H]
      [--samples N] [--vt NAME] [--exposure X] [--sun X] [--fill X] [--dist D] [--lens MM]
"""
import sys, os, math, time, re, argparse
import bpy
from mathutils import Vector, Matrix

S = "/tmp/claude-0/s/704453742176/scratchpad"
WH = "/home/user/my-project/game/assets/models/hd785"
R, RZ, FZ, FX = 1.345, -2.10, 2.85, 4.325 / 2          # шаги и посадки как в scratchpad/state_show/state_render.py
RX = (1.75 - 0.446, 1.75 + 0.446)
PIV = (0.0, 2.709, -3.235)
TARGET = (0.0, 2.4, 0.0)                               # центр машины, координаты Godot (x влево, y вверх, z нос)

# Направление на центр → камера, координаты Godot. Камера слева: +x (сторона кабины), нос: +z.
VIEWS = {
    "front_left": (0.60, 0.20, 0.78),   # спереди-сбоку слева (сверка: 1_front + 2_left)
    "rear_left": (0.62, 0.24, -0.75),   # сзади-сбоку слева (сверка: 3_rear)
    "side_left": (1.00, 0.10, 0.00),    # сбоку слева (сверка: 2_left)
    "top": (0.03, 1.00, 0.05),          # сверху (фото сверху нет: сверка по планировке)
}


def B(x, y, z):
    """Godot → Blender (как mlib.B): X = x, Y = -z, Z = y."""
    return Vector((x, -z, y))


def T(v):
    return Matrix.Translation(v)


def imp(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before and o.type == 'MESH']


def place(objs, m):
    for o in objs:
        o.matrix_world = m @ o.matrix_world
    return objs


# Материалы по тегу детали (имя материала в выгрузке). Цвет — линейный (Blender).
# (цвет, шероховатость, металличность, лак, блик диэлектрика)
RULES = {
    "paint_yellow": ((0.91, 0.47, 0.00), 0.38, 0.0, 0.5, 0.5),       # кузов, кабина, рама — жёлтый
    "paint_yellow_worn": ((0.72, 0.40, 0.04), 0.60, 0.0, 0.1, 0.4),  # выцветший жёлтый
    "paint_black": ((0.02, 0.02, 0.025), 0.45, 0.0, 0.3, 0.5),       # краска чёрная
    "paint_white": ((0.85, 0.86, 0.86), 0.40, 0.0, 0.3, 0.5),
    "paint_red": ((0.55, 0.03, 0.02), 0.40, 0.0, 0.3, 0.5),
    "komatsu_blue": ((0.02, 0.07, 0.38), 0.40, 0.0, 0.3, 0.5),
    "steel_dark": ((0.12, 0.12, 0.13), 0.50, 0.85, 0.0, 0.5),        # сталь — серый металл (тёмный)
    "steel_light": ((0.55, 0.56, 0.58), 0.35, 0.90, 0.0, 0.5),
    "zinc_plated": ((0.62, 0.63, 0.62), 0.42, 0.55, 0.0, 0.5),
    "chrome": ((0.90, 0.90, 0.92), 0.08, 1.00, 0.0, 0.5),
    "rubber": ((0.05, 0.05, 0.052), 0.80, 0.0, 0.0, 0.4),            # шины и резина — чёрно-серые
    "hose": ((0.02, 0.02, 0.022), 0.70, 0.0, 0.0, 0.4),
    "grille_core": ((0.02, 0.02, 0.022), 0.60, 0.5, 0.0, 0.5),
    "glass": ((0.04, 0.06, 0.08), 0.03, 0.0, 0.0, 0.9),              # стёкла — тонированные
    "cab_plastic_dark": ((0.11, 0.115, 0.12), 0.60, 0.0, 0.0, 0.5),  # чёрный пластик — тёмный
    "cab_plastic_grey": ((0.30, 0.31, 0.33), 0.62, 0.0, 0.0, 0.5),
    "cab_red": ((0.65, 0.06, 0.04), 0.50, 0.0, 0.0, 0.5),
    "cab_lcd": ((0.05, 0.12, 0.18), 0.20, 0.0, 0.0, 0.5),
    "cab_lcd_green": ((0.05, 0.25, 0.10), 0.20, 0.0, 0.0, 0.5),
    "cab_fabric_grey": ((0.27, 0.28, 0.30), 0.97, 0.0, 0.0, 0.3),
    "cab_belt": ((0.08, 0.08, 0.10), 0.80, 0.0, 0.0, 0.4),
    "cab_headliner": ((0.60, 0.60, 0.58), 0.95, 0.0, 0.0, 0.3),
    "cab_dome": ((0.95, 0.95, 0.90), 0.30, 0.0, 0.0, 0.5),
    "lamp_lens": ((0.85, 0.85, 0.80), 0.10, 0.0, 0.0, 0.9),
    "amber_lens": ((0.90, 0.45, 0.02), 0.20, 0.0, 0.0, 0.9),
    "tail_lens": ((0.60, 0.03, 0.02), 0.20, 0.0, 0.0, 0.9),
}

_MATS = {}
_UNKNOWN = set()


def _set(bsdf, name, value):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = value


def studio_material(raw_name):
    key = re.sub(r"\.\d{3}$", "", raw_name or "")
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new("S_" + key)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if key in RULES:
        c, rough, metal, coat, spec = RULES[key]
    else:
        _UNKNOWN.add(key)
        c, rough, metal, coat, spec = (0.5, 0.5, 0.5), 0.5, 0.0, 0.0, 0.5
    _set(bsdf, "Base Color", (*c, 1.0))
    _set(bsdf, "Roughness", rough)
    _set(bsdf, "Metallic", metal)
    _set(bsdf, "Coat Weight", coat)
    _set(bsdf, "Coat Roughness", 0.15)
    _set(bsdf, "Specular IOR Level", spec)
    _MATS[key] = m
    return m


def remap_materials(objs):
    """Каждому слоту — материал по тегу. COLOR_0 не используется (затенение даёт Cycles)."""
    for o in objs:
        for slot in o.material_slots:
            slot.material = studio_material(slot.material.name if slot.material else "")
        # вершинные цвета выгрузки остаются в мешах, но материал их не читает


def load_scene():
    parts = []
    parts += place(imp(os.environ["BODYGLB"]), T(B(*PIV)))
    if os.environ.get("WITH_CHASSIS"):
        parts += place(imp(os.environ["WITH_CHASSIS"]), Matrix.Identity(4))
    return parts
    parts = []
    # шасси и рама — в своих координатах, без сдвига (как state_render)
    parts += place(imp(f"{S}/mounts/out/hd785_chassis.glb"), Matrix.Identity(4))
    parts += place(imp(f"{S}/frame2/out/hd785_frame.glb"), Matrix.Identity(4))
    # задний мост — сдвиг (0; 1,345; -2,10) Godot
    parts += place(imp(f"{S}/rear_axle_out/rear_axle.glb"), T(B(0, R, RZ)))
    # двигатель — в своих координатах (габарит внутри рамы, см. отчёт)
    parts += place(imp(f"{S}/engine_asm/out/engine_assembly.glb"), Matrix.Identity(4))
    # кабина: кузов (свежий cab3), приборная панель и органы управления (cab2)
    parts += place(imp(f"{S}/cab3/out/cab_body.glb"), Matrix.Identity(4))
    parts += place(imp(f"{S}/cab2/out/cab_dash.glb"), Matrix.Identity(4))
    parts += place(imp(f"{S}/cab2/out/cab_controls.glb"), Matrix.Identity(4))
    # кузов — сдвиг PIV
    parts += place(imp(f"{S}/body_v2/out/hd785_body.glb"), T(B(*PIV)))
    # колёса — как в state_render: передние, задние внутренние и наружные
    for sx in (-1, 1):
        flip = Matrix.Rotation(math.pi, 4, 'Z') if sx < 0 else Matrix.Identity(4)
        parts += place(imp(f"{WH}/hd785_wheel_front.glb"), T(B(sx * FX, R - 0.04, FZ)) @ flip)
        parts += place(imp(f"{WH}/hd785_wheel_inner.glb"), T(B(sx * RX[0], R - 0.04, RZ)) @ flip)
        parts += place(imp(f"{WH}/hd785_wheel_outer.glb"), T(B(sx * RX[1], R - 0.04, RZ)) @ flip)
    return parts


def ground():
    bpy.ops.mesh.primitive_plane_add(size=800, location=(0, 0, 0))
    g = bpy.context.active_object
    g.name = "ground"
    m = bpy.data.materials.new("S_ground")
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    _set(b, "Base Color", (0.30, 0.28, 0.25, 1.0))
    _set(b, "Roughness", 0.95)
    g.data.materials.append(m)


def world(scn, strength):
    """Нейтральный градиент: тёмно-серый низ → светло-серый горизонт → серо-голубой зенит."""
    w = bpy.data.worlds.new("studio_world")
    scn.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    bg.inputs["Strength"].default_value = strength
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.00, (0.10, 0.10, 0.11, 1.0)
    els[0].position = 0.00
    stops = [(0.00, (0.10, 0.10, 0.11)), (0.48, (0.50, 0.51, 0.53)), (0.52, (0.80, 0.81, 0.82)),
             (0.80, (0.58, 0.62, 0.67)), (1.00, (0.40, 0.45, 0.52))]
    while len(els) < len(stops):
        els.new(0.5)
    for i, (p, c) in enumerate(stops):
        els[i].position = p
        els[i].color = (*c, 1.0)


def sun(scn, to_sun_godot, strength, angle_deg):
    """Солнце: to_sun_godot — направление НА солнце (Godot). Свет идёт в обратную сторону."""
    d = B(*to_sun_godot).normalized()
    ld = bpy.data.lights.new("sun", 'SUN')
    ld.energy = strength
    ld.angle = math.radians(angle_deg)
    ld.color = (1.0, 0.97, 0.92)
    o = bpy.data.objects.new("sun", ld)
    scn.collection.objects.link(o)
    o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()


def softbox(scn, pos_godot, size, power):
    """Верхний мягкий источник: большой прямоугольник, смотрит вниз."""
    ld = bpy.data.lights.new("softbox", 'AREA')
    ld.shape = 'RECTANGLE'
    ld.size = size
    ld.size_y = size
    ld.energy = power
    ld.color = (1.0, 1.0, 1.0)
    o = bpy.data.objects.new("softbox", ld)
    scn.collection.objects.link(o)
    o.location = B(*pos_godot)


def camera(scn, dir_godot, dist, lens, up='Y'):
    d = Vector(dir_godot).normalized()
    cam_g = Vector(TARGET) + d * dist
    cd = bpy.data.cameras.new("cam")
    cd.lens = lens
    cd.sensor_width = 36.0
    cd.clip_start = 0.05
    cd.clip_end = 2000.0
    co = bpy.data.objects.new("cam", cd)
    scn.collection.objects.link(co)
    scn.camera = co
    co.location = B(*cam_g)
    dv = B(*TARGET) - co.location
    m3 = dv.to_track_quat('-Z', 'Y').to_matrix()
    if up == '-Y':
        # поворот кадра на 180° вокруг оси взгляда: нос машины оказывается вверху кадра
        m3 = m3 @ Matrix.Rotation(math.pi, 3, 'Z')
    co.rotation_euler = m3.to_euler()
    return co


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--views", default="front_left,rear_left,side_left,top")
    ap.add_argument("--res", nargs=2, type=int, default=[1600, 1000])
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--vt", default="AgX")
    ap.add_argument("--exposure", type=float, default=-0.35)
    ap.add_argument("--sun", type=float, default=4.0)
    ap.add_argument("--fill", type=float, default=2500.0)
    ap.add_argument("--world", type=float, default=0.9)
    ap.add_argument("--dist", type=float, default=15.0)
    ap.add_argument("--lens", type=float, default=35.0)
    ap.add_argument("--denoise", default="OPENIMAGEDENOISE")
    ap.add_argument("--blend", default="")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])

    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'

    parts = load_scene()
    remap_materials(parts)
    if _UNKNOWN:
        print("WARN: нет правила для материалов:", sorted(_UNKNOWN), flush=True)
    ground()
    world(scn, args.world)
    # солнце сзади-сверху слева (свет ложится на левый борт и заднюю часть; тени уходят вправо-вперёд)
    sun(scn, (0.45, 0.80, -0.40), args.sun, 1.2)
    softbox(scn, (0.0, 22.0, 0.0), 60.0, args.fill)

    c = scn.cycles
    c.device = 'CPU'
    c.samples = args.samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.01
    c.adaptive_min_samples = 16
    c.use_denoising = True
    try:
        c.denoiser = args.denoise
    except Exception as e:
        print("denoiser", args.denoise, "недоступен:", str(e)[:80], flush=True)
    c.max_bounces = 6
    c.diffuse_bounces = 3
    c.glossy_bounces = 4
    c.transmission_bounces = 4
    c.transparent_max_bounces = 8
    c.volume_bounces = 0
    scn.render.resolution_x, scn.render.resolution_y = args.res
    scn.render.resolution_percentage = 100
    scn.render.image_settings.file_format = 'PNG'
    scn.render.image_settings.color_depth = '8'
    scn.view_settings.view_transform = args.vt
    scn.view_settings.look = 'None'
    scn.view_settings.exposure = args.exposure
    scn.display_settings.display_device = 'sRGB'
    os.makedirs(args.out, exist_ok=True)
    if args.blend:
        bpy.ops.wm.save_as_mainfile(filepath=args.blend, copy=True)
    print("SCENE ready in %.1fs, parts=%d" % (time.time() - t0, len(parts)), flush=True)

    import json
    global TARGET
    for v in json.load(open(os.environ["VIEWS_JSON"])):
        TARGET = tuple(v["target"])
        cv = Vector(v["cam"]) - Vector(v["target"])
        co = camera(scn, tuple(cv.normalized()), cv.length, v.get("lens", args.lens))
        if v.get("res"):
            scn.render.resolution_x, scn.render.resolution_y = v["res"]
        else:
            scn.render.resolution_x, scn.render.resolution_y = args.res
        scn.render.filepath = os.path.join(args.out, v["name"] + ".png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print("VIEW %s in %.1fs" % (v["name"], time.time() - t), flush=True)
        bpy.data.objects.remove(co, do_unlink=True)
    print("DONE total %.1fs" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
