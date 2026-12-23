"""Фотографическая съёмка двигателя (заказчик 23.12.2026: «снимки должны быть максимально реалистичными»): фактура эмали и литья, скруглённые блики на кромках, светлый цех,
тёмный глянцевый пол и транспортная подставка из бруса — как на фото такого же двигателя docs/reference/engine_photos/saa12v140e3_rear34.jpg. Подставка и цех — не детали двигателя.
Вызывается из unit_shots.py при PHOTO=1 после назначения материалов."""
import math
import os
import random
import re

import bpy
from mathutils import Vector as V

CAST = r"cylinder_block|head_body|gearcase|frontcover|housing|pan@|support|manifold|connector@|of_head|ocF|ocB|thermo|damper_body|adapter|main_cap|follower_cover|head_cover|turbo_|wp_|impeller|elbow|starter_nose|alt_(front|rear)|pump_body|valley_cover|bracket_cast|fan_case|elb"


def _n(nt, kind, **inp):
    n = nt.nodes.new("ShaderNode" + kind)
    for k, v in inp.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n


def dress(m, bevel=0.0007, dust=0.05, coat=0.35):
    """Фактура поверх готового материала: зерно литья (по pass_index детали), «апельсиновая корка» эмали, неровный глянец, лёгкая пыль сверху."""
    nt = m.node_tree; b = nt.nodes.get("Principled BSDF"); L = nt.links
    if not b or b.inputs["Base Color"].is_linked: return
    pos = _n(nt, "NewGeometry"); oi = _n(nt, "ObjectInfo"); col = tuple(b.inputs["Base Color"].default_value); ro = b.inputs["Roughness"].default_value; metal = b.inputs["Metallic"].default_value
    g1 = _n(nt, "TexNoise", Scale=650.0, Detail=3.0, Roughness=0.6); g2 = _n(nt, "TexNoise", Scale=120.0, Detail=2.0); g3 = _n(nt, "TexNoise", Scale=5.0, Detail=5.0, Roughness=0.62)
    for g in (g1, g2, g3): L.new(pos.outputs["Position"], g.inputs["Vector"])
    a = _n(nt, "Math", operation="MULTIPLY"); L.new(g1.outputs["Fac"], a.inputs[0]); L.new(oi.outputs["Object Index"], a.inputs[1])
    s = _n(nt, "Math", operation="MULTIPLY_ADD"); L.new(g2.outputs["Fac"], s.inputs[0]); s.inputs[1].default_value = 0.35; L.new(a.outputs[0], s.inputs[2])
    bp = _n(nt, "Bump", Strength=0.55, Distance=0.00022); L.new(s.outputs[0], bp.inputs["Height"])
    if bevel:
        bv = _n(nt, "Bevel", Radius=bevel, samples=3); L.new(bv.outputs["Normal"], bp.inputs["Normal"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"])
    r = _n(nt, "MapRange"); L.new(g3.outputs["Fac"], r.inputs["Value"]); r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = 0.3, 0.7; r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = max(ro - .07, .08), ro + .10; L.new(r.outputs["Result"], b.inputs["Roughness"])
    # пыль: только на гранях, смотрящих вверх
    sx = _n(nt, "SeparateXYZ"); L.new(pos.outputs["Normal"], sx.inputs[0]); up = _n(nt, "MapRange"); L.new(sx.outputs["Z"], up.inputs["Value"]); up.inputs["From Min"].default_value = 0.55; up.inputs["To Max"].default_value = dust * 2
    f = _n(nt, "Math", operation="MULTIPLY"); L.new(up.outputs["Result"], f.inputs[0]); L.new(g3.outputs["Fac"], f.inputs[1])
    mx = _n(nt, "Mix", data_type="RGBA"); L.new(f.outputs[0], mx.inputs["Factor"]); mx.inputs[6].default_value = col; mx.inputs[7].default_value = (.30, .285, .26, 1); L.new(mx.outputs[2], b.inputs["Base Color"])
    if coat and metal < .3 and ro < .5 and "Coat Weight" in b.inputs: b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.16


def _mat(name, col, rough, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; q = m.node_tree.nodes["Principled BSDF"].inputs; q["Base Color"].default_value = (*col, 1); q["Roughness"].default_value = rough; q["Metallic"].default_value = metal; return m


ENV = os.environ.get("HD785_ENV", "")                                   # папка со снимком цеха и фактурами (CC0, Poly Haven): photo_env.sh
KW = (0.967, 0.995, 1.042)                                               # баланс белого снимка цеха: пустой цех empty_warehouse_01, освещённость пола 3,76 / 3,65 / 3,49 → нейтральная
SKY = []                                                                 # яркость снимка цеха для камеры (вид снизу: потолок тёмный)
SPIN = []                                                                # узлы поворота цеха под ракурс


def _img(nt, f, data=False, **k):
    t = _n(nt, "TexImage", **k); t.image = bpy.data.images.load(os.path.join(ENV, f), check_existing=True)
    if data: t.image.colorspace_settings.name = "Non-Color"
    return t


def _mul(nt, a, b, fac=1.0):
    m = _n(nt, "Mix", data_type="RGBA", blend_type="MULTIPLY", clamp_result=False); m.inputs["Factor"].default_value = fac
    for q, i in ((a, 6), (b, 7)):
        if isinstance(q, tuple): m.inputs[i].default_value = (*q, 1)
        else: nt.links.new(q, m.inputs[i])
    return m.outputs[2]


def wood():
    """Сосновый брус: снимок древесины, волокно вдоль оси X бруса, у каждого бруса своё место на снимке и свой тон."""
    m = _mat("брус", (.6, .42, .24), .6); nt = m.node_tree; L = nt.links; b = nt.nodes["Principled BSDF"]; tc = _n(nt, "TexCoord"); oi = _n(nt, "ObjectInfo"); ad = _n(nt, "VectorMath", operation="ADD"); L.new(tc.outputs["Object"], ad.inputs[0])
    wn = _n(nt, "TexWhiteNoise", noise_dimensions="1D"); L.new(oi.outputs["Random"], wn.inputs["W"]); L.new(wn.outputs["Color"], ad.inputs[1]); mp = _n(nt, "Mapping"); mp.inputs["Scale"].default_value = (1.1, 1.9, 1.9); L.new(ad.outputs[0], mp.inputs["Vector"])
    T = [_img(nt, "plywood_%s.jpg" % k, k != "diffuse", projection="BOX", projection_blend=0.05) for k in ("diffuse", "rough")]
    for t in T: L.new(mp.outputs[0], t.inputs["Vector"])
    hs = _n(nt, "HueSaturation"); r = _n(nt, "MapRange"); L.new(oi.outputs["Random"], r.inputs["Value"]); r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = .82, 1.12; L.new(r.outputs[0], hs.inputs["Value"]); hs.inputs["Saturation"].default_value = .92
    L.new(_mul(nt, T[0].outputs["Color"], (2.15, 2.55, 3.0)), hs.inputs["Color"]); L.new(hs.outputs[0], b.inputs["Base Color"]); bw = _n(nt, "RGBToBW"); L.new(T[0].outputs["Color"], bw.inputs[0]); bp = _n(nt, "Bump", Strength=.5, Distance=.0012); L.new(bw.outputs[0], bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"]); return m


def beam(sc, m, c, s, name="подставка"):
    """Брус s = (вдоль x, вдоль y, высота) с центром c; ось X объекта — вдоль самой длинной стороны (волокно)."""
    k = max(range(3), key=lambda i: s[i]); a = (s, (s[1], s[0], s[2]), (s[2], s[1], s[0]))[k]; bpy.ops.mesh.primitive_cube_add(size=1.0, location=c); o = bpy.context.object; o.name = name; o.scale = a; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.rotation_euler = ((0, 0, 0), (0, 0, math.pi / 2), (0, math.pi / 2, 0))[k]; q = o.modifiers.new("f", "BEVEL"); q.width = 0.003; q.segments = 2; o.data.materials.append(m); return o


def hall(nt, vec, strength=1.0):
    """Цвет снимка цеха по направлению vec (гнездо), с поворотом под ракурс (SPIN) и балансом белого."""
    t = _n(nt, "TexEnvironment"); t.image = bpy.data.images.load(os.path.join(ENV, "warehouse_8k.hdr"), check_existing=True); r = _n(nt, "VectorRotate", rotation_type="Z_AXIS"); SPIN.append(r); nt.links.new(vec, r.inputs["Vector"]); nt.links.new(r.outputs[0], t.inputs["Vector"])
    return _mul(nt, t.outputs["Color"], tuple(k * strength for k in KW))


def shop(sc, zf, R=14.5, H=11.0, eye=1.6):
    """Цех вокруг двигателя: снимок спроецирован из точки съёмки (высота eye) на пол, стены (радиус R) и потолок — предметы на своих расстояниях. Стены видит только камера,
    светит сам снимок (мир). Пол — настоящий материал: цвет снимка, снятый с его освещённости, фактура бетона, тень и слабое отражение."""
    def direction(nt):
        g = _n(nt, "NewGeometry"); v = _n(nt, "VectorMath", operation="SUBTRACT"); nt.links.new(g.outputs["Position"], v.inputs[0]); v.inputs[1].default_value = (0, 0, zf + eye); return g, v.outputs[0]
    w = bpy.data.worlds.new("цех"); sc.world = w; w.use_nodes = True; nt = w.node_tree; tc = _n(nt, "TexCoord"); nt.links.new(hall(nt, tc.outputs["Generated"]), nt.nodes["Background"].inputs[0]); lp = _n(nt, "LightPath"); q = _n(nt, "Math", operation="MULTIPLY_ADD"); nt.links.new(lp.outputs["Is Camera Ray"], q.inputs[0]); q.inputs[1].default_value = 0.0; q.inputs[2].default_value = 1.0; nt.links.new(q.outputs[0], nt.nodes["Background"].inputs[1]); SKY.append(q)
    m = bpy.data.materials.new("стены цеха"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e = _n(nt, "Emission"); o_ = _n(nt, "OutputMaterial"); nt.links.new(e.outputs[0], o_.inputs[0]); nt.links.new(hall(nt, direction(nt)[1]), e.inputs[0]); m.cycles.emission_sampling = "NONE"
    bpy.ops.mesh.primitive_cylinder_add(vertices=256, radius=R, depth=H, location=(0, 0, zf + H / 2), end_fill_type="NGON"); D = bpy.context.object; D.name = "стены"; me = D.data; low = min(me.polygons, key=lambda f: f.center.z).index; import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[low]], context="FACES_ONLY"); bm.to_mesh(me); bm.free(); me.materials.append(m)
    for k in ("diffuse", "glossy", "transmission", "volume_scatter", "shadow"): setattr(D, "visible_" + k, False)
    F = _mat("пол цеха", (.3, .3, .3), .5); nt = F.node_tree; L = nt.links; b = nt.nodes["Principled BSDF"]; g, v = direction(nt); h = hall(nt, v); mp = _n(nt, "Mapping"); mp.inputs["Scale"].default_value = (1 / 3, 1 / 3, 1 / 3); mp.inputs["Rotation"].default_value = (0, 0, .35); L.new(g.outputs["Position"], mp.inputs["Vector"])
    T = {k: _img(nt, "concrete_%s.jpg" % k, k != "diffuse") for k in ("diffuse", "rough", "nor_gl")}
    for t in T.values(): L.new(mp.outputs[0], t.inputs["Vector"])
    det = _mul(nt, T["diffuse"].outputs["Color"], (1 / .092, 1 / .094, 1 / .087)); alb = _mul(nt, _mul(nt, h, (math.pi / 3.05 * .92,) * 3), det, .8); L.new(alb, b.inputs["Base Color"])
    r = _n(nt, "MapRange"); L.new(T["rough"].outputs["Color"], r.inputs["Value"]); r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = .25, .75; L.new(r.outputs[0], b.inputs["Roughness"]); b.inputs["Specular IOR Level"].default_value = .35
    nm = _n(nt, "NormalMap", uv_map=""); nm.space = "WORLD"; L.new(T["nor_gl"].outputs["Color"], nm.inputs["Color"]); nm.inputs["Strength"].default_value = .6; L.new(nm.outputs[0], b.inputs["Normal"])
    em = _n(nt, "Emission"); L.new(h, em.inputs[0]); ln = _n(nt, "VectorMath", operation="LENGTH"); L.new(g.outputs["Position"], ln.inputs[0]); q = _n(nt, "MapRange", interpolation_type="SMOOTHSTEP"); L.new(ln.outputs["Value"], q.inputs["Value"]); q.inputs["From Min"].default_value, q.inputs["From Max"].default_value = 4.5, R * .97
    ms = _n(nt, "MixShader"); L.new(q.outputs[0], ms.inputs[0]); L.new(b.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], nt.nodes["Material Output"].inputs[0]); F.cycles.emission_sampling = "NONE"
    bpy.ops.mesh.primitive_circle_add(vertices=256, radius=R, fill_type="NGON", location=(0, 0, zf)); o = bpy.context.object; o.name = "пол"; o.data.materials.append(F); return [o, D]


def seat(sc, x, y, hx, hy):
    """Высота опорной поверхности над торцом стойки (x ± hx, y ± hy): 35 лучей снизу; торец должен прилегать к плоской полке не меньше чем на 2/3 площади."""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); Z = []
    for i in range(7):
        for j in range(5):
            ok, p, *_, o, _m = sc.ray_cast(dg, V((x + hx * (i - 3) / 3 * .96, y + hy * (j - 2) / 2 * .96, -0.60)), V((0, 0, 1)), distance=1.0)
            if ok and "support_bracket" in o.name: Z.append(p.z)
    z = min(Z); n = sum(q - z < 0.0005 for q in Z); print("ОПОРА x %.3f y %.3f: полка z %.4f, прилегает %d из 35 точек" % (x, y, z, n))
    if n < 23: raise SystemExit("стойка не прилегает к лапе")
    return z


def studio(sc, feet, zf, x0, x1, floor=True):
    """feet — ((yf, z низа передней опоры), (x, y, z низа задних лап)); zf — пол; x0…x1 — длина подставки. Пол и подставка собираются в список, который прячется для вида снизу."""
    out = []
    if floor and any("support_bracket" in o.name for o in sc.objects):          # проба отдельных узлов: лап нет — подставка не нужна
        W = wood(); (yf, zt), (xr, yr, zr) = feet; zb = zf + 0.20          # yf, zt — продольные брусья под концами передней опоры; xr, yr, zr — задние лапы
        Lx, cx = x1 - x0, (x0 + x1) / 2; Y = yf + 0.12; xf = -0.77        # низкий поддон и четыре стойки: низ двигателя не закрыт
        for x, y0, wy in ((xf, yf, 0.12), (xr, yr, 0.108)):                # стойка — точно под опорной поверхностью лапы: высота лучом снизу по самой лапе, а не по её рамке
            for y in (-y0, y0):
                z = seat(sc, x, y, 0.075, wy / 2); out.append(beam(sc, W, (x, y, (z + zb + 0.10) / 2), (0.15, wy, z - zb - 0.10 - 0.0002)))
        for x in (xf, xr): out.append(beam(sc, W, (x, 0, zb + 0.0495), (0.20, 2 * Y + 0.10, 0.099)))   # поперечины под стойками
        for y in (-Y, 0.0, Y): out.append(beam(sc, W, (cx, y, zb - 0.0505), (Lx, 0.12, 0.10)))
        for i in range(3):
            for y in (-Y, 0.0, Y): out.append(beam(sc, W, (x0 + 0.08 + (Lx - 0.16) * i / 2, y, zf + 0.0495), (0.15, 0.13, 0.099)))
    out += shop(sc, zf)
    def area(p, t, sx, sy, e, col=(1, 1, 1)):
        l = bpy.data.lights.new("панель", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = sx, sy; l.energy = e; l.color = col; o = bpy.data.objects.new("панель", l); sc.collection.objects.link(o); o.location = p; o.rotation_euler = (V(p) - V(t)).to_track_quat("Z", "Y").to_euler(); o.visible_camera = False; return o
    return out, area


def aim(sc, area, room, key, C, T, zf, cam, back=235.0):
    """Свет под ракурс: большая мягкая панель сбоку-сверху от камеры и слабая с другой стороны; вид снизу — без пола и подставки; небольшая глубина резкости."""
    for o in key: bpy.data.objects.remove(o)
    key.clear(); d = (C - T).normalized(); below = C.z < zf; top = d.z > .9; s = V((0, 0, 1)).cross(d) if abs(d.z) < .9 else V((0, 1, 0)); s.normalize(); u = d.cross(s).normalized(); u = u if u.z > 0 or abs(d.z) > .9 else -u
    for o in room: o.hide_render = below and not o.name.startswith("стена")
    f = math.atan2(-d.y, -d.x) if abs(d.z) < .9 else 0.0
    for r in SPIN: r.inputs["Angle"].default_value = math.radians(180.0 - back) - f          # back — азимут снимка цеха (градусы от левого края развёртки), который окажется за двигателем
    near = (C - T).length < 2.0; KP, KF = float(os.environ.get("KEY", 300)) * (.55 if below else 1.0), float(os.environ.get("FILL", 90)) * (.55 if below else 1.0)
    for q in SKY: q.inputs[1].default_value = 2.2 if below else 0.0
    key.append(area(T + d * 3.4 - s * 2.9 + u * 2.6, T, 2.4, 1.6, KP, (1.0, .985, .965))); key.append(area(T + d * 3.8 + s * 3.2 + u * 0.9, T, 1.2, 2.2, KF, (.97, .985, 1.0)))
    if below: key.append(area(T + d * 5.5 + u * 1.5, T, 3.0, 3.0, 70))
    cam.dof.use_dof = True; cam.dof.focus_distance = (C - T).length - (0.0 if near else 0.45); cam.dof.aperture_fstop = 16.0 if near else float(os.environ.get("FSTOP", 5.6))
