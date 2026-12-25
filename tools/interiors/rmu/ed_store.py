"""Правки общих скриптов под обставленный склад (после ed_shop.py): python3 ed_store.py <game>. Без assets/rooms/store_in.scn — прежний склад (кроме исправленного ската крыши)."""
from ed_lib import *
ed("scripts/world/warehouse.gd", [
    ("""	for x in range(-16, 17, 8):
		for z in [-8.0, 8.0]: k.box(M.steel, Vector3(0.3, H, 0.3), o + Vector3(x, H / 2, z))  # колонны""",
     """	var fine := ResourceLoader.exists("res://assets/rooms/store_in.scn")                     # каркас, стеллажи, посты и отделка — в модели store_in
	for x in range(-16, 17, 8):
		for z in [-8.0, 8.0]: k.box(M.steel, Vector3(0.3, H, 0.14 if fine else 0.3), o + Vector3(x, H / 2, z + (signf(z) * 0.085 if fine else 0.0)))  # колонны"""),
    ("""o + Vector3(-11, H / 2, -D / 2)); k.box(M.grey, Vector3(10.0, H, 0.12), o + Vector3(11, H / 2, -D / 2))""",
     """o + Vector3(-11, H / 2, -D / 2))
	if not fine: k.box(M.grey, Vector3(10.0, H, 0.12), o + Vector3(11, H / 2, -D / 2))
	else:                                                                                  # окно кабинета кладовщика: x 11,2…14,2, y 1,1…2,5
		for q in [[6.0, 11.2, 0.0, H], [14.2, 16.0, 0.0, H], [11.2, 14.2, 0.0, 1.1], [11.2, 14.2, 2.5, H]]: k.box(M.grey, Vector3(q[1] - q[0], q[3] - q[2], 0.12), o + Vector3((q[0] + q[1]) * 0.5, (q[2] + q[3]) * 0.5, -D / 2))"""),
    ("sz * D / 4), Vector3(-sz * 0.15, 0, 0))   # двускатная кровля", "sz * D / 4), Vector3(sz * 0.15, 0, 0))   # двускатная кровля: конёк выше карниза"),
    ("""	for row in 3:
		var z := 5.5 - row * 4.0
""", """	for row in 3 if not fine else 0:
		var z := 5.5 - row * 4.0
"""),
    ("""	k.box(M.steel, Vector3(3.0, 0.9, 1.2), o + Vector3(4, 0.45, -5.5)) """, """	if not fine: k.box(M.steel, Vector3(3.0, 0.9, 1.2), o + Vector3(4, 0.45, -5.5)) """),
    ("""	_label("СКЛАД ТМЦ И ГСМ", o + Vector3(0, H + 1.6, -D / 2), 1.0, Color(1, 0.8, 0.2))
	_label("Зона комплектации", o + Vector3(4, 1.8, -5.5), 0.35)
	_label("Масла и техжидкости (бочки 208 л)", o + Vector3(10, 2.6, 2), 0.4)
""", """	var ttl := _label("СКЛАД ТМЦ И ГСМ", o + Vector3(0, H - 0.75, -D / 2 - 0.075), 0.8, Color(0.93, 0.93, 0.9)); ttl.billboard = BaseMaterial3D.BILLBOARD_DISABLED; ttl.rotation.y = PI; ttl.outline_size = 0; ttl.double_sided = false; ttl.shaded = true      # вывеска на перемычке ворот
	if not fine:
		_label("Зона комплектации", o + Vector3(4, 1.8, -5.5), 0.35)
		_label("Масла и техжидкости (бочки 208 л)", o + Vector3(10, 2.6, 2), 0.4)
"""),
    ("""			_label(str(it.cat), s.pos""", """			if not fine: _label(str(it.cat), s.pos"""),
    ("""			s.pos = o + Vector3(7 + (oi % 2) * 4.5, 0.1, 5.5""", """			s.pos = o + Vector3(7 + (oi % 2) * 4.5, 0.355 if fine else 0.1, 5.5"""),
    ("""			_label(it.name.replace("Масло ", "")""", """			if not fine: _label(it.name.replace("Масло ", "")"""),
    ("""func _mm(it: Dictionary, small: bool) -> MultiMeshInstance3D:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D
	var mesh: Mesh
	if it.kind == "filter":
""", """## Модели запасов (assets/models/props/stock.glb): коробки фильтров с этикетками, бочки 208 л, канистры 20 л; начало координат — в середине предмета
const STOCK := "res://assets/models/props/stock"
var _stock := {}
func _stock_mesh(it: Dictionary, small: bool) -> Mesh:
	if _stock.is_empty():
		_stock["-"] = null
		if ResourceLoader.exists(STOCK + ".glb") and FileAccess.file_exists(STOCK + ".json"):
			var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(STOCK + ".json")); var sc: Node = (load(STOCK + ".glb") as PackedScene).instantiate(); var by := {}
			for q in sc.find_children("*", "MeshInstance3D", true, false): by[str(q.name)] = (q as MeshInstance3D).mesh
			for i in j.cats.size(): _stock["f:" + str(j.cats[i])] = by.get("box_%d" % i)
			for i in j.oils.size(): _stock["d:" + str(j.oils[i])] = by.get("drum_%d" % i); _stock["c:" + str(j.oils[i])] = by.get("can_%d" % i)
			sc.free()
	return _stock.get("f:" + str(it.cat) if it.kind == "filter" else ("c:" if small else "d:") + str(it.get("short", "")))

func _mm(it: Dictionary, small: bool) -> MultiMeshInstance3D:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D
	var mesh: Mesh = _stock_mesh(it, small)
	if mesh != null: pass
	elif it.kind == "filter":
"""),
    ("0.19 + (i / 9) * 0.4, ((i / 3) % 3) * 0.2 - 0.2)", "0.19 + (i / 9) * 0.4, ((i / 3) % 3) * 0.25 - 0.25)"),
    ("""func _label(text: String, pos: Vector3, size := 0.5""", """## Путь кладовщика от стола комплектации к ячейке — проходами между стеллажами, а не сквозь них
func store_path(take: Vector3) -> Array:
	return [_gy(origin + Vector3(1.9, 0, -6.4)), _gy(origin + Vector3(1.9, 0, -4.1)), _gy(origin + Vector3(3.4, 0, -3.4)), _gy(Vector3(origin.x + 3.4, 0, take.z)), take]

func _label(text: String, pos: Vector3, size := 0.5""")])
ed("scripts/sim/maintenance.gd", [
    ("""		await sk.walk_to(s.take)
		await sk.work(40.0)
		sk.hold(s.mm.multimesh.mesh)
		await sk.walk_to(wh.pick_point)
""", """		var way: Array = wh.store_path(s.take)
		await sk.walk_path(way)
		await sk.work(40.0)
		sk.hold(s.mm_rmu.multimesh.mesh)                     # масла — канистрой 20 л, а не бочкой
		way.reverse(); await sk.walk_path(way.slice(1) + [wh.pick_point])
""")])
ed("scripts/world/site_detail.gd", [
    ("""	var y := _y(o.x, o.z) + 0.2
	# освещение: подвесные светильники, свет горит постоянно
""", """	# модель store_in.glb (простенки, ворота, кабинет кладовщика) и обстановка assets/rooms/store_in.scn; без них — простое оснащение коробками
	if ResourceLoader.exists("res://assets/rooms/store_in.scn") and get_parent().has_method("_glb") and get_parent()._glb("store_in", Vector3(o.x, 0, o.z)):
		for x in [-3.05, 3.05]: _flood(Vector3(o.x + x, _y(o.x, o.z) + 5.62, o.z - 8.16), 1.8, 13.0)
		return
	var y := _y(o.x, o.z) + 0.2
	# освещение: подвесные светильники, свет горит постоянно
""")])
