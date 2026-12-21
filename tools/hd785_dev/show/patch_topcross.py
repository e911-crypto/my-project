"""Верхняя поперечина портала рамы — по мануалу и каталогу (21.12.2026). Правка сцены без пересборки шасси:
  python3 patch_topcross.py <show.blend>

Было (hd785_frame.TOP_CROSS = z 1,765…2,586): короб поперечины 0,82 м по z, фланцы под задние опоры палубы — по центру
короба (z 1,96…2,39), спереди под коробом — наклонный лист с пятью отверстиями до z 2,80 над задней частью двигателя
(«размеры — ОЦЕНКА по рис. 440»). Так выход турбин некуда было вывести: до листа 0,18 / 0,32 м.
Источники (docs/measure/exhaust_J3510.md, «Поперечина рамы»):
  [М] SRU05910 стр. 159: торцевой фланец поперечины z 1,77…2,23, y 2,77…3,21 — в модуле рамы записано, но короб сделан глубже;
  [К441] рис. 441: поперечина — короб почти квадратного сечения, наклонного листа над двигателем нет;
  [Ф4] фото 4_right: задняя опора правой палубы z ≈ 1,65…2,00 (±0,1) — в модели была 1,96…2,39;
  [К632] вырез платформы 8A140 в заднем внутреннем углу ≈ 0,21 × 0,19 м — над кронштейном 561-46-81980 (место трубы выпуска),
  в модели был раздут до 0,24 × 0,59 м, чтобы обойти глубокую поперечину.
Стало: короб z 1,765…2,23 (передняя стенка 2,208…2,23, полки укорочены), наклонный лист снят, фланцы под опоры сдвинуты на
−0,178 м (центр 1,9975, фланец 1,7825…2,2125 — как [М]), кронштейн 561-46-81980 с болтами и шайбами — на −0,02 м (целиком на
полке). Задние опоры палубы — пересборкой add_deck.py с hd785_deck.ZC = 1,9975.
Оболочки рамы опознаются по рамке (x, y, z) — каждая проверяется на точное совпадение с ожидаемой рамкой ±1 мм."""
import bpy, sys, os, bmesh
from mathutils import Vector, Matrix

src = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src); bpy.context.preferences.filepaths.save_version = 0
C = bpy.data.collections["chassis"]
fr = [o for o in C.objects if o.name.startswith("frame_weldment")][0]
assert not fr.get("topcross_v1"), "уже сделано"
Z0, Z1_OLD, Z1_NEW = 1.765, 2.586, 2.23
DZ_WALL = Z1_NEW - Z1_OLD                   # −0,356
DZ_FL = (Z0 + Z1_NEW) / 2 - (Z0 + Z1_OLD) / 2   # −0,178
K = (Z1_NEW - 0.022 - (Z0 + 0.022)) / (Z1_OLD - 0.022 - (Z0 + 0.022))   # полки: z0 + t … z1 − t


def rng(c, lo, hi, tol=0.0015):
    return abs(min(c) - lo) < tol and abs(max(c) - hi) < tol


bm = bmesh.new(); bm.from_mesh(fr.data)
v0 = bm.calc_volume()
seen, shells = set(), []
bm.verts.ensure_lookup_table()
for v in bm.verts:
    if v.index in seen:
        continue
    st, comp = [v], []
    seen.add(v.index)
    while st:
        w = st.pop(); comp.append(w)
        for e in w.link_edges:
            u = e.other_vert(w)
            if u.index not in seen:
                seen.add(u.index); st.append(u)
    shells.append(comp)

done = {"wall": 0, "flange_box": 0, "sheet": 0, "deck_flange": 0}
kill = []
for comp in shells:
    xs = [q.co.x for q in comp]; zs = [-q.co.y for q in comp]; ys = [q.co.z for q in comp]
    inner = rng(xs, -0.670, 0.670) or rng(xs, -1.130, -0.890)
    if inner and rng(ys, 2.767, 3.207) and rng(zs, 2.564, 2.586):            # передняя стенка короба (и выноса)
        for q in comp:
            q.co.y -= DZ_WALL                                                 # Blender Y = −z
        done["wall"] += 1
    elif inner and (rng(ys, 2.767, 2.789) or rng(ys, 3.185, 3.207)) and rng(zs, 1.787, 2.564):   # полки
        for q in comp:
            z = -q.co.y
            q.co.y = -((Z0 + 0.022) + (z - (Z0 + 0.022)) * K)
        done["flange_box"] += 1
    elif rng(xs, -0.670, 0.670) and rng(ys, 2.441, 2.767, 0.003) and rng(zs, 2.573, 2.800, 0.003):   # наклонный лист
        kill.append(comp); done["sheet"] += 1
    elif (rng(xs, 0.890, 0.915) or rng(xs, -1.155, -1.130)) and rng(ys, 2.772, 3.202) and rng(zs, 1.961, 2.391):   # фланцы под опоры
        for q in comp:
            q.co.y -= DZ_FL
        done["deck_flange"] += 1
for comp in kill:
    bmesh.ops.delete(bm, geom=list({f for q in comp for f in q.link_faces}), context="FACES")
    bmesh.ops.delete(bm, geom=[q for q in comp if q.is_valid], context="VERTS")
v1 = bm.calc_volume()
nb = sum(1 for e in bm.edges if not e.is_manifold)
print("РАМА: стенок перенесено %(wall)d, полок укорочено %(flange_box)d, листов снято %(sheet)d, фланцев сдвинуто %(deck_flange)d" % done)
print("объём рамы %.4f -> %.4f м3, незамкнутых рёбер %d" % (v0, v1, nb))
assert done == {"wall": 2, "flange_box": 4, "sheet": 1, "deck_flange": 2}, "оболочки опознаны не так, как ожидалось"
assert nb == 0 and 0.0 < v0 - v1 < 0.08, "объём или замкнутость рамы после правки — не как ожидалось"
bm.to_mesh(fr.data); bm.free(); fr.data.update()
fr["topcross_v1"] = 1
# кронштейн 561-46-81980 и его болты / шайбы (J3100-118001 поз. 9–11) — на −0,02 м по z
T = Matrix.Translation(Vector((0.0, 0.02, 0.0)))                             # Blender +Y = −z
moved = 0
for o in C.objects:
    if o.type != "MESH" or "@J3100-118001" not in o.name:
        continue
    if not o.name.split("@")[0] in ("bracket", "bolt", "washer"):
        continue
    c = sum((o.matrix_world @ Vector(q) for q in o.bound_box), Vector()) / 8
    if -1.13 < c.x < -0.89 and 1.94 < -c.y < 2.26 and 3.20 < c.z < 3.26:
        o.matrix_world = T @ o.matrix_world; moved += 1
print("кронштейн 561-46-81980 и крепёж сдвинуты:", moved)
assert moved == 9, "ожидалось 9 деталей (кронштейн, 4 болта, 4 шайбы)"
bpy.ops.wm.save_as_mainfile(filepath=src); print("SAVED", src)
