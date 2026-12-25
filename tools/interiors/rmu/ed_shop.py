"""Правки общих скриптов под обставленный цех РМУ (после ed_off.py): python3 ed_shop.py <game>. Без assets/rooms/rmu_shop.scn игра рисует прежний цех."""
from ed_lib import *
ed("scripts/world/room_set.gd", [
    ("o.omni_range = 5.0;", "o.omni_range = p[3] if p.size() > 3 else 5.0;"),
    ("o.light_energy = 0.55;", "o.light_energy = p[4] if p.size() > 4 else 0.55;")])      # высокие светильники цеха и склада: свой радиус и сила
ed("scripts/world/warehouse.gd", [
    ("""	for x in range(-12, 13, 6):
		for z in [-8.5, 8.5]: k.box(M.steel, Vector3(0.35, 10, 0.35), o + Vector3(x, 5, z))
	k.box(M.grey, Vector3(26, 10, 0.12), o + Vector3(0, 5, 9));""",
     """	var shop := ResourceLoader.exists("res://assets/rooms/rmu_shop.scn")                   # каркас, стеллаж и отделка цеха — в модели rmu_shop
	for x in range(-12, 13, 6) if not shop else []:
		for z in [-8.5, 8.5]: k.box(M.steel, Vector3(0.35, 10, 0.35), o + Vector3(x, 5, z))
	k.box(M.grey, Vector3(26, 10, 0.12), o + Vector3(0, 5, 9));"""),
    ("""	for x in range(-11, -3, 4): k.box(M.steel_light, Vector3(0.1, 2.4, 0.8), o + Vector3(x, 1.2, 7.5))
	for lvl in 3: k.box(M.orange, Vector3(8.2, 0.08, 0.8), o + Vector3(-7, 0.25 + lvl * 0.8, 7.5))
""", """	if not shop:
		for x in range(-11, -3, 4): k.box(M.steel_light, Vector3(0.1, 2.4, 0.8), o + Vector3(x, 1.2, 7.5))
		for lvl in 3: k.box(M.orange, Vector3(8.2, 0.08, 0.8), o + Vector3(-7, 0.25 + lvl * 0.8, 7.5))
"""),
    ("""	_label("Склад РМУ (выданные комплекты)", o""", """	if not shop: _label("Склад РМУ (выданные комплекты)", o"""),
    ("""	rmu_point = o + Vector3(-7, 0, 6.2)
	var i := 0
	for key in slots:
		var it: Dictionary = inv.items[key]
""", """	rmu_point = o + Vector3(-7, 0, 6.2)
	var i := 0; var nf := 0; var no := 0
	for key in slots:
		var it: Dictionary = inv.items[key]
		if shop:                                                                            # свои ячейки: 10 × 3 на стеллаже комплектов, канистры — на поддоне-уловителе
			if it.kind == "filter": slots[key].rmu_pos = o + Vector3((-10.58 if nf % 10 < 5 else -10.44) + (nf % 10) * 0.78, 0.29 + ((nf / 10) % 3) * 0.8, 7.9); nf += 1
			else: slots[key].rmu_pos = o + Vector3(-12.2 + (no % 2) * 1.06, 0.355, 1.7 + ((no / 2) % 3) * 0.8); no += 1
			continue
""")])
p = "scripts/world/site_detail.gd"; t = open(G + "/" + p).read()
if "func _rmu_simple(" not in t:
    a = t.index("\tfor b in 3: k.box(M.steel_light, Vector3(5.5, 0.9, 0.5)"); b = t.index("\t# служебный блок: модель rmu_off.glb"); old = t[a:b]
    new = """	# цех: модель rmu_shop.glb (простенки, перемычки) и отделка assets/rooms/rmu_shop.scn; без них — простое оснащение коробками
	if ResourceLoader.exists("res://assets/rooms/rmu_shop.scn") and get_parent().has_method("_glb") and get_parent()._glb("rmu_shop", Vector3(o.x, 0, o.z)):
		for x in [-6.0, 0.0]: _flood(Vector3(o.x + x, y + 8.42, zf - 0.16), 2.4, 16.0)
	else: _rmu_simple(o, y, x0, x1, zb, zf)
"""
    f = t.index("## Кабинет инженера по планированию и учёту Еркабаева А.Е."); t = t[:a] + new + t[b:f] + """## Прожектор на фасаде над воротами: горит в тёмное время
func _flood(p: Vector3, energy: float, rng: float) -> void:
	k.box(M.dark_grey, Vector3(0.34, 0.24, 0.1), p, Vector3(0.6, 0, 0)); k.box(M.light, Vector3(0.29, 0.19, 0.01), p + Vector3(0, -0.03, -0.045), Vector3(0.6, 0, 0)); k.box(M.steel, Vector3(0.05, 0.05, 0.16), p + Vector3(0, 0.06, 0.09))
	_lamp(p + Vector3(0, -0.5, -1.6), energy, rng)

## Простое оснащение цеха (если модель rmu_shop не собрана)
func _rmu_simple(o: Vector3, y: float, x0: float, _x1: float, zb: float, zf: float) -> void:
""" + old + "\n" + t[f:]
    open(G + "/" + p + ".tmp", "w").write(t); os.replace(G + "/" + p + ".tmp", G + "/" + p); print(p, "цех перенесён")
