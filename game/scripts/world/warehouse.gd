class_name Warehouse
extends Node3D
## Склад ТМЦ и ГСМ, склад РМУ, пост ТО и площадка отходов на территории РМУ (п. 77.12).
## Количество предметов на стеллажах и в зонах хранения всегда соответствует данным складского учёта:
## фильтры — по штукам, масла — бочками по 208 л (последняя — неполная), в РМУ — канистрами по 20 л.

const BARREL := 208.0
const CANISTER := 20.0
var inv: Inventory
var origin := Vector3(178, 0, 100)       # центр склада (компактная ремонтно-складская зона)
var bay := Vector3(140, 0, 74)          # пост ТО перед боксом РМУ
var bay2 := Vector3(178, 0, 72)         # второй пост ТО (развитие предприятия): открытая площадка с кран-балкой, заезд с запада
var post2_built := false
var waste_pos := Vector3(190, 0, 117)    # площадка временного хранения отходов — рядом с РМУ
var slots := {}        # key → {pos, mm (основной склад), mm_rmu}
var pick_point: Vector3
var rmu_point: Vector3
var waste_vis := {}    # категория → {fill: Node3D, label: Label3D, h: float}
var M: Dictionary
var _dirty := true
var mat_box: StandardMaterial3D
var oil_cols := {"15W40": Color(0.85, 0.62, 0.1), "TO4 10W": Color(0.12, 0.3, 0.7), "TO4 30": Color(0.1, 0.45, 0.75), "SNF": Color(0.15, 0.6, 0.25), "Смазка EP": Color(0.7, 0.12, 0.1)}

func _gy(p: Vector3) -> Vector3:
	return Vector3(p.x, G.world.terrain.height_at(p.x, p.z), p.z)

func setup(inventory: Inventory) -> void:
	inv = inventory
	M = Kit.mats()
	mat_box = StandardMaterial3D.new(); mat_box.albedo_color = Color(0.62, 0.48, 0.3); mat_box.roughness = 0.9
	origin = _gy(origin); bay = _gy(bay); bay2 = _gy(bay2); waste_pos = _gy(waste_pos)
	_build_shed()
	_build_rmu()
	var hm := Hamster.new(); hm.name = "Hamster"; add_child(hm); hm.position = _gy(Vector3(149.0, 0, 105.6)) + Vector3(0, 0.2, 0); hm.rotation.y = PI   # угол РМУ у дальней стены, лицом в помещение   # хомяк Свинёнок в кабинете механиков
	_build_waste()
	inv.changed.connect(func(): _dirty = true)

## Маршрут между складом и боксом РМУ: ворота склада → площадка → проём бокса РМУ → стеллаж выданных комплектов
func route_store_to_rmu() -> Array:
	return [_gy(origin + Vector3(4, 0, -6.5)), _gy(origin + Vector3(0, 0, -10.5)), _gy(Vector3(137.0, 0, 86.5)), _gy(Vector3(137.0, 0, 100.0)), rmu_point]
func route_rmu_to_store() -> Array:
	var r := route_store_to_rmu(); r.reverse(); return r

## Путь кладовщика от стола комплектации к ячейке — проходами между стеллажами, а не сквозь них
func store_path(take: Vector3) -> Array:
	return [_gy(origin + Vector3(1.9, 0, -6.4)), _gy(origin + Vector3(1.9, 0, -4.1)), _gy(origin + Vector3(3.4, 0, -3.4)), _gy(Vector3(origin.x + 3.4, 0, take.z)), take]

func _label(text: String, pos: Vector3, size := 0.5, col := Color.WHITE, parent: Node3D = self) -> Label3D:
	var l := Label3D.new(); l.text = text; l.pixel_size = size / 64.0; l.font_size = 64; l.modulate = col
	l.outline_size = 8; l.outline_modulate = Color(0, 0, 0, 0.8); l.billboard = BaseMaterial3D.BILLBOARD_ENABLED; l.position = pos
	parent.add_child(l); return l

## Склад ТМЦ и ГСМ: каркас, обшивка, кровля, стеллажи с ячейками по каталожным номерам, зона бочек
func _build_shed() -> void:
	var k := Kit.new(); var o := origin
	var W := 32.0; var D := 16.0; var H := 7.0
	k.box(TexLib.mat("concrete_shop"), Vector3(W + 1, 0.2, D + 1), o + Vector3(0, 0.1, 0))   # бетонный пол (фототекстура)
	var fine := ResourceLoader.exists("res://assets/rooms/store_in.scn")                     # каркас, стеллажи, посты и отделка — в модели store_in
	for x in range(-16, 17, 8):
		for z in [-8.0, 8.0] if not fine else []: k.box(M.steel, Vector3(0.3, H, 0.3), o + Vector3(x, H / 2, z))  # колонны (при подробной обстановке — внутри, под обшивкой)
	# наружная грань стен на прежнем месте (±8,06 и ±16,06), внутренняя при подробной обстановке отодвинута от листа отделки: в одной плоскости с ним стена мерцала полосами
	var wt := 0.09 if fine else 0.12
	var wc := 0.06 - wt * 0.5
	var zn := -D / 2 - wc
	k.box(M.grey, Vector3(W, H, wt), o + Vector3(0, H / 2, D / 2 + wc))                      # задняя стена
	for sx in [-1, 1]: k.box(M.grey, Vector3(wt, H, D), o + Vector3(sx * (W / 2 + wc), H / 2, 0))
	k.box(M.grey, Vector3(10.0, H, wt), o + Vector3(-11, H / 2, zn))
	if not fine: k.box(M.grey, Vector3(10.0, H, wt), o + Vector3(11, H / 2, zn))
	else:                                                                                  # окно кабинета кладовщика: x 11,2…14,2, y 1,1…2,5
		for q in [[6.0, 11.2, 0.0, H], [14.2, 16.0, 0.0, H], [11.2, 14.2, 0.0, 1.1], [11.2, 14.2, 2.5, H]]: k.box(M.grey, Vector3(q[1] - q[0], q[3] - q[2], wt), o + Vector3((q[0] + q[1]) * 0.5, (q[2] + q[3]) * 0.5, zn))
	k.box(M.dark_grey, Vector3(12.0, 1.5, wt), o + Vector3(0, H - 0.75, zn))                 # проём ворот
	ShedShell.store(self, o)                                                                 # обшивка, кровля, водостоки, цоколь
	for sz in [-1, 1] if not fine else []: k.box(M.blue, Vector3(W + 1.2, 0.15, D / 2 + 0.8), o + Vector3(0, H + 0.6, sz * D / 4), Vector3(sz * 0.15, 0, 0))   # двускатная кровля: конёк выше карниза
	# стеллажи: 3 ряда, по 4 яруса
	for row in 3 if not fine else 0:
		var z := 5.5 - row * 4.0
		for x in range(-14, 3, 4): k.box(M.steel_light, Vector3(0.1, 3.2, 1.0), o + Vector3(x, 1.6, z))
		for lvl in 4: k.box(M.orange, Vector3(16.2, 0.08, 1.0), o + Vector3(-6, 0.25 + lvl * 0.8, z))
	if not fine: k.box(M.steel, Vector3(3.0, 0.9, 1.2), o + Vector3(4, 0.45, -5.5))                       # стол комплектации
	k.build(self)
	var ttl := _label("СКЛАД ТМЦ И ГСМ", o + Vector3(0, H - 0.75, -D / 2 - 0.075), 0.8, Color(0.93, 0.93, 0.9)); ttl.billboard = BaseMaterial3D.BILLBOARD_DISABLED; ttl.rotation.y = PI; ttl.outline_size = 0; ttl.double_sided = false; ttl.shaded = true      # вывеска на перемычке ворот
	if not fine:
		_label("Зона комплектации", o + Vector3(4, 1.8, -5.5), 0.35)
		_label("Масла и техжидкости (бочки 208 л)", o + Vector3(10, 2.6, 2), 0.4)
	pick_point = o + Vector3(4, 0, -6.5)
	# ячейки: фильтры и РТИ — на стеллажах, масла — в зоне бочек
	var fi := 0; var oi := 0
	for key in inv.items:
		var it: Dictionary = inv.items[key]
		var s := {}
		if it.kind == "filter":
			var row := (fi / 16) % 3; var col := fi % 4; var lvl := (fi / 4) % 4
			s.pos = o + Vector3(-13 + col * 4.0, 0.3 + lvl * 0.8, 5.5 - row * 4.0)
			s.take = o + Vector3(-13 + col * 4.0, 0, 5.5 - row * 4.0 - 1.2)
			fi += 1
			if not fine: _label(str(it.cat), s.pos + Vector3(0, 0.55, -0.55), 0.18, Color(0.9, 0.95, 1.0))
		else:
			s.pos = o + Vector3(7 + (oi % 2) * 4.5, 0.355 if fine else 0.1, 5.5 - (oi / 2) * 3.4)
			s.take = s.pos + Vector3(0, 0, -1.6)
			oi += 1
			if not fine: _label(it.name.replace("Масло ", "") + "\n" + it.unit, s.pos + Vector3(0, 2.0, 0), 0.22, Color(0.9, 0.95, 1.0))
		s.mm = _mm(it, false); add_child(s.mm)
		s.mm_rmu = _mm(it, true); add_child(s.mm_rmu)
		slots[key] = s

## Модели запасов (assets/models/props/stock.glb): коробки фильтров с этикетками, бочки 208 л, канистры 20 л; начало координат — в середине предмета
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
		var b := BoxMesh.new(); b.size = Vector3(0.22, 0.26, 0.22); b.material = mat_box; mesh = b
	elif small:
		var c := BoxMesh.new(); c.size = Vector3(0.3, 0.38, 0.18)
		var cm := StandardMaterial3D.new(); cm.albedo_color = oil_cols.get(it.get("short", ""), Color(0.6, 0.6, 0.6)); cm.roughness = 0.5; c.material = cm; mesh = c
	else:
		var c := CylinderMesh.new(); c.top_radius = 0.29; c.bottom_radius = 0.29; c.height = 0.88; c.radial_segments = 14
		var cm := StandardMaterial3D.new(); cm.albedo_color = oil_cols.get(it.get("short", ""), Color(0.6, 0.6, 0.6)); cm.metallic = 0.5; cm.roughness = 0.45; c.material = cm; mesh = c
	mm.mesh = mesh
	var mi := MultiMeshInstance3D.new(); mi.multimesh = mm
	return mi

## Бокс РМУ: стеллаж склада РМУ (выданные комплекты), пост ТО
func _build_rmu() -> void:
	var k := Kit.new(); var o := _gy(Vector3(140, 0, 98))
	k.box(TexLib.mat("concrete_shop"), Vector3(26, 0.2, 18), o + Vector3(0, 0.1, 0))       # пол бокса РМУ (фототекстура)
	var shop := ResourceLoader.exists("res://assets/rooms/rmu_shop.scn")                   # каркас, стеллаж и отделка цеха — в модели rmu_shop
	for x in range(-12, 13, 6) if not shop else []:
		for z in [-8.5, 8.5]: k.box(M.steel, Vector3(0.35, 10, 0.35), o + Vector3(x, 5, z))
	# наружная грань стен на прежнем месте (±13,06 и 9,06), внутренняя при подробном цехе отодвинута от листа отделки: в одной плоскости с ним стена рябила сеткой
	var wt := 0.09 if shop else 0.12; var wc := 0.06 - wt * 0.5
	k.box(M.grey, Vector3(26, 10, wt), o + Vector3(0, 5, 9 + wc)); k.box(M.grey, Vector3(wt, 10, 18), o + Vector3(-13 - wc, 5, 0))
	# восточная стена — с окнами кабинетов старшего механика и инженера (z 5,0…6,4 и 0,6…2,0; y 1,1…2,5)
	k.box(M.grey, Vector3(wt, 1.1, 18), o + Vector3(13 + wc, 0.55, 0)); k.box(M.grey, Vector3(wt, 7.5, 18), o + Vector3(13 + wc, 6.25, 0))
	for p in [[-9.0, 0.6], [2.0, 5.0], [6.4, 9.0]]: k.box(M.grey, Vector3(wt, 1.4, p[1] - p[0]), o + Vector3(13 + wc, 1.8, (p[0] + p[1]) * 0.5))
	k.box(M.grey, Vector3(26.0, 0.06, 18.0), o + Vector3(0, 10.13, 0)); ShedShell.rmu(self, o)      # перекрытие; обшивка, двускатная кровля, водостоки, цоколь
	if not shop:
		for x in range(-11, -3, 4): k.box(M.steel_light, Vector3(0.1, 2.4, 0.8), o + Vector3(x, 1.2, 7.5))
		for lvl in 3: k.box(M.orange, Vector3(8.2, 0.08, 0.8), o + Vector3(-7, 0.25 + lvl * 0.8, 7.5))
	k.box(M.yellow, Vector3(9, 0.05, 14), _gy(bay) + Vector3(0, 0.03, 0))                  # разметка поста ТО
	k.build(self)
	if not shop: _label("Склад РМУ (выданные комплекты)", o + Vector3(-7, 2.8, 7.5), 0.35)
	_label("Пост ТО", bay + Vector3(0, 0.6, 7.5), 0.6, Color(1, 0.9, 0.3))
	rmu_point = o + Vector3(-7, 0, 6.2)
	var i := 0; var nf := 0; var no := 0
	for key in slots:
		var it: Dictionary = inv.items[key]
		if shop:                                                                            # свои ячейки: 10 × 3 на стеллаже комплектов, канистры — на поддоне-уловителе
			if it.kind == "filter": slots[key].rmu_pos = o + Vector3((-10.58 if nf % 10 < 5 else -10.44) + (nf % 10) * 0.78, 0.29 + ((nf / 10) % 3) * 0.8, 7.9); nf += 1
			else: slots[key].rmu_pos = o + Vector3(-12.2 + (no % 2) * 1.06, 0.355, 1.7 + ((no / 2) % 3) * 0.8); no += 1
			continue
		slots[key].rmu_pos = o + Vector3(-10.5 + (i % 8) * 1.0, 0.3 + ((i / 8) % 3) * 0.8, 7.5) if it.kind == "filter" else o + Vector3(-3 + (i % 3) * 1.1, 0.0, 6.5 - (i / 3 % 2) * 1.1)
		i += 1

## Второй пост ТО (развитие: «Дополнительный пост РМУ с кран-балкой»): бетонная площадка с разметкой, портал кран-балки
## над машиной (колонны, подкрановые балки, мост с талью), освещение. Машина встаёт носом на восток, заезд по прямой с запада
func build_post2() -> void:
	if post2_built: return
	post2_built = true
	var k := Kit.new(); var o := bay2
	k.box(TexLib.mat("concrete_shop"), Vector3(17, 0.16, 11), o + Vector3(0, 0.08, 0))                 # площадка поста
	for sz in [-1.0, 1.0]: k.box(M.yellow, Vector3(14, 0.03, 0.18), o + Vector3(0, 0.18, sz * 3.6))    # разметка
	for sx in [-1.0, 1.0]: k.box(M.yellow, Vector3(0.18, 0.03, 7.4), o + Vector3(sx * 7.0, 0.18, 0))
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]:
			k.box(M.steel, Vector3(0.4, 9.0, 0.4), o + Vector3(sx * 7.6, 4.5, sz * 4.6))                  # колонны портала
			k.box(M.grey, Vector3(0.9, 0.3, 0.9), o + Vector3(sx * 7.6, 0.15, sz * 4.6))                  # опорные плиты
	for sz in [-1.0, 1.0]: k.box(M.yellow, Vector3(16.0, 0.6, 0.45), o + Vector3(0, 9.2, sz * 4.6))   # подкрановые балки
	k.box(M.yellow, Vector3(0.6, 0.7, 9.8), o + Vector3(-1.5, 9.85, 0))                                # мост крана
	k.box(M.steel, Vector3(0.7, 0.6, 0.8), o + Vector3(-1.5, 9.25, 0.6))                                # таль
	k.box(M.steel_light, Vector3(0.05, 3.4, 0.05), o + Vector3(-1.5, 7.25, 0.6))                        # трос
	k.box(M.orange, Vector3(0.3, 0.35, 0.2), o + Vector3(-1.5, 5.4, 0.6))                               # крюковая подвеска
	for sx in [-1.0, 1.0]: k.box(M.light, Vector3(0.5, 0.15, 0.3), o + Vector3(sx * 4.0, 8.85, 0))      # светильники
	k.build(self)
	_label("Пост ТО №2 (кран-балка 10 т)", o + Vector3(0, 10.6, -4.6), 0.6, Color(1, 0.9, 0.3))

## Площадка отходов: маркированные контейнеры и ёмкость отработанного масла
func _build_waste() -> void:
	WastePad.build(self, waste_pos)

func add_container(cat: String, title: String, idx: int, _col: Color, tank := false) -> void:
	waste_vis[cat] = WastePad.tank(self, waste_pos, title) if tank else WastePad.container(self, waste_pos, idx, title)

func update_waste(cat: String, frac: float, txt: String) -> void:
	if not waste_vis.has(cat): return
	var w: Dictionary = waste_vis[cat]
	var hh: float = maxf(0.001, clampf(frac, 0.0, 1.0) * w.h)
	w.fill.scale = Vector3(1, hh, 1); w.fill.position = w.base + Vector3(0, hh / 2.0, 0)
	w.label.text = txt

func _process(_dt: float) -> void:
	if not _dirty or inv == null: return
	_dirty = false
	for key in slots:
		var s: Dictionary = slots[key]; var it: Dictionary = inv.items[key]
		_fill(s.mm.multimesh, it, inv.qty(inv.home(key), key), s.pos, false)
		_fill(s.mm_rmu.multimesh, it, inv.qty("rmu", key), s.rmu_pos, true)

## Расстановка предметов по фактическому остатку
func _fill(mm: MultiMesh, it: Dictionary, q: float, base: Vector3, rmu: bool) -> void:
	var n := 0
	if it.kind == "filter": n = int(round(q))
	else: n = int(ceil(q / (CANISTER if rmu else BARREL) - 1e-6))
	mm.instance_count = n
	for i in n:
		var p: Vector3
		if it.kind == "filter":
			p = base + Vector3((i % 6) * 0.26 - 0.65, 0.13 + (i / 24) * 0.27, ((i / 6) % 4) * 0.24 - 0.36) if not rmu else base + Vector3((i % 3) * 0.25 - 0.25, 0.13 + (i / 6) * 0.27, ((i / 3) % 2) * 0.24 - 0.12)
		elif rmu:
			p = base + Vector3((i % 3) * 0.33 - 0.33, 0.19 + (i / 9) * 0.4, ((i / 3) % 3) * 0.25 - 0.25)
		else:
			p = base + Vector3((i % 4) * 0.62 - 0.93, 0.44 + (i / 12) * 0.9, ((i / 4) % 3) * 0.62 - 0.62)
		mm.set_instance_transform(i, Transform3D(Basis(), p))

# ---------------------------------------------------------------------------------------------
## Работник (кладовщик, слесарь): простая фигура с анимацией ходьбы, переноска груза
class Worker extends Node3D:
	var person: Dictionary
	var carry: MeshInstance3D
	var legs: Array = []
	var walking := false
	var hidden_in_vehicle := false
	var t := 0.0
	var arms: Array = []      # [плечо, предплечье] ×2
	var shins: Array = []
	var feet: Array = []      # стопы (шарнир в голеностопе)
	var head_node: Node3D     # голова (для компенсации скручивания корпуса)
	var gait: Dictionary = {}  # индивидуальная осанка и походка (Staff.pose)
	var torso: Node3D
	var working := false
	var welding := false   # работа — сварка: электрододержатель, щиток на каске, дуга и искры
	## Показывать ли фигуры людей. false — карьер работает без видимых людей: осмотры, выезды, ремонт и маршруты идут как прежде,
	## фигура остаётся в мире (логика опирается на её место), но не рисуется и не бросает тень.
	static var figures: bool = false
	var _mute_t: float = 0.0
	func _mute() -> void:
		for g: GeometryInstance3D in find_children("*", "GeometryInstance3D", true, false):
			if not figures and g.layers != 0:
				g.set_meta("vis_layers", g.layers)
				g.layers = 0
			elif figures and g.has_meta("vis_layers"):
				g.layers = g.get_meta("vis_layers")
				g.remove_meta("vis_layers")
	static func set_figures(tree: SceneTree, on: bool) -> void:
		figures = on
		for w: Node in tree.get_nodes_in_group("workers_all"):
			w._mute()
	func _col(c: Color, r := 0.8) -> StandardMaterial3D:
		var m := StandardMaterial3D.new(); m.albedo_color = c; m.roughness = r; return m
	func _refl() -> StandardMaterial3D:   # световозвращающая лента
		var m := _col(Color(0.84, 0.85, 0.86), 0.3); m.metallic = 0.25; return m
	func _band(r: float, h: float, pos: Vector3, mat: Material) -> MeshInstance3D:
		var mi := MeshInstance3D.new(); var c := CylinderMesh.new(); c.top_radius = r; c.bottom_radius = r; c.height = h; c.radial_segments = 10; c.material = mat; mi.mesh = c; mi.position = pos; return mi
	## Куртка спецодежды: ИТР — тёмно-синяя с жёлтым воротником, клапанами карманов, кокеткой на спине и поясом;
	## рабочие — синяя с оранжевой кокеткой. Световозвращающая полоса по груди и спине.
	## ---- Тело: плавный торс из эллиптических сечений (плечи → грудь → талия → бёдра), без «коробок» ----
	const _KM := [[-0.09, 0.17, 0.11, 0.0], [0.03, 0.19, 0.122, 0.0], [0.14, 0.178, 0.112, 0.0], [0.22, 0.168, 0.106, 0.0], [0.36, 0.19, 0.12, 0.004],
		[0.42, 0.2, 0.128, 0.008], [0.47, 0.208, 0.126, 0.006], [0.54, 0.205, 0.114, 0.0], [0.575, 0.165, 0.092, 0.0], [0.6, 0.105, 0.072, 0.0],
		[0.625, 0.066, 0.062, 0.0], [0.65, 0.058, 0.056, 0.0]]
	const _KF := [[-0.09, 0.184, 0.118, 0.0], [0.03, 0.208, 0.13, 0.0], [0.14, 0.172, 0.112, 0.0], [0.22, 0.12, 0.088, 0.0], [0.33, 0.13, 0.1, 0.004],
		[0.41, 0.152, 0.138, 0.024], [0.46, 0.158, 0.142, 0.024], [0.52, 0.15, 0.112, 0.006], [0.56, 0.138, 0.092, 0.0], [0.585, 0.096, 0.072, 0.0],
		[0.61, 0.058, 0.056, 0.0], [0.65, 0.05, 0.05, 0.0]]
	func _prof(y: float, fem: bool) -> Vector3:
		var K: Array = _KF if fem else _KM
		if y <= K[0][0]: return Vector3(K[0][1], K[0][2], K[0][3])
		for i in range(1, K.size()):
			if y <= K[i][0]:
				var t: float = smoothstep(0.0, 1.0, (y - K[i - 1][0]) / (K[i][0] - K[i - 1][0]))
				return Vector3(lerpf(K[i - 1][1], K[i][1], t), lerpf(K[i - 1][2], K[i][2], t), lerpf(K[i - 1][3], K[i][3], t))
		return Vector3(K[-1][1], K[-1][2], K[-1][3])
	## Слой одежды на торсе от высоты y0 до y1 с «толщиной» grow; th0..th1 — сектор по окружности (0 — вперёд, π — назад)
	func _loft(k: Kit, mat: Material, y0: float, y1: float, grow: float, fem: bool, sx := 1.0, th0 := 0.0, th1 := TAU, rings := 10, seg := 28) -> void:
		var P: Array = []
		for i in rings + 1:
			var y := lerpf(y0, y1, float(i) / rings); var pr := _prof(y, fem); var row: Array = []
			for j in seg + 1:
				var th := lerpf(th0, th1, float(j) / seg); var sn := sin(th); var cs := cos(th)
				var ex := signf(sn) * pow(absf(sn), 2.0 / 2.6); var ez := signf(cs) * pow(absf(cs), 2.0 / 2.6)
				row.append(Vector3((pr.x * sx + grow) * ex, y, pr.z + (pr.y + grow) * ez - 0.0))
			P.append(row)
		var vs := PackedVector3Array(); var ns := PackedVector3Array(); var uv := PackedVector2Array(); var ind := PackedInt32Array()
		for i in rings + 1:
			for j in seg + 1:
				var a: Vector3 = P[i][j]; var up: Vector3 = P[mini(i + 1, rings)][j] - P[maxi(i - 1, 0)][j]; var rt: Vector3 = P[i][mini(j + 1, seg)] - P[i][maxi(j - 1, 0)]
				var n := rt.cross(up).normalized()
				if n.dot(Vector3(a.x, 0.0, a.z - _prof(a.y, fem).z)) < 0.0: n = -n
				vs.append(a); ns.append(n); uv.append(Vector2.ZERO)
		for i in rings:
			for j in seg:
				var a := i * (seg + 1) + j; var b := a + 1; var c := a + seg + 2; var d := a + seg + 1
				for tri in [[a, b, c], [a, c, d]]:
					var g: Vector3 = (vs[tri[1]] - vs[tri[0]]).cross(vs[tri[2]] - vs[tri[0]])
					if g.dot(ns[tri[0]]) > 0.0: ind.append_array([tri[0], tri[2], tri[1]])
					else: ind.append_array(tri)
		var arr := []; arr.resize(Mesh.ARRAY_MAX); arr[Mesh.ARRAY_VERTEX] = vs; arr[Mesh.ARRAY_NORMAL] = ns; arr[Mesh.ARRAY_TEX_UV] = uv; arr[Mesh.ARRAY_INDEX] = ind
		k._append(mat, arr, Transform3D.IDENTITY)
	## Торс с одеждой: ИТР — тёмно-синяя куртка с жёлтыми воротником, поясом, кокеткой на спине и клапанами карманов; рабочие — синяя с оранжевой кокеткой;
	## у всех световозвращающая полоса. Без спецодежды — торс в цвете одежды (жилет — если задан).
	func _body(k: Kit, cloth: Material, kind: String, fem: bool, sx: float, vest: Material) -> void:
		_loft(k, cloth, -0.09, 0.65, 0.0, fem, sx, 0.0, TAU, 16, 32)
		var st := _refl()
		if kind == "itr":
			var y := _col(Color(0.96, 0.76, 0.05))
			_loft(k, st, 0.4, 0.445, 0.013, fem, sx); _loft(k, y, 0.575, 0.625, 0.012, fem, sx); _loft(k, y, -0.09, -0.045, 0.012, fem, sx)
			_loft(k, y, 0.5, 0.575, 0.012, fem, sx, PI * 0.5, PI * 1.5)                                       # жёлтая кокетка на спине
			for sg in [-1.0, 1.0]: k.box(y, Vector3(0.1 * sx, 0.04, 0.012), Vector3(sg * 0.085 * sx, 0.355, _prof(0.355, fem).z + 0.006 + 0.002))   # клапаны карманов
		elif kind == "work":
			_loft(k, _col(Color(0.98, 0.42, 0.03)), 0.5, 0.585, 0.012, fem, sx)                                # оранжевая кокетка
			_loft(k, st, 0.435, 0.48, 0.014, fem, sx); _loft(k, _col(Color(0.11, 0.15, 0.4)), 0.58, 0.625, 0.012, fem, sx)
		if kind != "":
			var dk := _col(Color(0.03, 0.09, 0.07) if kind == "itr" else Color(0.05, 0.07, 0.24))
			for yy in [0.06, 0.2, 0.34, 0.47]:                                                                  # планка застёжки-молнии
				var pf := _prof(yy, fem); k.box(dk, Vector3(0.016, 0.145, 0.008), Vector3(0, yy, pf.z + pf.y + 0.004))
			if kind == "work":
				for sg in [-1.0, 1.0]:                                                                           # накладные карманы
					var pf2 := _prof(0.37, fem); k.box(dk, Vector3(0.095 * sx, 0.105, 0.012), Vector3(sg * 0.088 * sx, 0.37, pf2.z + pf2.y + 0.004))
			for sg in [-1.0, 1.0]:                                                                               # боковые карманы
				var pf3 := _prof(0.08, fem); k.box(dk, Vector3(0.085 * sx, 0.012, 0.01), Vector3(sg * 0.1 * sx, 0.1, pf3.z + pf3.y - 0.002))
		if kind != "" and false: pass
		elif vest != null:
			_loft(k, vest, 0.17, 0.52, 0.011, fem, sx); _loft(k, Kit.mats().white, 0.21, 0.245, 0.016, fem, sx); _loft(k, Kit.mats().white, 0.36, 0.395, 0.016, fem, sx)
	## Каска (СОМЗ-55) по посадке на голове: ободок на уровне лба на ширину двух пальцев над бровями, спереди выше, сзади опускается к затылку;
	## корпус эллиптический (≈ 22 × 27 см), купол с тремя рёбрами жёсткости, короткий козырёк. Материал двусторонний.
	func _helmet(torso_node: Node3D, hm: StandardMaterial3D, eye_y: float) -> void:
		hm.cull_mode = BaseMaterial3D.CULL_DISABLED; hm.roughness = 0.3
		var piv := Node3D.new(); piv.position = Vector3(0, eye_y + 0.034, -0.012); piv.rotation.x = -0.1; piv.scale = Vector3(0.88, 1.0, 1.06); torso_node.add_child(piv)
		var kh := Kit.new()
		var prof := PackedVector2Array([Vector2(0.118, -0.012), Vector2(0.122, 0.008), Vector2(0.12, 0.034), Vector2(0.113, 0.062), Vector2(0.101, 0.088), Vector2(0.08, 0.109), Vector2(0.051, 0.122), Vector2(0.02, 0.128), Vector2(0.0, 0.129)])
		kh.lathe(hm, prof, Vector3.ZERO, 40, Vector3(0, 0, PI / 2))
		kh.cyl(hm, 0.124, 0.127, 0.012, Vector3(0, -0.004, 0), Vector3.ZERO, 40)                                                   # ободок
		kh.sphere(hm, 0.115, Vector3(0, -0.004, 0.085), Vector3(0.95, 0.06, 0.55), 20)                                              # козырёк
		for off in [-0.03, 0.0, 0.03]:                                                                                            # рёбра жёсткости вдоль купола
			var pts := []
			for q in 11:
				var a := lerpf(-1.32, 1.32, float(q) / 10.0)
				pts.append(Vector3(off, cos(a) * 0.126 * (0.93 if off != 0.0 else 1.0) + 0.001, sin(a) * 0.12 + 0.002))
			kh.tube(hm, pts, 0.0055, 6)
		kh.build(piv)
	## Голова по фотографии: линия зрачков на высоте 0,79 м от основания торса; каска — куполом над бровями (на рабочем месте все в касках)
	func _attach_head(scene: PackedScene, hm: Material, helmet: bool) -> void:
		var hd: Node3D = scene.instantiate(); hd.position = Vector3(0, 0.79, 0); torso.add_child(hd); head_node = hd
		if not helmet: return
		_helmet(torso, hm as StandardMaterial3D, 0.79)
	## ============ Скелетная фигура (Blender → GLB): 49 костей, пальцы, каска; голова с лицом по фото крепится к кости head ============
	var skel: Skeleton3D
	var bi := {}
	var head_off := Transform3D.IDENTITY
	const CLOTH_SH := preload("res://shaders/cloth.gdshader")
	const ITEM_SH := preload("res://shaders/cloth_item.gdshader")         # повседневная одежда (текстуры вещей)
	static var _item_cache := {}
	static func _item_mat(tex: Texture2D, ntex: Texture2D, tint := Color(0, 0, 0, 0), tint_ref := 0.3, denim := false) -> ShaderMaterial:
		var key := "%s_%s_%s_%s" % [tex.get_rid() if tex else 0, ntex.get_rid() if ntex else 0, tint.to_html(), denim]
		if _item_cache.has(key): return _item_cache[key]
		var sm := ShaderMaterial.new(); sm.shader = ITEM_SH
		if denim and PBR.tex("denim_twill", "diff") != null:   # джинсы: детальное плетение (фото твила, CC0) поверх рисунка вещи
			sm.set_shader_parameter("detail_alb", PBR.tex("denim_twill", "diff")); sm.set_shader_parameter("detail_nrm", PBR.tex("denim_twill", "nor"))
			sm.set_shader_parameter("detail_arm", PBR.tex("denim_twill", "arm")); sm.set_shader_parameter("detail_k", 1.0)
		sm.set_shader_parameter("albedo_tex", tex)
		if tint.a > 0.0: sm.set_shader_parameter("tint", tint); sm.set_shader_parameter("tint_ref", tint_ref)
		if ntex: sm.set_shader_parameter("normal_tex", ntex)
		else: sm.set_shader_parameter("use_normal", 0.0)
		_item_cache[key] = sm
		return sm
	## Повседневный комплект вне смены (городок, столовая, общежитие): у женщин — футболка и джинсы, у мужчин — рубашка
	## или футболка с джинсами (по имени, чтобы человек всегда был одет одинаково)
	static func casual_outfit(p: Dictionary) -> String:
		if p.get("female", false): return "casual1"
		return ["casual1", "casual2"][abs(hash(str(p.get("name", "")))) % 2]
	const HAIR_SH := preload("res://shaders/hair.gdshader")
	const HAIR_FRINGE_SH := preload("res://shaders/hair_fringe.gdshader")
	## Второй проход для причёсок из карточек прядей: мягкие полупрозрачные кончики (те же параметры, что у основного материала)
	static func _hair_fringe(hsm: ShaderMaterial) -> void:
		if G.world != null and G.world.args.has("nofringe"): return       # отладка: без второго прохода
		var fm := ShaderMaterial.new(); fm.shader = HAIR_FRINGE_SH
		for nm in ["hair_color", "hair_tex", "use_tex", "amp", "tex_lum", "rough"]:
			var v = hsm.get_shader_parameter(nm)
			if v != null: fm.set_shader_parameter(nm, v)
		hsm.next_pass = fm
	var cloth_mi: MeshInstance3D = null
	var hair_mi: Array = []
	static var _cloth_cache := {}
	static var _strand_cache := {}
	## Сетка волос → отдельные пряди: связные ленты (объединение по треугольникам); цвет вершины: R — случайное число пряди,
	## G — положение вдоль пряди (0 у корня, 1 у кончика). Шейдер волос качает каждую прядь по-своему.
	static func _hair_strands(src: Mesh) -> Mesh:
		if src == null: return src
		if _strand_cache.has(src): return _strand_cache[src]
		var am := ArrayMesh.new()
		for si in src.get_surface_count():
			var arr := src.surface_get_arrays(si)
			var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
			var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX] if arr[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
			var n := v.size()
			var par := PackedInt32Array(); par.resize(n)
			for i in n: par[i] = i
			for k in range(0, idx.size(), 3):
				for e in 2:
					var a := idx[k]; var b := idx[k + 1 + e]
					while par[a] != a: par[a] = par[par[a]]; a = par[a]
					while par[b] != b: par[b] = par[par[b]]; b = par[b]
					if a != b: par[maxi(a, b)] = mini(a, b)
			var root := PackedInt32Array(); root.resize(n)
			var ytop := {}; var ybot := {}
			for i in n:
				var r := i
				while par[r] != r: r = par[r]
				root[i] = r
				ytop[r] = maxf(float(ytop.get(r, -1e9)), v[i].y); ybot[r] = minf(float(ybot.get(r, 1e9)), v[i].y)
			var col := PackedColorArray(); col.resize(n)
			for i in n:
				var r := root[i]; var top: float = ytop[r]; var bot: float = ybot[r]
				var rnd := float(abs(hash(r * 7919)) % 1000) / 1000.0
				col[i] = Color(rnd, clampf((top - v[i].y) / maxf(0.01, top - bot), 0.0, 1.0), 0.0, 1.0)
			arr[Mesh.ARRAY_COLOR] = col
			_hair_layers(arr, n)                       # густота: к каждой ленте — внешний и внутренний слой со сдвигом
			am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
			am.surface_set_material(si, src.surface_get_material(si))
		_strand_cache[src] = am
		return am
	## Густота причёски из карточек (как в играх: много слоёв прядей вместо одного полотна): каждая лента получает
	## внешний (+4,5 мм) и внутренний (−3,5 мм, у корней — снаружи) слой, сдвинутые вбок на ±6 мм, со своей случайной
	## фазой движения и оттенком — объём и глубина, рисунок прядей не повторяется
	const HAIR_C := Vector3(0.0, 0.035, -0.075)
	static func _hair_layers(arr: Array, n: int) -> void:
		var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var col: PackedColorArray = arr[Mesh.ARRAY_COLOR]
		var out_v := PackedVector3Array(v); var out_c := PackedColorArray(col)
		for L in [1, 2]:
			for i in n:
				var p: Vector3 = v[i]; var rc := p - HAIR_C
				var k := clampf((-rc.y) / 0.12, 0.0, 1.0)
				var nr := (rc.lerp(Vector3(rc.x, 0.0, rc.z), k)).normalized()
				var lat := Vector3.UP.cross(nr); lat = lat.normalized() if lat.length() > 0.01 else Vector3.RIGHT
				var tt: float = col[i].g
				var dn: float = 0.0045 if L == 1 else (-0.0035 if tt > 0.3 else 0.002)
				out_v.append(p + nr * dn + lat * (0.006 if L == 1 else -0.006))
				var c: Color = col[i]; out_c.append(Color(fposmod(c.r + 0.37 * L, 1.0), c.g, c.b, c.a))
		arr[Mesh.ARRAY_VERTEX] = out_v; arr[Mesh.ARRAY_COLOR] = out_c
		for ch in [Mesh.ARRAY_NORMAL, Mesh.ARRAY_TANGENT, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_TEX_UV2, Mesh.ARRAY_BONES, Mesh.ARRAY_WEIGHTS]:
			if arr[ch] == null: continue
			var a = arr[ch]; var b = a.duplicate()
			b.append_array(a); b.append_array(a)
			arr[ch] = b
		if arr[Mesh.ARRAY_INDEX] != null:
			var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX]; var oi := PackedInt32Array(idx)
			for L in [1, 2]:
				for x in idx: oi.append(x + n * L)
			arr[Mesh.ARRAY_INDEX] = oi
	## Лак для ногтей сотрудницы (по имени — постоянный): нюдовый розовый, красный, бордовый, пудровый, френч (a = 2)
	static func _polish(p: Dictionary) -> Color:
		var pal := [Color(0.86, 0.56, 0.55, 1.0), Color(0.72, 0.04, 0.08, 1.0), Color(0.40, 0.04, 0.12, 1.0), Color(0.92, 0.66, 0.68, 1.0), Color(0.93, 0.78, 0.74, 2.0)]
		return pal[abs(hash(str(p.get("name", "")))) % pal.size()]
	## Материал ткани спецовки: фото саржи по развёртке + вторичная динамика (ветер, инерция, заломы на сгибах)
	## Запылённость спецодежды по работе: карьер, шинный участок, РМУ — заметно; склад, автобус — меньше; ИТР — чуть-чуть
	static func _dirt_k(p: Dictionary) -> float:
		var k: float = {"pit": 0.6, "tire": 0.55, "rmb": 0.5, "store": 0.32, "supply": 0.3, "bus": 0.25, "camp": 0.25, "hse": 0.2}.get(str(p.get("dept", "")), 0.1)
		if Staff.uniform_kind(p) == "itr": k *= 0.4
		return clampf(k + (float(abs(hash(str(p.get("name", "")))) % 100) / 100.0 - 0.5) * 0.24, 0.0, 0.8)
	static func _cloth_mat(col: Color, reflect: bool) -> ShaderMaterial:
		var key := "%s_%s" % [col.to_html(), reflect]
		if _cloth_cache.has(key): return _cloth_cache[key]
		var sm := ShaderMaterial.new(); sm.shader = CLOTH_SH
		sm.set_shader_parameter("cloth_color", col)
		sm.set_shader_parameter("fab_n", PBR.tex("denim_fabric", "nor")); sm.set_shader_parameter("fab_arm", PBR.tex("denim_fabric", "arm"))
		sm.set_shader_parameter("uv_k", 10.0); sm.set_shader_parameter("nscale", 0.25 if reflect else 0.9)
		sm.set_shader_parameter("metal", 0.0); sm.set_shader_parameter("rough_fixed", 0.55 if reflect else -1.0)
		_cloth_cache[key] = sm
		return sm
	# ---- вторичная динамика: ткань, волосы, мягкие ткани (пружины по ускорениям), ветер в помещении выключен
	var _dyn_init := false
	var _p_prev := Vector3.ZERO; var _v_prev := Vector3.ZERO
	var _cl_off := Vector3.ZERO; var _cl_vel := Vector3.ZERO
	var _hr_prev := Vector3.ZERO; var _hr_vprev := Vector3.ZERO; var _hr_off := Vector3.ZERO; var _hr_vel := Vector3.ZERO; var _hr_acc := Vector3.ZERO
	var _hair_len := 0.24          # длина прядей причёски, м (длинные волосы ниже плеч — 0,84): мягче пружина, больше размах
	var soft: Array = []
	## Параметры мягких тканей по биомеханике ходьбы в плотной одежде: у женщин ткани легче и подвижнее — ниже частота,
	## мягче затухание, больше смещение (грудь до 2 см, ягодицы до 1,8 см); у мужчин — до 0,8 см, жёстче.
	const SOFT_F := {"soft_chest": [3.2, 0.16, 0.060], "soft_belly": [3.6, 0.22, 0.036], "soft_glute.L": [3.8, 0.18, 0.054], "soft_glute.R": [3.8, 0.18, 0.054]}   # ход кости; поверхность (веса 0,4–0,6) — 2–3,5 см
	const SOFT_M := {"soft_chest": [5.0, 0.30, 0.008], "soft_belly": [3.6, 0.22, 0.012], "soft_glute.L": [5.5, 0.30, 0.008], "soft_glute.R": [5.5, 0.30, 0.008]}
	func _soft_init() -> void:
		var fem: bool = person.get("female", false)
		for nm in ["soft_chest", "soft_belly", "soft_glute.L", "soft_glute.R"]:
			if not bi.has(nm): continue
			var idx: int = bi[nm]
			var pr: Array = (SOFT_F if fem else SOFT_M)[nm]
			soft.append({"i": idx, "par": skel.get_bone_parent(idx), "rest": skel.get_bone_rest(idx).origin, "x": Vector3.ZERO, "v": Vector3.ZERO,
				"w": TAU * float(pr[0]), "z": float(pr[1]), "lim": float(pr[2]), "pp": Vector3.ZERO, "pv": Vector3.ZERO, "ok": false})
	func _dyn(dt: float) -> void:
		if dt <= 0.0: return
		dt = minf(dt, 0.05)
		var cam_ := get_viewport().get_camera_3d()
		var near := cam_ != null and global_position.distance_squared_to(cam_.global_position) < 1600.0     # ближе 40 м
		var gp := global_position
		if skel != null and bi.has("pelvis"): gp = skel.global_transform * skel.get_bone_global_pose(bi["pelvis"]).origin   # таз: присед, толчок, приземление
		if not _dyn_init: _p_prev = gp; _v_prev = Vector3.ZERO; _dyn_init = true
		var vel := (gp - _p_prev) / dt; var acc := (vel - _v_prev) / dt
		_p_prev = gp; _v_prev = _v_prev.lerp(vel, minf(1.0, dt * 12.0))
		acc = acc.limit_length(25.0)
		# ткань: подол и брючины отстают при разгоне/остановке (пружина ~2,2 Гц, демпфирование 0,35); у мужчин — свободнее
		# и заметнее (1,9 Гц, демпфирование 0,28, отклик ×1,7, ход до 7 см)
		if cloth_mi != null:
			var male_c: bool = not bool(person.get("female", false))
			var w0 := TAU * (1.9 if male_c else 2.2)
			_cl_vel += (-_cl_off * w0 * w0 - _cl_vel * 2.0 * (0.28 if male_c else 0.35) * w0 - acc * (1.55 if male_c else 0.9)) * dt
			_cl_off = (_cl_off + _cl_vel * dt).limit_length(0.07 if male_c else 0.045)
			if near:
				cloth_mi.set_instance_shader_parameter("sway", global_transform.basis.inverse() * _cl_off)
				cloth_mi.set_instance_shader_parameter("bend", _bends())
				cloth_mi.set_instance_shader_parameter("hip_bend", 1.0 if not seat.is_empty() else 0.0)
				cloth_mi.set_instance_shader_parameter("hip_flex", Vector2(_hip_flex("L"), _hip_flex("R")))
		# волосы: кончики отстают от движения точки у кончиков (учитывает и повороты головы)
		if not hair_mi.is_empty() and head_node != null and near:
			var tip: Vector3 = head_node.global_transform * Vector3(0.0, -0.16, -0.08)
			var hv := (tip - _hr_prev) / dt; var ha := ((hv - _hr_vprev) / dt).limit_length(150.0)
			if _hr_prev == Vector3.ZERO: ha = Vector3.ZERO
			_hr_prev = tip; _hr_vprev = _hr_vprev.lerp(hv, minf(1.0, dt * 15.0))
			# плавная пружина: ускорение сглажено, шаг интегрирования ≤ 8 мс, мягкий предел (без упора — движение по дуге, без рывков)
			_hr_acc = _hr_acc.lerp(ha, minf(1.0, dt * 18.0))
			# физика на максимуме (по просьбе заказчика): длинные волосы — мягкая пружина (0,9 Гц), слабое затухание, отклик ×3,2;
			# каре — 1,5 Гц; предел — только длина пряди (кончик не уходит дальше, чем позволяет прядь)
			var lk := clampf((_hair_len - 0.2) / 0.6, 0.0, 1.0)
			var w1 := TAU * lerpf(1.5, 0.9, lk); var zt := lerpf(0.2, 0.13, lk)
			var lim := _hair_len * 0.375                  # вдвое меньше «максимума» (по просьбе заказчика)
			var nsub := maxi(1, ceili(dt / 0.008)); var hdt := dt / float(nsub)
			for _k in nsub:
				_hr_vel += (-_hr_off * w1 * w1 - _hr_vel * 2.0 * zt * w1 - _hr_acc * 1.6) * hdt
				_hr_off += _hr_vel * hdt
				if _hr_off.length() > lim: _hr_off = _hr_off.limit_length(lim); _hr_vel *= 0.85
			var ol := _hr_off.length()
			var vis_off: Vector3 = _hr_off
			var hb := head_node.global_transform.basis.orthonormalized().inverse()
			var loc: Vector3 = hb * vis_off
			var locv: Vector3 = hb * _hr_vel
			# оси грудной кости (в покое совпадают с осями тела) — для отталкивания прядей от шеи и спины
			var cg: Transform3D = skel.global_transform * skel.get_bone_global_pose(bi["chest"]) * Transform3D(skel.get_bone_global_rest(bi["chest"]).basis.inverse(), Vector3.ZERO) if skel != null and bi.has("chest") else Transform3D()
			var bp := Vector4(0.096, 0.087, 0.124, 0.095) if person.get("female", false) else Vector4(0.086, 0.083, 0.095, 0.054)
			for h: MeshInstance3D in hair_mi:
				h.set_instance_shader_parameter("sway", loc); h.set_instance_shader_parameter("sway_v", locv)
				if skel != null and bi.has("chest"):
					var ci: Transform3D = cg.affine_inverse() * h.global_transform; var co: Transform3D = h.global_transform.affine_inverse() * cg
					h.set_instance_shader_parameter("ci0", Vector4(ci.basis.x.x, ci.basis.y.x, ci.basis.z.x, ci.origin.x))
					h.set_instance_shader_parameter("ci1", Vector4(ci.basis.x.y, ci.basis.y.y, ci.basis.z.y, ci.origin.y))
					h.set_instance_shader_parameter("ci2", Vector4(ci.basis.x.z, ci.basis.y.z, ci.basis.z.z, ci.origin.z))
					h.set_instance_shader_parameter("co0", Vector4(co.basis.x.x, co.basis.y.x, co.basis.z.x, co.origin.x))
					h.set_instance_shader_parameter("co1", Vector4(co.basis.x.y, co.basis.y.y, co.basis.z.y, co.origin.y))
					h.set_instance_shader_parameter("co2", Vector4(co.basis.x.z, co.basis.y.z, co.basis.z.z, co.origin.z))
					h.set_instance_shader_parameter("bprof", bp)
		# мягкие ткани: пружины на ускорение родительской кости (шаг, остановка, поворот); дальше 40 м — в покое
		for sb in soft:
			if not near:
				if sb.x != Vector3.ZERO: sb.x = Vector3.ZERO; sb.v = Vector3.ZERO; skel.set_bone_pose_position(sb.i, sb.rest)
				sb.ok = false; continue
			var pg: Transform3D = skel.global_transform * skel.get_bone_global_pose(sb.par)
			var pp: Vector3 = pg * sb.rest
			if not sb.ok: sb.pp = pp; sb.pv = Vector3.ZERO; sb.ok = true
			var pv: Vector3 = (pp - sb.pp) / dt; var pa: Vector3 = ((pv - sb.pv) / dt).limit_length(40.0)
			sb.pp = pp; sb.pv = sb.pv.lerp(pv, minf(1.0, dt * 15.0))
			var al: Vector3 = pg.basis.orthonormalized().inverse() * pa
			var w2: float = sb.w
			sb.v += (-sb.x * w2 * w2 - sb.v * 2.0 * float(sb.z) * w2 - al) * dt
			# мягкий ограничитель: внутреннее состояние без жёсткого упора (до 2,5 хода), видимое смещение — lim·tanh(|x|/lim)
			var lim: float = sb.lim
			sb.x = sb.x + sb.v * dt
			if sb.x.length() > 2.5 * lim: sb.x = sb.x.limit_length(2.5 * lim); sb.v *= 0.5
			var xl: float = sb.x.length()
			var vis: Vector3 = sb.x * (lim * tanh(xl / lim) / xl) if xl > 1e-6 else Vector3.ZERO
			skel.set_bone_pose_position(sb.i, sb.rest + vis)
	## Шея модели головы по фото уходила глубоко в куртку (до 25 см ниже зрачков): на приседе голова наклоняется относительно
	## груди, и низ шеи выходил наружу сквозь куртку под воротником. Треугольники целиком ниже y_cut (оси головы) убираются:
	## стык остаётся внутри стоячего воротника, в повседневной одежде его закрывает шея самого тела.
	static var _neck_cache := {}
	static func _trim_neck(hd: Node3D, y_cut: float) -> void:
		for nk: MeshInstance3D in hd.find_children("neck*", "MeshInstance3D", true, false):
			if nk.mesh == null or nk.mesh.get_blend_shape_count() > 0: continue
			var key := "%s|%s" % [nk.mesh.get_rid(), y_cut]
			if _neck_cache.has(key): nk.mesh = _neck_cache[key]; continue
			var xf := Transform3D.IDENTITY; var n: Node = nk
			while n != null and n != hd:
				if n is Node3D: xf = (n as Node3D).transform * xf
				n = n.get_parent()
			var am := ArrayMesh.new()
			for si in nk.mesh.get_surface_count():
				var arr: Array = nk.mesh.surface_get_arrays(si)
				var vv: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]; var ii = arr[Mesh.ARRAY_INDEX]
				if ii == null or (ii as PackedInt32Array).is_empty(): am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr); am.surface_set_material(si, nk.mesh.surface_get_material(si)); continue
				var src: PackedInt32Array = ii; var out := PackedInt32Array()
				for t in range(0, src.size(), 3):
					var ym := maxf((xf * vv[src[t]]).y, maxf((xf * vv[src[t + 1]]).y, (xf * vv[src[t + 2]]).y))
					if ym > y_cut: out.append(src[t]); out.append(src[t + 1]); out.append(src[t + 2])
				arr[Mesh.ARRAY_INDEX] = out
				am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
				am.surface_set_material(si, nk.mesh.surface_get_material(si))
			_neck_cache[key] = am; nk.mesh = am
	## Кожа тела (кисти, а в повседневной одежде — шея и руки) в тон кожи модели головы по фото: иначе на шее под головой
	## видна полоса другого оттенка. Подгонка по яркости и наполовину по оттенку (без «посинения» кожи).
	var skin_mats: Array = []
	## Лицо уровня современных игр: сведения о коже и глазах по фото (tools/heads/skin_mask.py — маска кожи, тон,
	## цвет радужки; файлы лежат рядом с фото и в git не попадают)
	const FACE_SH := preload("res://shaders/face_skin.gdshader")
	const FACE_NS_SH := preload("res://shaders/face_skin_ns.gdshader")   # без отбрасываемых теней на лице
	static var _pores_tex: Texture2D = null
	static func _face_info(hid: String) -> Dictionary:
		var out := {}
		var jp := "res://assets/heads/%s_skin.json" % hid
		if hid == "" or not FileAccess.file_exists(jp): return out
		var js = JSON.parse_string(FileAccess.get_file_as_string(jp))
		if not (js is Dictionary): return out
		if js.has("tone_srgb"): var ts: Array = js.tone_srgb; out["tone"] = Color(ts[0], ts[1], ts[2])
		if js.has("iris_srgb"): var ir: Array = js.iris_srgb; out["iris"] = Color(ir[0], ir[1], ir[2])
		var mp := "res://assets/heads/%s_mask.png" % hid
		if ResourceLoader.exists(mp): out["mask"] = load(mp)
		var pm := "res://assets/heads/%s_philtrum.png" % hid             # маска кожи над губой (tools/heads/philtrum_mask.py)
		if FileAccess.file_exists(ProjectSettings.globalize_path(pm)):
			var pimg := Image.load_from_file(ProjectSettings.globalize_path(pm))
			if pimg != null: out["phil_mask"] = ImageTexture.create_from_image(pimg)
		var ph := _photo_tex(hid)
		if ph != null: out["photo"] = ph
		return out
	## Фото лица без потерь: исходный JPEG/PNG загружается напрямую (импорт движка сжимает текстуру с потерями),
	## мелкие снимки (<800 px) увеличиваются вдвое фильтром Ланцоша; мип-уровни — свои. Кэш на голову.
	static var _photo_cache := {}
	static func _photo_tex(hid: String) -> Texture2D:
		if _photo_cache.has(hid): return _photo_cache[hid]
		var tex: Texture2D = null
		for ext in ["jpg", "png"]:
			var pth := ProjectSettings.globalize_path("res://assets/heads/%s_%s_photo.%s" % [hid, hid, ext])
			if not FileAccess.file_exists(pth): continue
			var img := Image.load_from_file(pth)
			if img == null or img.is_empty(): continue
			img.convert(Image.FORMAT_RGBA8)
			if img.get_width() < 800: img.resize(img.get_width() * 2, img.get_height() * 2, Image.INTERPOLATE_LANCZOS)
			img.generate_mipmaps()
			tex = ImageTexture.create_from_image(img); break
		_photo_cache[hid] = tex
		return tex
	func _skin_tone_from_face(hd: Node3D, info: Dictionary) -> void:
		if not info.has("tone"): return
		for mi in hd.find_children("*", "MeshInstance3D", true, false):
			for si in (mi as MeshInstance3D).mesh.get_surface_count():
				var sm := (mi as MeshInstance3D).mesh.surface_get_material(si)
				if sm is StandardMaterial3D and String(sm.resource_name) == "skin" and (sm as StandardMaterial3D).albedo_texture == null:
					(sm as StandardMaterial3D).albedo_color = info.tone
					(sm as StandardMaterial3D).subsurf_scatter_enabled = true; (sm as StandardMaterial3D).subsurf_scatter_strength = 0.3; (sm as StandardMaterial3D).subsurf_scatter_skin_mode = true
					(sm as StandardMaterial3D).roughness = 0.78; (sm as StandardMaterial3D).metallic_specular = 0.2; (sm as StandardMaterial3D).subsurf_scatter_strength = 0.12
	static func _node_chain(n: Node, root: Node) -> Transform3D:
		var t := Transform3D.IDENTITY
		while n != null and n != root:
			if n is Node3D: t = (n as Node3D).transform * t
			n = n.get_parent()
		return t
	static func _face_mat(photo: Texture2D, info: Dictionary) -> ShaderMaterial:
		if _pores_tex == null: _pores_tex = load("res://assets/textures/skin_pores_n.png")
		var fs := ShaderMaterial.new(); fs.shader = FACE_NS_SH if bool(info.get("philtrum", false)) else FACE_SH
		fs.set_shader_parameter("photo", photo); fs.set_shader_parameter("mask", info.mask); fs.set_shader_parameter("tone", info.get("tone", Color(0.84, 0.67, 0.55)))
		fs.set_shader_parameter("pores", _pores_tex)
		if bool(info.get("philtrum", false)) and info.has("phil_mask"):
			fs.set_shader_parameter("philtrum_lift", 1.0); fs.set_shader_parameter("phil_mask", info.phil_mask)
			fs.set_shader_parameter("fill", 0.11); fs.set_shader_parameter("sss", 0.35)
		if info.has("eye_c"):
			fs.set_shader_parameter("liner_k", 1.0); fs.set_shader_parameter("eye_cl", info.eye_c[0]); fs.set_shader_parameter("eye_cr", info.eye_c[1])
		return fs
	## Глаз: влажная роговица (лак — чёткий блик от неба и солнца), белок не чисто-белый, радужка — цвет по фото,
	## тёмный лимбальный ободок по краю радужки (глаз выглядит живым, радужка — крупнее)
	const EYE_SH := preload("res://shaders/eye.gdshader")
	static func _eye_mat(src: StandardMaterial3D, info: Dictionary) -> ShaderMaterial:
		var m := ShaderMaterial.new(); m.shader = EYE_SH
		var nm := String(src.resource_name); var col: Color = src.albedo_color
		var rough := 0.25; var ck := 1.0
		if nm.begins_with("eye_white"): col = col * Color(1.0, 0.97, 0.95); rough = 0.2; ck = 0.35
		elif nm.begins_with("iris"):
			rough = 0.28
			if info.has("iris"): col = info.iris
		elif nm.begins_with("limbus"):
			rough = 0.3
			if info.has("iris"): col = (info.iris as Color) * 0.42
		elif nm.begins_with("pupil"): rough = 0.1; col = Color(0.008, 0.008, 0.008)
		m.set_shader_parameter("color", col); m.set_shader_parameter("rough", rough); m.set_shader_parameter("catch_k", ck)
		return m
	func _match_body_skin(hd: Node3D) -> void:
		var hs := Color(-1, 0, 0)
		for mi in hd.find_children("*", "MeshInstance3D", true, false):
			for si in (mi as MeshInstance3D).mesh.get_surface_count():
				var sm := (mi as MeshInstance3D).mesh.surface_get_material(si)
				if sm is StandardMaterial3D and String(sm.resource_name) == "skin" and (sm as StandardMaterial3D).albedo_texture == null:
					hs = (sm as StandardMaterial3D).albedo_color
		if hs.r < 0.0 or skin_mats.is_empty(): return
		var fem: bool = person.get("female", false)
		var avg := Vector3(0.81, 0.618, 0.494) if fem else Vector3(0.781, 0.609, 0.508)   # средний цвет фототекстуры кожи
		var lum_h := hs.r * 0.2126 + hs.g * 0.7152 + hs.b * 0.0722
		var lum_a := avg.x * 0.2126 + avg.y * 0.7152 + avg.z * 0.0722
		var hue := Vector3(hs.r / avg.x, hs.g / avg.y, hs.b / avg.z) / maxf(0.01, lum_h / lum_a)
		var t := Vector3.ONE.lerp(hue, 0.5) * (lum_h / lum_a)
		for m in skin_mats:
			(m as StandardMaterial3D).albedo_color = Color(clampf(t.x, 0.3, 1.3), clampf(t.y, 0.3, 1.3), clampf(t.z, 0.3, 1.3))
	## Сгиб в тазобедренном суставе вперёд (0 — стоя, 1 — бедро ≈ 60° вперёд и больше): по отклонению оси бедра к лицу
	func _hip_flex(sd: String) -> float:
		var k: int = bi.get("thigh." + sd, -1)
		if k < 0: return 0.0
		var cur: Vector3 = skel.get_bone_global_pose(k).basis.y.normalized()
		var rest: Vector3 = skel.get_bone_global_rest(k).basis.y.normalized()
		return clampf((cur.z - rest.z) / 0.87, 0.0, 1.0)
	## Сгиб локтей и колен (0 — прямо, 1 — около 90°) для заломов ткани
	func _bends() -> Vector4:
		var r := Vector4.ZERO
		var j := [["upperarm.L", "forearm.L", "hand.L"], ["upperarm.R", "forearm.R", "hand.R"], ["thigh.L", "shin.L", "foot.L"], ["thigh.R", "shin.R", "foot.R"]]
		for k in 4:
			var a: Vector3 = skel.get_bone_global_pose(bi[j[k][0]]).origin; var b: Vector3 = skel.get_bone_global_pose(bi[j[k][1]]).origin
			var c: Vector3 = skel.get_bone_global_pose(bi[j[k][2]]).origin
			r[k] = clampf((b - a).angle_to(c - b) / 1.5, 0.0, 1.0)
		return r
	const NECK_DROP := 0.05          # у всех персонажей шея короче: голова опущена на 5 см
	var head_idx := -1
	func _init_skeleton(p: Dictionary, scene: PackedScene, kind: String, head_scene: PackedScene, vest: Color, helmet_col: Color) -> void:
		var model: Node3D = scene.instantiate(); add_child(model); body_root = model
		skel = model.find_children("*", "Skeleton3D", true, false)[0]
		for i in skel.get_bone_count(): bi[skel.get_bone_name(i)] = i
		_soft_init()
		# дальние планы: облегчённая копия тела на том же скелете (вблизи — полное тело)
		var lod_path := scene.resource_path.replace(".glb", "_lod.glb")
		if ResourceLoader.exists(lod_path):
			var lod_scene: PackedScene = load(lod_path)
			var lm: Node3D = lod_scene.instantiate()
			for lmi: MeshInstance3D in lm.find_children("*", "MeshInstance3D", true, false):
				var sk := lmi.skin
				lmi.owner = null; lmi.get_parent().remove_child(lmi); skel.add_child(lmi); lmi.skin = sk; lmi.skeleton = NodePath("..")
				lmi.set_meta("lod", true)
			lm.queue_free()
		var fem: bool = p.get("female", false)
		var helmet_on: bool = (kind != "" or (not fem and p.get("dept", "") != "accounting")) and str(p.get("outfit", "")) == ""
		var skin_c: Color = p.get("skin", Color(0.8, 0.62, 0.5))
		var has_lod := not model.find_children("*", "MeshInstance3D", true, false).filter(func(m): return m.has_meta("lod")).is_empty()
		for mi: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			if kind != "" and mi.skin != null and bi.has("neck") and bi.has("chest"): _smooth_collar(mi, skel.get_bone_global_rest(bi["neck"]).origin, fem, kind, skel.get_bone_global_rest(bi["pelvis"]).origin.y)
			if Staff.head_id(p) in HELMET_UP and mi.skin != null: _raise_helmet(mi, float(HELMET_UP[Staff.head_id(p)]))
			mi.visibility_range_end = 45.0 if String(mi.name).begins_with("logo") else 420.0; mi.visibility_range_end_margin = 10.0   # дальность отрисовки фигуры и логотипа
			if has_lod:                                                  # полное тело до 18 м, облегчённое — дальше
				if mi.has_meta("lod"): mi.visibility_range_begin = 18.0; mi.visibility_range_begin_margin = 2.0
				else: mi.visibility_range_end = 18.0; mi.visibility_range_end_margin = 2.0
				mi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
			for sidx in mi.mesh.get_surface_count():
				var src: Material = mi.mesh.surface_get_material(sidx); if src == null: continue
				var nm: String = String(src.resource_name)
				if nm.begins_with("c_"):                                  # повседневная одежда: фотофактура вещи + динамика ткани
					var sm0 := src as StandardMaterial3D
					if nm.begins_with("c_shoes"):
						var ms: StandardMaterial3D = sm0.duplicate(); ms.roughness = 0.62; ms.metallic = 0.0; ms.vertex_color_use_as_albedo = false
						mi.set_surface_override_material(sidx, ms)
					else:
						var tint := Color(0, 0, 0, 0); var tref := 0.3
						if nm.ends_with("_top"):                          # однотонный верх — в цвет из описания сотрудника или из палитры
							var pal := [Color(0.08, 0.08, 0.09), Color(0.35, 0.16, 0.2), Color(0.2, 0.3, 0.45), Color(0.55, 0.55, 0.52), Color(0.25, 0.33, 0.22), Color(0.6, 0.45, 0.32), Color(0.85, 0.84, 0.8)]
							var cc: Color = p.get("casual", pal[abs(hash(str(p.get("name", "")) + "top")) % pal.size()])
							tint = Color(cc.r, cc.g, cc.b, 0.92); tref = 0.78 if nm.contains("male_casualsuit06") and not nm.contains("female") else 0.3
						var denim: bool = not nm.ends_with("_top") and sm0.albedo_texture != null and sm0.albedo_texture.resource_path.contains("female_casualsuit01")
						mi.set_surface_override_material(sidx, _item_mat(sm0.albedo_texture, sm0.normal_texture, tint, tref, denim))
						if not mi.has_meta("lod"):
							cloth_mi = mi
							if not fem: mi.set_instance_shader_parameter("wind_k", 1.6)
					continue
				var m: StandardMaterial3D = (src as StandardMaterial3D).duplicate()
				m.metallic = 0.0; m.metallic_specular = 0.35; m.roughness = 0.85; m.albedo_texture = null
				m.vertex_color_use_as_albedo = false     # цвет вершин в теле — параметры ткани для шейдера, а не окраска
				if nm == "m_boot":                                     # кожа ботинка: зернистая (бугорки ≈ 2 мм), как у образца
					PBR.dress(m, "pebbled_leather", 0.06, false, 0.45)
					m.uv1_triplanar = false; m.uv1_scale = Vector3(18.0, 18.0, 1.0)
					m.roughness_texture = null; m.roughness = 0.62; m.metallic_specular = 0.4          # зерно матовое, без «блёсток»
				match nm:
					"m_main": m.albedo_color = (ITR_ROBE if kind == "itr" else (Color(0.11, 0.17, 0.42) if kind == "work" else vest))
					"m_zone": m.albedo_color = (Color(1.0, 0.80, 0.04) if kind == "itr" else (Color(0.97, 0.48, 0.12) if kind == "work" else vest))
					"m_reflect": m.albedo_color = Color(0.84, 0.85, 0.86); m.metallic = 0.2; m.roughness_texture = null; m.roughness = 0.38
					"m_nail", "m_lunula", "m_nail_tip":
						var pol := _polish(p)
						if fem and pol.a > 0.0:                    # маникюр: блестящий лак по всей пластине (лунка под лаком)
							m.albedo_color = Color(pol.r, pol.g, pol.b); m.roughness = 0.06; m.metallic_specular = 0.7
							m.clearcoat_enabled = true; m.clearcoat = 1.0; m.clearcoat_roughness = 0.03
							if nm == "m_nail_tip" and pol.a > 1.5: m.albedo_color = Color(0.97, 0.96, 0.94)   # френч — белый край
						elif nm == "m_nail": m.albedo_color = Color(skin_c.r * 1.02, skin_c.g * 0.86, skin_c.b * 0.86); m.roughness = 0.3; m.metallic_specular = 0.55
						elif nm == "m_lunula": m.albedo_color = skin_c.lightened(0.35); m.roughness = 0.35; m.metallic_specular = 0.5
						else: m.albedo_color = Color(0.93, 0.91, 0.86); m.roughness = 0.42
					"m_metal": m.metallic = 0.85; m.roughness = 0.35                                                      # люверсы, крючки
					"m_sole", "m_sole2": m.roughness = 0.9; m.metallic_specular = 0.3                                     # резина подошвы
					"m_stitch", "m_lining": m.roughness = 0.9
					"m_skin":                                  # кожа: фотофактура MakeHuman (CC0), тон — под цвет кожи персонажа
						var skt: Texture2D = PBR.tex("skin", "female_diff" if fem else "male_diff")
						if skt != null:
							var avg := Vector3(0.81, 0.618, 0.494) if fem else Vector3(0.781, 0.609, 0.508)
							# тон кистей: по яркости кожи персонажа (не по каналам — иначе синий усиливается и кисти бледнеют),
							# тёплый оттенок фототекстуры сохраняется; кисти чуть темнее и теплее лица, как у живого человека
							var lum_s := skin_c.r * 0.2126 + skin_c.g * 0.7152 + skin_c.b * 0.0722
							var lum_a := avg.x * 0.2126 + avg.y * 0.7152 + avg.z * 0.0722
							var k := minf(1.05, lum_s / lum_a) * 0.93
							var hue := Vector3(skin_c.r / avg.x, skin_c.g / avg.y, skin_c.b / avg.z) / maxf(0.01, lum_s / lum_a)
							var tint := Vector3.ONE.lerp(hue, 0.25) * k
							m.albedo_texture = skt; m.albedo_color = Color(clampf(tint.x * 1.02, 0.3, 1.3), clampf(tint.y, 0.3, 1.3), clampf(tint.z * 0.96, 0.3, 1.3))
							m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
						else: m.albedo_color = skin_c
						m.roughness = 0.6
						m.subsurf_scatter_enabled = true; m.subsurf_scatter_strength = 0.22; m.subsurf_scatter_skin_mode = true   # кожа пропускает свет: живой оттенок кистей
						skin_mats.append(m)
					"m_helmet":
						m.albedo_color = (Color(0.95, 0.95, 0.95) if kind == "itr" else Color(0.98, 0.45, 0.05)); m.cull_mode = BaseMaterial3D.CULL_BACK
						m.roughness = 0.28; m.metallic_specular = 0.5; m.clearcoat_enabled = true; m.clearcoat = 0.6; m.clearcoat_roughness = 0.2   # глянцевый ударопрочный пластик
						helmet_mats.append(m)
						if not helmet_on: m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.albedo_color.a = 0.0
						else: helmet_shown = true
					"m_lace": helmet_mats.append(m)      # ремешок каски (и шнурки) — в помещении скрывается вместе с каской
					"m_helmet_in":                       # внутренняя стенка каски — тёмная матовая
						m.albedo_color = Color(0.07, 0.07, 0.075); m.roughness = 0.85; helmet_mats.append(m)
						if not helmet_on: m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.albedo_color.a = 0.0
				if nm in ["m_main", "m_zone", "m_yoke", "m_reflect"] and mi.mesh.get_blend_shape_count() >= 0:
					mi.set_surface_override_material(sidx, _cloth_mat(m.albedo_color, nm == "m_reflect"))
					mi.set_instance_shader_parameter("dirt", _dirt_k(p))
					if not mi.has_meta("lod"):
						cloth_mi = mi
						if not p.get("female", false): mi.set_instance_shader_parameter("wind_k", 1.6)   # мужская спецодежда сильнее отзывается на ветер
					continue
				mi.set_surface_override_material(sidx, m)
		for cl: MeshInstance3D in skel.get_parent().find_children("Collar", "MeshInstance3D", true, false) + model.find_children("Collar", "MeshInstance3D", true, false):   # новая стойка воротника: ткань куртки
			if cl.material_override != null: continue
			var own: MeshInstance3D = cl.get_meta("collar_of")
			var col_c := Color(1.0, 0.80, 0.04) if kind == "itr" else (Color(0.11, 0.17, 0.42) if kind == "work" else ITR_ROBE)
			cl.material_override = _cloth_mat(col_c, false)
			cl.set_instance_shader_parameter("dirt", _dirt_k(p))
			if not fem: cl.set_instance_shader_parameter("wind_k", 0.0)
			cl.visibility_range_begin = own.visibility_range_begin; cl.visibility_range_end = own.visibility_range_end
			cl.visibility_range_begin_margin = own.visibility_range_begin_margin; cl.visibility_range_end_margin = own.visibility_range_end_margin
			cl.visibility_range_fade_mode = own.visibility_range_fade_mode
		gait = Staff.pose(p)
		head_idx = bi["head"]
		if head_scene != null:
			var hd: Node3D = head_scene.instantiate(); skel.add_child(hd); head_node = hd
			if str(p.get("outfit", "")) == "":   # шея по анатомии: книзу шире (трапеция), наклонена вперёд, заполняет стоячий воротник
				var eye_y := 1.74
				if bi.has("eyes"): eye_y = skel.get_bone_global_rest(bi["eyes"]).origin.y
				var dropn := Staff.head_drop(p) + (0.0 if bi.has("eyes") else NECK_DROP)
				_shape_neck(hd, (1.58 - (eye_y - dropn)) / Staff.head_k(p), bool(p.get("female", false)), Staff.head_k(p))
			var yc_n := (1.58 - ((skel.get_bone_global_rest(bi["eyes"]).origin.y if bi.has("eyes") else 1.74) - Staff.head_drop(p) - (0.0 if bi.has("eyes") else NECK_DROP))) / Staff.head_k(p)
			_trim_neck(hd, -0.10 if str(p.get("outfit", "")) != "" else minf(-0.15, yc_n - 0.016))   # в повседневной одежде шею ниже показывает тело; в спецодежде — 1,6 см под воротник
			if G.world != null and G.world.args.has("neckdbg"): print("NECK ", p.get("name"), " yc=", yc_n)
			# опытный вид лица (--facehd: маска кожи, новые глаза, ресницы, тёмные зубы, фото без сжатия) — по умолчанию выключен:
			# лица — как до правок 1 декабря (по просьбе заказчика)
			var face_hd: bool = (G.world != null and G.world.args.has("facehd")) or Staff.head_id(p) in FACE_HD_ON   # улучшенный вид лица для выбранных голов
			var finfo := _face_info(Staff.head_id(p)) if face_hd else {}
			if Staff.head_id(p) in LASH_ON:
				finfo["philtrum"] = true
				var ecs: Array = []
				for e0 in ["eye_L", "eye_R"]:
					var en0 := hd.find_child(e0 + "*", true, false) as Node3D
					if en0 != null: ecs.append(en0.position - Vector3(0, 0, 0.0011))     # глаз утоплен на 1,6 мм (см. ниже)
				if ecs.size() == 2: finfo["eye_c"] = ecs
			if face_hd:
				for mo: MeshInstance3D in hd.find_children("mouth_in*", "MeshInstance3D", true, false):
					for si in mo.mesh.get_surface_count():                   # зубы в тени рта: в щели сомкнутых губ не белеют
						var tm := mo.mesh.surface_get_material(si)
						if tm is StandardMaterial3D and String(tm.resource_name) == "teeth":
							var tm2: StandardMaterial3D = (tm as StandardMaterial3D).duplicate(); tm2.albedo_color = (tm as StandardMaterial3D).albedo_color * 0.55; tm2.roughness = 0.45
							mo.set_surface_override_material(si, tm2)
				_skin_tone_from_face(hd, finfo)                              # уши, шея, затылок — в тон кожи лица на фото
			_match_body_skin(hd)
			var npc_hair: bool = Staff.head_id(p).begins_with("npc_") and (p.get("hair", Color(0.15, 0.1, 0.07)) as Color) != Color(0.15, 0.1, 0.07)
			for hm_: MeshInstance3D in hd.find_children("*", "MeshInstance3D", true, false):    # кожа лица: анизотропная фильтрация — чёткая текстура под острым углом и вблизи
				hm_.visibility_range_end = 90.0; hm_.visibility_range_end_margin = 10.0      # дальше 90 м голова занимает несколько точек экрана — не рисуется (каска остаётся на теле)
				for si in hm_.mesh.get_surface_count():
					var sm_: Material = hm_.mesh.surface_get_material(si)
					if face_hd and sm_ is StandardMaterial3D and String(sm_.resource_name) == "face" and finfo.has("mask") and (sm_ as StandardMaterial3D).albedo_texture != null:
						var fmat := _face_mat(finfo.get("photo", (sm_ as StandardMaterial3D).albedo_texture), finfo)   # кожа лица: маска, резкость, рот
						hm_.set_surface_override_material(si, fmat)
					elif sm_ is StandardMaterial3D and String(sm_.resource_name) == "lashes" and not face_hd and not (Staff.head_id(p) in LASH_ON):
						hm_.visible = false                                                          # ресницы — только в опытном виде лица
					elif sm_ is StandardMaterial3D and String(sm_.resource_name) == "lashes":      # ресницы: пряди с прозрачностью, без просвечивания кожи
						var lm: StandardMaterial3D = (sm_ as StandardMaterial3D).duplicate()
						lm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS; lm.cull_mode = BaseMaterial3D.CULL_DISABLED   # мягкие края волосков
						lm.albedo_color = Color(0.55, 0.5, 0.48) if finfo.has("tone") else Color(0.7, 0.65, 0.6); lm.roughness = 0.55; lm.subsurf_scatter_enabled = false
						if Staff.head_id(p) in LASH_ON:                                              # объёмные ресницы: тёмные, плотные (как с тушью)
							lm.albedo_color = Color(0.16, 0.13, 0.12); lm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR; lm.alpha_scissor_threshold = 0.25
							lm.alpha_antialiasing_mode = BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE
							hm_.scale = Vector3(1.0, 1.3, 1.18)
							if G.world != null and G.world.args.has("nolash"): hm_.visible = false   # отладка
						lm.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
						hm_.set_surface_override_material(si, lm)
					elif face_hd and sm_ is StandardMaterial3D and String(hm_.name).begins_with("eye_"):
						hm_.set_surface_override_material(si, _eye_mat(sm_ as StandardMaterial3D, finfo))                  # влажный глаз, цвет радужки по фото
					elif sm_ is StandardMaterial3D and (sm_ as StandardMaterial3D).albedo_texture != null:
						var fm: StandardMaterial3D = (sm_ as StandardMaterial3D).duplicate(); fm.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
						if face_hd and String(sm_.resource_name) == "face":
							if finfo.has("photo"): fm.albedo_texture = finfo.photo                        # фото без сжатия — максимально чёткое
							fm.roughness = 0.75; fm.metallic_specular = 0.25                            # кожа без бликов
						if not String(hm_.name).begins_with("eye") and not String(sm_.resource_name).begins_with("hair"):   # кожа лица: подповерхностное рассеивание
							fm.subsurf_scatter_enabled = true; fm.subsurf_scatter_strength = 0.3; fm.subsurf_scatter_skin_mode = true
						hm_.set_surface_override_material(si, fm)
					elif sm_ is StandardMaterial3D and npc_hair and String(sm_.resource_name) in ["hair", "scalp"]:    # цвет волос из описания сотрудника
						var hm2: StandardMaterial3D = (sm_ as StandardMaterial3D).duplicate(); hm2.albedo_color = p.hair; hm_.set_surface_override_material(si, hm2)
				if String(hm_.name).begins_with("hair_ribbons"):          # длинные волосы: инерция и ветер (шейдер hair)
					var src_c := Color(0.2, 0.14, 0.07)
					var sm1: Material = hm_.mesh.surface_get_material(0)
					if sm1 is StandardMaterial3D: src_c = (sm1 as StandardMaterial3D).albedo_color
					if npc_hair: src_c = p.hair
					var hsm := ShaderMaterial.new(); hsm.shader = HAIR_SH; hsm.set_shader_parameter("hair_color", src_c); hsm.set_shader_parameter("rough", 0.5)
					hm_.mesh = _hair_strands(hm_.mesh)                          # пряди по отдельности: номер пряди и положение вдоль неё
					hm_.material_override = hsm; hm_.set_instance_shader_parameter("phase", randf() * 20.0); hair_mi.append(hm_)
				var ib := hm_.find_blend_shape_by_name("blink"); var ij := hm_.find_blend_shape_by_name("jaw")
				if ib >= 0 or ij >= 0: face_bs.append([hm_, ib, ij])
				if String(hm_.name).begins_with("eye_L") or String(hm_.name).begins_with("eye_R"): eyes.append([hm_, hm_.transform.basis])
			blink_t = randf_range(0.5, 4.0)
			if not fem: _nape_hair(hd, p.get("hair", Color(0.06, 0.045, 0.035)))   # затылок: ровная линия роста волос (после подбора тона кожи)
			if str(p.get("name", "")).begins_with("Еркабаев") and str(p.get("outfit", "")) == "": call_deferred("bag_make")   # инженер по планированию — всегда с ноутбуком в чёрной сумке
			if Staff.head_id(p) in LASH_ON:
				# (_fix_philtrum отключена: формы моргания у импортированной сетки не копируются — тень над губой убирает шейдер)
				for eb: MeshInstance3D in hd.find_children("eye_bg*", "MeshInstance3D", true, false):   # уголки глаз: розоватое слёзное мясцо в тени, не серое
					var bm0 := StandardMaterial3D.new(); bm0.albedo_color = Color(0.46, 0.33, 0.30); bm0.roughness = 0.35; bm0.cull_mode = BaseMaterial3D.CULL_DISABLED
					if G.world != null and G.world.args.has("ebgdbg"): bm0.albedo_color = Color(0, 1, 0)   # отладка
					if G.world != null and G.world.args.has("ebghide"): eb.visible = false   # отладка
					for si in eb.mesh.get_surface_count(): eb.set_surface_override_material(si, bm0)
					eb.scale = Vector3(1.08, 1.2, 1.0)                              # закрывает уголки (без светлых просветов)
				# уголки глаз: тёмно-розовая подложка за яблоком, поверх кожи век — дыры в уголке не видно
				for e in eyes:
					var ec: MeshInstance3D = e[0]
					var cp := MeshInstance3D.new(); cp.name = "CornerFill"
					var cs := SphereMesh.new(); cs.radius = 0.0125; cs.height = 0.025; cs.radial_segments = 32; cs.rings = 16; cp.mesh = cs
					var cm := StandardMaterial3D.new(); cm.albedo_color = Color(0.40, 0.25, 0.23); cm.roughness = 0.4
					cp.material_override = cm; cp.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
					var nose_dir := -1.0 if String(ec.name).begins_with("eye_L") else 1.0
					ec.get_parent().add_child(cp)
					cp.position = ec.position + Vector3(nose_dir * 0.004, -0.0015, -0.0035)
					cp.scale = Vector3(1.3, 0.85, 0.6)
				_lashes_build(hd)
				# брови — с фото (3D-брови _brows_build отключены по просьбе заказчика)
				for e in eyes:                                                     # глаз: живая радужка, тень века на белке, малый блик (шейдер eye_real)
					var en: MeshInstance3D = e[0]
					en.position.z -= 0.0024                                          # глазное яблоко за кромку век (крупнее): белок не выходит из-под века в уголках
					e[1] = (e[1] as Basis) * Basis.from_scale(Vector3(1.10, 1.10, 1.10)); en.transform.basis = e[1]
					for si in en.mesh.get_surface_count():
						var nm0 := String(en.mesh.surface_get_material(si).resource_name) if en.mesh.surface_get_material(si) != null else ""
						var em := ShaderMaterial.new(); em.shader = EYE_REAL_SH
						em.set_shader_parameter("part", 0 if nm0.begins_with("eye_white") else 1)
						em.set_shader_parameter("iris_col", Color(0.36, 0.46, 0.57))
						en.set_surface_override_material(si, em)
				# правый глаз — копия левого (то же яблоко, тот же поворот), позиция зеркальная
				var eLe: Array = []; var eRe: Array = []
				for e in eyes:
					if String((e[0] as Node).name).begins_with("eye_L"): eLe = e
					elif String((e[0] as Node).name).begins_with("eye_R"): eRe = e
				if not eLe.is_empty() and not eRe.is_empty():
					var enL: MeshInstance3D = eLe[0]; var enR: MeshInstance3D = eRe[0]
					enR.mesh = enL.mesh
					for si in enL.mesh.get_surface_count(): enR.set_surface_override_material(si, enL.get_surface_override_material(si))
					enR.position = Vector3(-enL.position.x, enL.position.y, enL.position.z)
					eRe[1] = eLe[1]; enR.transform.basis = eLe[1]
				for fmi: MeshInstance3D in hd.find_children("face*", "MeshInstance3D", true, false):   # кожа просвечивает: тени лица не уходят в черноту
					for si in fmi.mesh.get_surface_count():
						var fm0: Material = fmi.get_surface_override_material(si) if fmi.get_surface_override_material(si) != null else fmi.mesh.surface_get_material(si)
						if fm0 is StandardMaterial3D and (fm0 as StandardMaterial3D).albedo_texture != null:
							var fm2: StandardMaterial3D = (fm0 as StandardMaterial3D).duplicate()
							fm2.emission_enabled = true; fm2.emission_texture = fm2.albedo_texture; fm2.emission = Color(1.0, 0.9, 0.85); fm2.emission_energy_multiplier = 0.09
							fm2.subsurf_scatter_enabled = true; fm2.subsurf_scatter_strength = 0.45; fm2.subsurf_scatter_skin_mode = true
							fmi.set_surface_override_material(si, fm2)
			_trim_skull_eyes(hd, str(p.get("outfit", "")) == "")
			if not fem: call_deferred("_hair_natural")                       # настоящая стрижка из прядей (и под каской — видна ниже ободка)
			else: call_deferred("_hair_female")                              # причёска из прядей MakeHuman вместо волос модели головы
			var eye_pt := Vector3(0, 1.74, 0)                                      # линия зрачков 1,74 м
			if bi.has("eyes"): eye_pt = skel.get_bone_global_rest(bi["eyes"]).origin   # анатомическое тело: глаза по модели (голова ровно на шее)
			head_off = skel.get_bone_global_rest(head_idx).affine_inverse() * Transform3D(Basis.IDENTITY, eye_pt)
		var bw := 1.0 + (float(p.get("build", 1.0)) - 1.0) * 0.4; var hk := Staff.head_k(p)   # анатомическое тело уже в природных пропорциях — поправка телосложения мягче
		var hd := Staff.head_drop(p)
		var nd := 0.0 if bi.has("eyes") else NECK_DROP                         # у анатомического тела шея природной длины
		skel.set_bone_pose_position(head_idx, skel.get_bone_rest(head_idx).origin + Vector3(0.0, -(hd + nd), 0.0))
		if absf(hk - 1.0) > 0.01: skel.set_bone_pose_scale(head_idx, Vector3(hk, hk, hk))   # крупнее голова (и каска на ней)
		if absf(bw - 1.0) > 0.02:                                                    # телосложение: корпус шире/уже, голова не искажается
			skel.set_bone_pose_scale(bi["pelvis"], Vector3(bw, 1.0, bw)); skel.set_bone_pose_scale(head_idx, Vector3(hk / bw, hk, hk / bw))
		var legs := float(p.get("legs", -1.0)); if legs < 0.0: legs = 1.0 + (bw - 1.0) * 0.5
		else: legs = 1.0 + (legs - 1.0) * 0.4                                                                        # полнота ног: бёдра чуть толще
		if absf(legs - 1.0) > 0.01 or absf(bw - 1.0) > 0.02:
			for sd in ["L", "R"]:
				skel.set_bone_pose_scale(bi["thigh." + sd], Vector3(legs, 1.0, legs))
				var fk := 1.0 / (bw * legs); skel.set_bone_pose_scale(bi["foot." + sd], Vector3(fk, 1.0, fk))
		var nml := Label3D.new(); nml.text = "%s\n%s" % [G.staff.short(p), p.position]; nml.pixel_size = 0.0016; nml.font_size = 48
		nml.billboard = BaseMaterial3D.BILLBOARD_ENABLED; nml.position = Vector3(0, 2.08, 0); nml.outline_size = 8; nml.visibility_range_end = 35.0; add_child(nml); name_label = nml
		var hf: float = float(Staff.height_cm(p)) / 186.0
		var wf := 1.0 + (hf - 1.0) * 0.35
		scale = Vector3(wf, hf, wf)
		torso = Node3D.new(); add_child(torso)
		for sd in ["L", "R"]:                                                         # руки в покое чуть опущены к телу
			_wr("upperarm." + sd, Basis.from_euler(Vector3(0, 0, (1.0 if sd == "L" else -1.0) * (float(gait.arms_out) - 0.07))))
	## Поворот кости в мировых осях модели (относительно позы покоя): учитывает ориентацию кости из Blender
	func _wr(bname: String, r: Basis) -> void:
		var i: int = bi[bname]; var par := skel.get_bone_parent(i)
		var pg: Basis = skel.get_bone_global_rest(par).basis if par >= 0 else Basis.IDENTITY
		var rb: Basis = skel.get_bone_rest(i).basis
		skel.set_bone_pose_rotation(i, (pg.inverse() * r * pg * rb).get_rotation_quaternion())   # в Godot 4 поза кости абсолютна (равна rest при покое)
	func _e(x := 0.0, y := 0.0, z := 0.0) -> Basis: return Basis.from_euler(Vector3(x, y, z))
	## Шея модели головы по фото — прямой цилиндр ≈ 11 см, сдвинутый на 3 см назад от центра воротника: сзади она «трубой»
	## уходила в воротник, а щель между ней и стоячим воротником открывала изнанку куртки. По анатомии (вид сзади): верх шеи
	## у основания черепа (на уровне ушей) остаётся как есть, ниже шея наклоняется вперёд к центру воротника и расширяется
	## к плечам (верхний пучок трапециевидной мышцы), сзади — плоскость затылка. У ворота шея заполняет его по контуру.
	## yc — верх воротника в осях головы; размеры — в метрах тела (делятся на масштаб головы hk).
	static var _neck_shape_cache := {}
	## Передняя часть черепа модели головы (поверхность с фото лица, под сеткой лица) стояла на 8 мм впереди глазных яблок:
	## в прорези век она просвечивала светлым овалом («круги на глазах») и закрывала верх радужки. Треугольники черепа перед
	## глазами (зона глазной щели с запасом) убираются — в прорези видны глаз и веки.
	static var _skull_eye_cache := {}
	static func _trim_skull_eyes(hd: Node3D, nape := true) -> void:
		var eyes: Array = []
		for e: Node3D in hd.find_children("eye_*", "Node3D", true, false):
			if String(e.name).begins_with("eye_L") or String(e.name).begins_with("eye_R"): eyes.append(e.position)
		if eyes.size() < 2: return
		for mi: MeshInstance3D in hd.find_children("skull*", "MeshInstance3D", true, false):
			var key := "%s|%s|%s" % [mi.mesh.get_rid(), eyes, nape]
			if _skull_eye_cache.has(key): mi.mesh = _skull_eye_cache[key]; continue
			var am := ArrayMesh.new(); var src: Mesh = mi.mesh
			for si in src.get_surface_count():
				var arr: Array = src.surface_get_arrays(si)
				var vv: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]; var ii: PackedInt32Array = arr[Mesh.ARRAY_INDEX]; var out := PackedInt32Array()
				for t in range(0, ii.size(), 3):
					var c := (vv[ii[t]] + vv[ii[t + 1]] + vv[ii[t + 2]]) / 3.0; var cut := false
					for ec: Vector3 in eyes:
						if absf(c.x - ec.x) < 0.026 and absf(c.y - ec.y) < 0.022 and c.z > ec.z - 0.02: cut = true; break
					if nape and c.y < -0.035 and c.z < 0.0: cut = true             # низ затылка — поверхность шеи (без шва между сетками)
					if not cut: out.append(ii[t]); out.append(ii[t + 1]); out.append(ii[t + 2])
				arr[Mesh.ARRAY_INDEX] = out
				am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
				am.surface_set_material(si, src.surface_get_material(si))
			_skull_eye_cache[key] = am; mi.mesh = am
	## Ресницы (объёмные, три слоя) и пышные волосы — по просьбе заказчика; правка впадины над губой — у тех же лиц
	const LASH_ON: Array[String] = []
	const FACE_HD_ON: Array[String] = []
	const EYE_REAL_SH := preload("res://shaders/eye_real.gdshader")
	const HAIR_VOLUME := {}
	## Над верхней губой у 3D-лица впадина на 1,2 см глубже подносовой точки: от верхнего солнца в ней тёмная тень («усы»).
	## Губной желобок выдвигается вперёд (до 6 мм в середине, плавно к краям) — вместе с формами моргания и рта.
	static var _philtrum_cache := {}
	static func _fix_philtrum(hd: Node3D) -> void:
		for mi: MeshInstance3D in hd.find_children("face*", "MeshInstance3D", true, false):
			var src: Mesh = mi.mesh
			if src == null: continue
			var key := src.get_rid()
			if _philtrum_cache.has(key): mi.mesh = _philtrum_cache[key]; continue
			var am := ArrayMesh.new(); am.blend_shape_mode = (src as ArrayMesh).blend_shape_mode if src is ArrayMesh else Mesh.BLEND_SHAPE_MODE_RELATIVE
			for bsi in src.get_blend_shape_count(): am.add_blend_shape(src.get_blend_shape_name(bsi))
			var push := func(v: Vector3) -> Vector3:
				var wy := smoothstep(-0.062, -0.053, v.y) * (1.0 - smoothstep(-0.040, -0.034, v.y))
				var wx := 1.0 - smoothstep(0.014, 0.03, absf(v.x))
				return Vector3(0.0, -0.0015 * wy * wx, 0.009 * wy * wx)
			for si in src.get_surface_count():
				var arr: Array = src.surface_get_arrays(si)
				var vv: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
				var add := PackedVector3Array(); add.resize(vv.size())
				for i in vv.size(): add[i] = push.call(vv[i]); vv[i] += add[i]
				arr[Mesh.ARRAY_VERTEX] = vv
				var bsa: Array = src.surface_get_blend_shape_arrays(si) if src.get_blend_shape_count() > 0 else []
				for b in bsa:
					var bv: PackedVector3Array = b[Mesh.ARRAY_VERTEX]
					if bv.size() == add.size():
						for i in bv.size(): bv[i] += add[i]
						b[Mesh.ARRAY_VERTEX] = bv
				am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, bsa)
				am.surface_set_material(si, src.surface_get_material(si))
			_philtrum_cache[key] = am; mi.mesh = am
	## Роба ИТР — тёмно-синяя с жёлтыми зонами (по просьбе заказчика; была зелёная)
	const ITR_ROBE := Color(0.06, 0.10, 0.24)
	## Ресницы (3D): отдельные волоски по кромке век (граница прорези сетки лица у каждого глаза). Верхние — 80 штук,
	## 5–9 мм, изогнуты вперёд и вверх, к внешнему уголку длиннее и гуще; нижние — 34 штуки, 1,5–3 мм, вперёд и вниз.
	## Каждый волосок — тонкая лента (0,22 → 0,04 мм), лежит вдоль кромки века, 5 сегментов дуги. Одинаковы на обоих
	## глазах (зеркально), с лёгким разбросом длины и наклона; при моргании скрываются.
	var lash_nodes: Array = []
	static func _lid_line(vv: PackedVector3Array, ecount: Dictionary, c: Vector3, upper: bool) -> Array:
		var pts: Array = []
		var cc := c - Vector3(0, 0, 0.0011)
		for key in ecount:
			if int(ecount[key]) != 1: continue
			for vi in [key.x, key.y]:
				var p: Vector3 = vv[vi]
				if p.distance_to(cc) > 0.0119 + 0.0035 or p.z < c.z: continue
				if upper and p.y > c.y - 0.0005: pts.append(p)
				elif not upper and p.y < c.y - 0.0015: pts.append(p)
		pts.sort_custom(func(a, b): return a.x < b.x)
		var out: Array = []
		for p in pts: if out.is_empty() or (p as Vector3).distance_to(out[-1]) > 0.0003: out.append(p)
		return out
	static func _poly_at(line: Array, cum: Array, s: float) -> Vector3:
		for i in range(1, line.size()):
			if float(cum[i]) >= s:
				var t := (s - float(cum[i - 1])) / maxf(float(cum[i]) - float(cum[i - 1]), 1e-6)
				return (line[i - 1] as Vector3).lerp(line[i], t)
		return line[-1]
	func _lashes_build(hd: Node3D) -> void:
		var face: MeshInstance3D = null
		for fm: MeshInstance3D in hd.find_children("face*", "MeshInstance3D", true, false): face = fm; break
		if face == null: return
		var arr := face.mesh.surface_get_arrays(0)
		if arr.is_empty(): return
		var vv: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]; var ii: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
		var ecount := {}
		for t in range(0, ii.size(), 3):
			for k in 3:
				var a := ii[t + k]; var b := ii[t + (k + 1) % 3]
				var key := Vector2i(mini(a, b), maxi(a, b)); ecount[key] = int(ecount.get(key, 0)) + 1
		var m := StandardMaterial3D.new(); m.albedo_color = Color(0.02, 0.016, 0.015); m.roughness = 0.4; m.metallic_specular = 0.45
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		for e0 in ["eye_L", "eye_R"]:
			var en := hd.find_child(e0 + "*", true, false) as Node3D
			if en == null: continue
			var c := en.position
			var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
			var rng := RandomNumberGenerator.new(); rng.seed = 7                   # одинаковый разброс на обоих глазах (зеркально)
			for upper in [true, false]:
				var line := _lid_line(vv, ecount, c, upper)
				if line.size() < 4: continue
				var cum: Array = [0.0]
				for i in range(1, line.size()): cum.append(float(cum[-1]) + (line[i] as Vector3).distance_to(line[i - 1]))
				var total: float = cum[-1]
				var n := 130 if upper else 64
				for j in n:
					var u := (float(j) + 0.5 + rng.randf_range(-0.3, 0.3)) / float(n)
					if c.x < 0.0: u = 1.0 - u                                        # зеркально: 0 — внутренний уголок
					var t_out := u if c.x > 0.0 else 1.0 - u                        # 1 — внешний уголок
					var sp := clampf(u, 0.02, 0.98) * total
					var p := _poly_at(line, cum, sp)
					var tg := (_poly_at(line, cum, minf(sp + 0.0005, total)) - _poly_at(line, cum, maxf(sp - 0.0005, 0.0))).normalized()
					var outw := Vector3(p.x - c.x, p.y - c.y, 0.0).normalized()
					var edge := smoothstep(0.0, 0.18, t_out) * smoothstep(1.0, 0.86, t_out) if not upper else smoothstep(0.0, 0.12, t_out) * smoothstep(1.0, 0.94, t_out)
					var L: float
					var d0: Vector3; var d1: Vector3
					if upper:
						L = (0.0046 + 0.0032 * t_out) * (0.55 + 0.45 * edge) * rng.randf_range(0.85, 1.08)
						d0 = (outw * (0.15 + 0.25 * t_out) + Vector3(0, 0.12, 1.0)).normalized()
						d1 = (outw * (0.25 + 0.35 * t_out) + Vector3(0, 1.0, 0.35)).normalized()
					else:
						L = (0.0032 + 0.0020 * t_out) * (0.5 + 0.5 * edge) * rng.randf_range(0.9, 1.06)
						d0 = (outw * 0.25 + Vector3(0, -0.55, 1.0)).normalized()
						d1 = (outw * 0.35 + Vector3(0, -1.0, 0.25)).normalized()
					d0 = d0.rotated(Vector3(0, 0, 1), rng.randf_range(-0.06, 0.06))
					var root := p + Vector3(0, 0.0, 0.0005) - outw * (0.0003 if upper else 0.0002)
					var segs := 5; var prev := root; var w0 := 0.00042 if upper else 0.00034
					var rows: Array = []
					for s in segs + 1:
						var f := float(s) / segs
						var dir := d0.slerp(d1, f * f).normalized()
						if s > 0: prev = prev + dir * (L / segs)
						var half := lerpf(w0, 0.00005, pow(f, 0.8)) * 0.5
						var side := tg * half
						rows.append([prev - side, prev + side])
					for s in segs:
						var a0: Vector3 = rows[s][0]; var a1: Vector3 = rows[s][1]; var b0: Vector3 = rows[s + 1][0]; var b1: Vector3 = rows[s + 1][1]
						for q in [a0, a1, b1, a0, b1, b0]: st.add_vertex(q)
			st.generate_normals()
			var mi := MeshInstance3D.new(); mi.name = "Lashes3D"; mi.mesh = st.commit(); mi.material_override = m
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			face.get_parent().add_child(mi); mi.transform = face.transform; lash_nodes.append(mi)
	## Брови (3D): волоски по фото (tools/heads/brows_3d.py → <id>_brows.json рядом с фото): корень на коже, направление
	## роста, нормаль; волосок — тонкая лента (0,11 → 0,02 мм), сначала чуть приподнят над кожей, к кончику ложится на неё
	func _brows_build(hd: Node3D, hid: String) -> void:
		var jp := ProjectSettings.globalize_path("res://assets/heads/%s_brows.json" % hid)
		if not FileAccess.file_exists(jp): return
		var js = JSON.parse_string(FileAccess.get_file_as_string(jp))
		if not (js is Dictionary): return
		var face: MeshInstance3D = null
		for fm: MeshInstance3D in hd.find_children("face*", "MeshInstance3D", true, false): face = fm; break
		if face == null: return
		var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for hr in js.hairs:
			var p0 := Vector3(hr.p[0], hr.p[1], hr.p[2]); var d := Vector3(hr.d[0], hr.d[1], hr.d[2]).normalized(); var n := Vector3(hr.n[0], hr.n[1], hr.n[2]).normalized()
			var L: float = float(hr.len) * 0.85
			var side := n.cross(d).normalized()
			var segs := 4; var prev := p0 + n * 0.00015; var rows: Array = []
			for s in segs + 1:
				var f := float(s) / segs
				var dir := (d + n * lerpf(0.35, -0.12, f)).normalized()               # поднимается от кожи и снова ложится
				if s > 0: prev += dir * (L / segs)
				var half := lerpf(0.00016, 0.00003, f) * 0.5
				rows.append([prev - side * half, prev + side * half])
			for s in segs:
				var a0: Vector3 = rows[s][0]; var a1: Vector3 = rows[s][1]; var b0: Vector3 = rows[s + 1][0]; var b1: Vector3 = rows[s + 1][1]
				st.set_normal(n)
				for q in [a0, a1, b1, a0, b1, b0]: st.add_vertex(q)
		var m := StandardMaterial3D.new(); m.albedo_color = Color(0.13, 0.095, 0.07); m.roughness = 0.5; m.metallic_specular = 0.35
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		var mi := MeshInstance3D.new(); mi.name = "Brows3D"; mi.mesh = st.commit(); mi.material_override = m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		face.get_parent().add_child(mi); mi.transform = face.transform
	## Каска выше на голове (брови видны целиком): вершины поверхностей каски сдвигаются вверх (они на кости головы)
	const HELMET_UP := {}
	static var _helmet_cache := {}
	static func _raise_helmet(mi: MeshInstance3D, dy: float) -> void:
		var src: Mesh = mi.mesh
		if src == null or src.get_blend_shape_count() > 0: return
		var key := "%s|%s" % [src.get_rid(), dy]
		if _helmet_cache.has(key): mi.mesh = _helmet_cache[key]; return
		var am := ArrayMesh.new(); var hit := false
		for si in src.get_surface_count():
			var arr: Array = src.surface_get_arrays(si); var m0 := src.surface_get_material(si)
			if m0 != null and String(m0.resource_name).begins_with("m_helmet"):
				var vv: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
				for i in vv.size(): vv[i].y += dy
				arr[Mesh.ARRAY_VERTEX] = vv; hit = true
			am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
			am.surface_set_material(si, m0)
		_helmet_cache[key] = am if hit else src; mi.mesh = _helmet_cache[key]
	## Стоячий воротник спецодежды. В сетке тела стойка собрана из кусков горловины исходной одежды: складки «гофре», трещины
	## между кусками, рваный край горловины поверх стойки. При загрузке стойка и край горловины убираются (треугольники выше
	## уровня на 1 см ниже основания шеи), вместо них строится новая стойка: ровная лента по контуру горловины (радиус по
	## точкам куртки, сглажен по окружности), высота 4,5 см, толщина 4 мм, кромка скруглена, нижний край лежит поверх
	## горловины; спереди — молния. Веса: низ — грудь, верх — 40 % шеи (воротник следует за наклоном головы без изломов).
	static var _collar_cache := {}
	const COLLAR_H := 0.045
	static func _smooth_collar(mi: MeshInstance3D, neck0: Vector3, fem := false, kind := "itr", pel_y := 1.0) -> void:
		var key := mi.mesh.get_rid()
		if _collar_cache.has(key):
			var c: Array = _collar_cache[key]; mi.mesh = c[0]
			if c[1] != null: _collar_attach(mi, c[1], c[2])
			return
		var bn := -1; var bc := -1
		for k in mi.skin.get_bind_count():
			var nmb := String(mi.skin.get_bind_name(k))
			if nmb == "neck": bn = k
			elif nmb == "chest": bc = k
		var src: Mesh = mi.mesh
		var cloth := ["m_main", "m_zone", "m_yoke", "m_reflect"]
		var has_cloth := false
		for si in src.get_surface_count():
			var m0 := src.surface_get_material(si)
			if m0 != null and String(m0.resource_name) in cloth: has_cloth = true
		if bn < 0 or bc < 0 or not has_cloth: _collar_cache[key] = [src, null, null]; return
		var y_cut := neck0.y - 0.01
		var ycut := func(th: float) -> float: return neck0.y - 0.01 - 0.035 * smoothstep(1.6, 0.4, absf(th))   # спереди горловина ниже (застёжка)
		# контур горловины: наружный радиус куртки в поясе y_cut − 2 см … y_cut по углу (36 секторов), затем сглаживание
		var NS := 36; var rad: Array = []; rad.resize(NS); rad.fill(9.0)                   # внутренний край горловины: наименьший радиус ткани
		var zone_mat: Material = null
		for si in src.get_surface_count():
			var m0 := src.surface_get_material(si)
			if m0 == null or not (String(m0.resource_name) in cloth): continue
			if String(m0.resource_name) == "m_zone": zone_mat = m0
			var vv: PackedVector3Array = src.surface_get_arrays(si)[Mesh.ARRAY_VERTEX]
			for v in vv:
				var d := Vector2(v.x - neck0.x, v.z - neck0.z); var r := d.length(); var yc0: float = ycut.call(atan2(d.x, d.y))
				if v.y < yc0 - 0.02 or v.y > yc0 + 0.003 or r > 0.13 or r < 0.03: continue
				var sec := int(floor((atan2(d.x, d.y) + PI) / TAU * NS)) % NS
				rad[sec] = minf(float(rad[sec]), r)
		var cnt := 0
		for v in rad: if float(v) < 9.0: cnt += 1
		if cnt < NS / 2: _collar_cache[key] = [src, null, null]; return
		for k in NS:                                                       # пустые секторы — по соседям
			if float(rad[k]) >= 9.0:
				var j := 1
				while float(rad[(k + j) % NS]) >= 9.0 and j < NS: j += 1
				rad[k] = rad[(k + j) % NS]
		var sm: Array = []
		for k in NS:
			var acc := 0.0
			for j in range(-2, 3): acc += float(rad[(k + j + NS) % NS])
			sm.append(acc / 5.0 + 0.006)                                   # низ стойки — чуть снаружи края горловины (закрывает его)
		# 0) подол куртки поверх брюк: в сетке брюки местами выходили наружу сквозь жёлтый подол (рваная кромка на поясе).
		# Наружная поверхность подола — по секторам (72) и высоте (5 мм); брюки в этой зоне утапливаются на 6 мм под неё
		var hem := {}; var hem_c := {}; var hem_top := {}
		for si in src.get_surface_count():
			var m0 := src.surface_get_material(si)
			if m0 == null or String(m0.resource_name) != "m_zone": continue
			var vv: PackedVector3Array = src.surface_get_arrays(si)[Mesh.ARRAY_VERTEX]
			for v in vv:
				if v.y > pel_y + 0.06 or v.y < pel_y - 0.25 or absf(v.x) > 0.215: continue    # только корпус (манжеты опущенных рук — мимо)
				var yb := int(floor(v.y / 0.005))
				if not hem_c.has(yb): hem_c[yb] = [INF, -INF]
				hem_c[yb][0] = minf(hem_c[yb][0], v.z); hem_c[yb][1] = maxf(hem_c[yb][1], v.z)
			for v in vv:
				if v.y > pel_y + 0.06 or v.y < pel_y - 0.25 or absf(v.x) > 0.215: continue
				var yb := int(floor(v.y / 0.005)); var cz := (float(hem_c[yb][0]) + float(hem_c[yb][1])) * 0.5
				var d := Vector2(v.x, v.z - cz); var sec := int(floor((atan2(d.x, d.y) + PI) / TAU * 72.0)) % 72
				var kk := Vector2i(sec, yb)
				hem[kk] = maxf(float(hem.get(kk, 0.0)), d.length())
				hem_top[sec] = maxf(float(hem_top.get(sec, -INF)), v.y)
		var hem_n := 0
		# 1) убрать старую стойку и рваный край горловины
		var am := ArrayMesh.new()
		for si in src.get_surface_count():
			var arr: Array = src.surface_get_arrays(si); var m0 := src.surface_get_material(si)
			var mnm := String(m0.resource_name) if m0 != null else ""
			if mnm != "" and not mnm.begins_with("m_helmet") and mnm != "m_lace":   # ткань, планка, молния, бегунок — всё у горловины
				var vv: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]; var ii: PackedInt32Array = arr[Mesh.ARRAY_INDEX]; var out := PackedInt32Array()
				for t in range(0, ii.size(), 3):
					var c := (vv[ii[t]] + vv[ii[t + 1]] + vv[ii[t + 2]]) / 3.0
					var dc := Vector2(c.x - neck0.x, c.z - neck0.z)
					if c.y > float(ycut.call(atan2(dc.x, dc.y))):
						var fs := (atan2(dc.x, dc.y) + PI) / TAU * NS - 0.5; var ks := int(floor(fs))
						var rs := lerpf(float(sm[(ks + NS) % NS]), float(sm[(ks + 1) % NS]), fs - ks)
						if dc.length() < rs + 0.008: continue                    # только кромка горловины и старая стойка (плечи остаются)
					out.append(ii[t]); out.append(ii[t + 1]); out.append(ii[t + 2])
				arr[Mesh.ARRAY_INDEX] = out
			if mnm == "m_main" and not hem.is_empty():
				var vv2: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
				for i in vv2.size():
					var v := vv2[i]; var yb := int(floor(v.y / 0.005))
					if not hem_c.has(yb): continue
					var cz := (float(hem_c[yb][0]) + float(hem_c[yb][1])) * 0.5
					var d := Vector2(v.x, v.z - cz); var sec := int(floor((atan2(d.x, d.y) + PI) / TAU * 72.0)) % 72
					var ro: float = hem.get(Vector2i(sec, yb), 0.0)
					if v.y > float(hem_top.get(sec, -INF)) - 0.006: continue                # выше подола — сама куртка (не трогать)
					if ro <= 0.0 or d.length() <= ro - 0.006 or d.length() > ro + 0.02 or absf(v.x) > 0.215: continue   # только брюки у подола (не рукава)
					var nd := d.normalized() * (ro - 0.006)
					vv2[i] = Vector3(nd.x, v.y, cz + nd.y); hem_n += 1
				arr[Mesh.ARRAY_VERTEX] = vv2
			var bsa: Array = src.surface_get_blend_shape_arrays(si) if src.get_blend_shape_count() > 0 else []
			am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, bsa)
			am.surface_set_material(si, m0)
		if G.world != null and G.world.args.has("neckdbg"): print("HEM утоплено вершин брюк: ", hem_n)
		# 2) новая стойка: наружная и внутренняя стенки, скруглённая кромка, нижний подгиб
		var seg := 72
		var prof := [[-0.02, 0.0, 1.0], [0.0, 0.0, 1.0], [0.015, 0.0, 1.0], [COLLAR_H - 0.006, -0.004, 1.0], [COLLAR_H - 0.0015, -0.0045, 1.0], [COLLAR_H, -0.0065, 0.0],
			[COLLAR_H - 0.0015, -0.0085, -1.0], [COLLAR_H - 0.006, -0.0085, -1.0], [0.002, -0.0045, -1.0], [-0.008, -0.004, -1.0]]   # (высота, радиальный сдвиг, сторона)
		var V := PackedVector3Array(); var N := PackedVector3Array(); var UV := PackedVector2Array(); var B := PackedInt32Array(); var W := PackedFloat32Array(); var C := PackedColorArray()
		var IDX := PackedInt32Array()
		var circ := 0.0
		for k in NS: circ += float(sm[k]) * TAU / NS
		for i in prof.size():
			var pr: Array = prof[i]
			for j in seg + 1:
				var th := -PI + TAU * float(j) / seg
				var f := (th + PI) / TAU * NS - 0.5; var k0 := int(floor(f)); var fr := f - k0
				var r := lerpf(float(sm[(k0 + NS) % NS]), float(sm[(k0 + 1) % NS]), fr)
				var dir := Vector3(sin(th), 0.0, cos(th))
				# низ — по горловине куртки, верх — по шее с зазором 1 см (стойка облегает шею, как у настоящей куртки)
				var ax := (0.069 if fem else 0.074) + 0.010; var af := (0.054 if fem else 0.058) + 0.010; var ab := (0.061 if fem else 0.066) + 0.010
				var top := Vector3(sin(th) * ax, 0.0, -0.004 + cos(th) * (af if cos(th) > 0.0 else ab))
				var bot := dir * (r + 0.009)                                   # низ — снаружи кромки обрезки горловины (закрывает её зубцы)
				var tt := clampf(float(pr[0]) / COLLAR_H, 0.0, 1.0)
				var q := bot.lerp(top, smoothstep(0.3, 1.0, tt))                 # нижняя треть — вертикально, выше — к шее
				var yb: float = ycut.call(th) + 0.01; var ytop := neck0.y + COLLAR_H
				var yv := (yb + float(pr[0])) if float(pr[0]) <= 0.0 else lerpf(yb, ytop, float(pr[0]) / COLLAR_H)
				var p := Vector3(neck0.x + q.x, yv, neck0.z + q.z) + dir * float(pr[1])
				V.append(p)
				var side := float(pr[2])
				N.append((dir * side + Vector3(0, 0.12 * side if absf(side) > 0.0 else 1.0, 0)).normalized())
				UV.append(Vector2(circ * float(j) / seg, float(pr[0]) + 0.1 * float(i)))
				var wn := 0.4 * smoothstep(0.0, COLLAR_H, float(pr[0]))
				B.append_array([bc, bn, 0, 0]); W.append_array([1.0 - wn, wn, 0.0, 0.0])
				C.append(Color(0.0, 0.0, 0.0, 0.0))
		for i in prof.size() - 1:
			for j in seg:
				var a0 := i * (seg + 1) + j; var b0 := a0 + 1; var c0 := a0 + seg + 2; var d0 := a0 + seg + 1
				IDX.append_array([a0, c0, b0, a0, d0, c0])
		var arr2 := []; arr2.resize(Mesh.ARRAY_MAX)
		arr2[Mesh.ARRAY_VERTEX] = V; arr2[Mesh.ARRAY_NORMAL] = N; arr2[Mesh.ARRAY_TEX_UV] = UV; arr2[Mesh.ARRAY_BONES] = B; arr2[Mesh.ARRAY_WEIGHTS] = W
		arr2[Mesh.ARRAY_COLOR] = C; arr2[Mesh.ARRAY_INDEX] = IDX
		var cm := ArrayMesh.new(); cm.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr2)
		var st := SurfaceTool.new(); st.create_from(cm, 0); st.generate_tangents(); cm = st.commit()
		_collar_cache[key] = [am, cm, zone_mat]; mi.mesh = am
		_collar_attach(mi, cm, zone_mat)
		if G.world != null and G.world.args.has("neckdbg"): print("COLLAR новая стойка ", mi.name, " r=", sm[0], "…", sm[NS / 2])
	## Стойка — отдельная сетка на том же скелете и привязке; материал — как у жёлтой зоны куртки (ИТР) или основной ткани
	static func _collar_attach(mi: MeshInstance3D, cm: Mesh, zone_mat) -> void:
		var c := MeshInstance3D.new(); c.name = "Collar"; c.mesh = cm; c.skin = mi.skin
		mi.get_parent().add_child(c); c.transform = mi.transform; c.skeleton = mi.skeleton
		c.set_meta("collar_of", mi); c.set_meta("zone_mat", zone_mat)
		if mi.has_meta("lod"): c.set_meta("lod", true)
	## Профиль шеи сзади (оси головы, м): y, полуширина, задний край z, передний край z. Верх — под основанием черепа на
	## уровне мочек ушей: шея почти шириной с челюсть (мышцы от сосцевидных отростков), угол челюсти сзади не виден;
	## ниже — талия шеи, к воротнику — расширение (трапеция).
	const NECK_PROF := [[-0.02, 0.058, -0.092, 0.034], [-0.035, 0.058, -0.087, 0.035], [-0.05, 0.062, -0.080, 0.035], [-0.065, 0.063, -0.075, 0.036],
		[-0.085, 0.061, -0.071, 0.038], [-0.11, 0.058, -0.068, 0.040]]
	static func _neck_prof(y: float) -> Vector3:
		var P: Array = NECK_PROF
		if y >= float(P[0][0]): return Vector3(P[0][1], P[0][2], P[0][3])
		for i in range(1, P.size()):
			if y >= float(P[i][0]):
				var t := smoothstep(0.0, 1.0, (y - float(P[i - 1][0])) / (float(P[i][0]) - float(P[i - 1][0])))
				return Vector3(lerpf(P[i - 1][1], P[i][1], t), lerpf(P[i - 1][2], P[i][2], t), lerpf(P[i - 1][3], P[i][3], t))
		return Vector3(P[-1][1], P[-1][2], P[-1][3])
	static func _shape_neck(hd: Node3D, yc: float, fem: bool, hk: float) -> void:
		var Wc := (0.069 if fem else 0.074) / hk; var Fc := (0.054 if fem else 0.058) / hk; var Bc := (0.061 if fem else 0.066) / hk
		var sf := 0.9 if fem else 1.0                                              # у женщин шея тоньше
		for nk: MeshInstance3D in hd.find_children("neck*", "MeshInstance3D", true, false):
			nk.scale = Vector3.ONE
			if nk.mesh == null or nk.mesh.get_blend_shape_count() > 0: continue
			var key := "%s|%.3f|%s|%.3f" % [nk.mesh.get_rid(), yc, fem, hk]
			if _neck_shape_cache.has(key): nk.mesh = _neck_shape_cache[key]; continue
			var am := ArrayMesh.new()
			for si in nk.mesh.get_surface_count():
				var arr: Array = nk.mesh.surface_get_arrays(si)
				var vv: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]; var nn: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
				var bins := {}
				for v in vv:
					var bk := int(floor(v.y / 0.01))
					if not bins.has(bk): bins[bk] = [INF, -INF, INF, -INF]
					var e: Array = bins[bk]; e[0] = minf(e[0], v.x); e[1] = maxf(e[1], v.x); e[2] = minf(e[2], v.z); e[3] = maxf(e[3], v.z)
				for i in vv.size():
					var v := vv[i]; var e: Array = bins[int(floor(v.y / 0.01))]
					var cx := (float(e[0]) + float(e[1])) * 0.5; var cz := (float(e[2]) + float(e[3])) * 0.5
					var rx := maxf((float(e[1]) - float(e[0])) * 0.5, 0.01); var rz := maxf((float(e[3]) - float(e[2])) * 0.5, 0.01)
					var xn := (v.x - cx) / rx; var zn := (v.z - cz) / rz
					if zn < 0.0: zn = -pow(-zn, 0.75)                                    # сзади — плоскость затылка, а не круглая труба
					var vy := v.y + maxf(0.0, v.y + 0.05) * 1.1                           # верх шеи — выше, внутрь черепа и за корни ушей: без просветов
					var pr := _neck_prof(vy)
					var hw := pr.x * sf; var zb := pr.y * sf; var zf := pr.z
					var k := smoothstep(minf(yc + 0.06, -0.11), yc, v.y)                   # к воротнику — по его контуру
					var flare := 0.0                                                        # под воротником не шире: шея поворачивается с головой и не должна выходить из-под куртки
					hw = lerpf(hw, Wc + flare, k); zb = lerpf(zb, -0.004 / hk - Bc - flare * 0.5, k); zf = lerpf(zf, -0.004 / hk + Fc + flare * 0.5, k)
					var czn := (zb + zf) * 0.5; var rzn := (zf - zb) * 0.5
					# спереди шея уже нижней челюсти (сбоку от подбородка не выпирает), сзади — шире (трапеция, затылок)
					var hf0 := 0.045 if fem else 0.049; var hw_f := minf(hw, lerpf(hf0, hw, k))
					var back := smoothstep(0.35, -0.55, zn)
					vv[i] = Vector3(xn * lerpf(hw_f, hw, back), vy, czn + zn * rzn)
					if nn.size() == vv.size():
						var n := nn[i]; nn[i] = Vector3(n.x * rx / hw, n.y, n.z * rz / rzn).normalized()
				arr[Mesh.ARRAY_VERTEX] = vv
				if nn.size() == vv.size(): arr[Mesh.ARRAY_NORMAL] = nn
				arr[Mesh.ARRAY_TANGENT] = null
				am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
				am.surface_set_material(si, nk.mesh.surface_get_material(si))
			_neck_shape_cache[key] = am; nk.mesh = am
	# ---------- ворот нательной водолазки и затылок ----------
	## Стоячий воротник куртки шире шеи на 2–3 см: сзади и сбоку в щель было видно изнанку куртки (тёмная «дыра» вокруг шеи).
	## Под курткой — трикотажная водолазка (термобельё, как носят зимой на карьере): её ворот в рубчик облегает шею от
	## ворота куртки до середины шеи и закрывает стык. Сетка в осях модели, движется вместе с костью шеи.
	var neck_ring: MeshInstance3D = null
	const NECK_RING := [[1.50, 0.086, 0.074, 0.074, -0.004], [1.556, 0.079, 0.070, 0.069, -0.004], [1.578, 0.072, 0.065, 0.066, -0.008],
		[1.594, 0.062, 0.060, 0.064, -0.014], [1.612, 0.0585, 0.0575, 0.0625, -0.016], [1.632, 0.058, 0.057, 0.062, -0.017], [1.642, 0.0595, 0.0585, 0.0635, -0.017], [1.647, 0.0565, 0.055, 0.060, -0.017]]
	func _neck_ring_make(fem: bool) -> void:
		var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var seg := 72; var k := 0.88 if fem else 1.0; var dy := 0.0
		var rows: Array = []
		for r in NECK_RING:
			var row: Array = []
			for j in seg + 1:
				var th := TAU * float(j) / seg; var sn := sin(th); var cs := cos(th)
				var rib := 1.0 + 0.012 * sin(th * 64.0) * (1.0 if float(r[0]) > 1.585 else 0.0)   # рубчик видимой части
				var zr: float = (float(r[2]) if cs > 0.0 else float(r[3]))
				row.append(Vector3(float(r[1]) * k * sn * rib, float(r[0]) + dy, float(r[4]) + zr * k * cs * rib))
			rows.append(row)
		for i in rows.size() - 1:
			for j in seg:
				var a: Vector3 = rows[i][j]; var b: Vector3 = rows[i][j + 1]; var c: Vector3 = rows[i + 1][j + 1]; var d: Vector3 = rows[i + 1][j]
				st.set_uv(Vector2(float(j) / seg, float(i))); st.add_vertex(a); st.add_vertex(c); st.add_vertex(b)
				st.add_vertex(a); st.add_vertex(d); st.add_vertex(c)
		st.generate_normals()
		var m := StandardMaterial3D.new(); m.albedo_color = Color(0.055, 0.058, 0.064); m.roughness = 0.96; m.cull_mode = BaseMaterial3D.CULL_DISABLED
		neck_ring = MeshInstance3D.new(); neck_ring.name = "NeckRing"; neck_ring.mesh = st.commit(); neck_ring.material_override = m
		skel.add_child(neck_ring)
	func _neck_ring_update() -> void:
		var i: int = bi.get("neck", -1)
		if i < 0: return
		neck_ring.transform = skel.get_bone_global_pose(i) * skel.get_bone_global_rest(i).affine_inverse()
	## Затылок под каской: оболочка волос модели головы — короткие волосы с ровной мягкой линией роста (шейдер hair_nape)
	## и зона роста на черепе (поверхность scalp, шейдер hair_scalp): у обеих граница — зубцы треугольников, теперь не видна
	const SCALP_SH := preload("res://shaders/hair_scalp.gdshader")
	func _nape_hair(hd: Node3D, col: Color) -> void:
		# линия роста на затылке — на уровне мочек ушей (как у мужской стрижки), к ушам поднимается, огибает ухо сзади;
		# волосы рисуются на зоне роста черепа, на коже затылка и на верху шеи — по одной кривой, без шва между сетками
		var low := {"line_back": -0.060, "line_rise": 0.050, "a0": 0.3, "a1": 1.0, "a_max": 1.12}   # только затылок, за ушами без тёмных полос
		for mi: MeshInstance3D in hd.find_children("hair_shell*", "MeshInstance3D", true, false):
			mi.visible = false                              # сплошная оболочка (чёрная, с ломаной кромкой) не нужна: волосы — текстурой на коже
		var ht: Texture2D = load("res://assets/hair/nape_short.png")
		col = Color(maxf(col.r, 0.07), maxf(col.g, 0.055), maxf(col.b, 0.045))   # чёрные волосы — не «дыра»: пигмент ≈ 0,05–0,08 и блик
		for mi: MeshInstance3D in hd.find_children("*", "MeshInstance3D", true, false):
			var nm := String(mi.name)
			if not (nm.begins_with("skull") or nm.begins_with("neck")): continue
			for si in mi.mesh.get_surface_count():
				var m0: Material = mi.mesh.surface_get_material(si)
				var rn := String(m0.resource_name) if m0 != null else ""
				if rn != "scalp" and rn != "skin": continue
				var cur: Material = mi.get_surface_override_material(si) if mi.get_surface_override_material(si) != null else m0
				var skin_c := Color(0.75, 0.58, 0.48); var rough := 0.6
				if rn == "skin" and cur is StandardMaterial3D: skin_c = (cur as StandardMaterial3D).albedo_color; rough = (cur as StandardMaterial3D).roughness
				elif rn == "scalp":
					for mj in mi.mesh.get_surface_count():
						var mk: Material = mi.get_surface_override_material(mj) if mi.get_surface_override_material(mj) != null else mi.mesh.surface_get_material(mj)
						if mk is StandardMaterial3D and String(mi.mesh.surface_get_material(mj).resource_name) == "skin": skin_c = (mk as StandardMaterial3D).albedo_color
				var sc := ShaderMaterial.new(); sc.shader = SCALP_SH
				sc.set_shader_parameter("hair_color", col); sc.set_shader_parameter("skin_color", skin_c); sc.set_shader_parameter("skin_rough", rough); sc.set_shader_parameter("hair_tex", ht)
				for k in low: sc.set_shader_parameter(k, low[k])
				mi.set_surface_override_material(si, sc)

	# ---------- сумка с ноутбуком: на спине, ремень через правое плечо и грудь к левому боку ----------
	## Сумка — отдельное тело на подвесе (маятник с затуханием): точка подвеса на пояснице, сумка отстаёт при разгоне и
	## торможении, раскачивается при перехватах на лестнице и успокаивается (≈1,1 Гц, затухание 0,3); к спине не проходит
	## (наклон наружу не меньше упора в ягодицы). Режимы: "back" — на спине, "hand" — в руке за ручку (bag_hand — 0/1),
	## "free" — лежит (родитель — машина). Ремень — лента из звеньев по точкам на одежде, пересчёт каждый кадр.
	var bag: Node3D = null
	var bag_mode := ""
	var bag_pref := "side"                         # обычно — на плече у бедра; на лестнице — за спиной (руки свободны, сумка не бьёт по ступеням)
	var bag_auto := true                           # положение выбирается само (сценарий может взять сумку в руку и положить — тогда false)
	var _bag_blend := 0.0
	var _bag_from := Transform3D.IDENTITY
	var bag_hand := 1
	var _bag_ang := Vector2(0.16, 0.0)            # наклон наружу (x) и вбок (y), рад
	var _bag_vel := Vector2.ZERO
	var _bag_prev := Vector3.INF
	var _bag_pv := Vector3.ZERO
	var _bag_strap: Array = []
	const BAG_W := 0.40; const BAG_H := 0.30; const BAG_D := 0.09
	const BAG_MASS := 3.2                         # сумка с ноутбуком и кабелем, кг (на частоту маятника не влияет — влияет на затухание о спину)
	func bag_make() -> Node3D:
		if bag != null: return bag
		var M := StandardMaterial3D.new(); M.albedo_color = Color(0.03, 0.03, 0.035); M.roughness = 0.82
		var M2 := StandardMaterial3D.new(); M2.albedo_color = Color(0.015, 0.015, 0.018); M2.roughness = 0.6
		var Mm := StandardMaterial3D.new(); Mm.albedo_color = Color(0.55, 0.56, 0.58); Mm.metallic = 0.9; Mm.roughness = 0.35
		bag = Node3D.new(); bag.name = "LaptopBag"
		var k := Kit.new()
		k.box(M, Vector3(BAG_W, BAG_H, BAG_D), Vector3(0, -BAG_H * 0.5, -BAG_D * 0.5))                       # корпус (ноутбук внутри)
		k.box(M, Vector3(BAG_W - 0.02, BAG_H * 0.55, 0.012), Vector3(0, -BAG_H * 0.3, -BAG_D - 0.004))         # клапан наружного кармана
		k.box(M2, Vector3(BAG_W - 0.03, 0.006, 0.006), Vector3(0, -0.004, -BAG_D * 0.5))                       # молния по верху
		k.box(M2, Vector3(BAG_W * 0.92, 0.012, 0.004), Vector3(0, -BAG_H * 0.56, -BAG_D - 0.011))              # окантовка клапана
		for sx in [-1.0, 1.0]:
			k.box(M2, Vector3(0.012, 0.05, 0.03), Vector3(sx * 0.14, 0.016, -BAG_D * 0.5))                    # стойки ручки
			k.box(Mm, Vector3(0.016, 0.03, 0.006), Vector3(sx * (BAG_W * 0.5 + 0.003), -0.02, -BAG_D * 0.5))  # полукольца ремня
		k.box(M2, Vector3(0.30, 0.014, 0.022), Vector3(0, 0.044, -BAG_D * 0.5))                              # ручка
		k.build(bag, false)
		var sm := StandardMaterial3D.new(); sm.albedo_color = Color(0.025, 0.025, 0.03); sm.roughness = 0.75
		for i in 11:
			var seg := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = Vector3(0.038, 1.0, 0.004); seg.mesh = bm; seg.material_override = sm
			seg.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON; _bag_strap.append(seg)
		bag_set(bag_pref)
		return bag
	func bag_set(mode: String, hand := 1, par: Node3D = null, xf := Transform3D.IDENTITY) -> void:
		bag_mode = mode; bag_hand = hand
		var want: Node = skel if mode != "free" else par
		if bag.get_parent() != want:
			if bag.get_parent() != null: bag.get_parent().remove_child(bag)
			want.add_child(bag)
		for seg in _bag_strap:
			if (seg as Node).get_parent() != want:
				if (seg as Node).get_parent() != null: (seg as Node).get_parent().remove_child(seg)
				want.add_child(seg)
		if mode == "free": bag.transform = xf
		_bag_prev = Vector3.INF
	func bag_remove() -> void:
		if bag == null: return
		for seg in _bag_strap: (seg as Node).queue_free()
		_bag_strap = []; bag.queue_free(); bag = null; bag_mode = ""
	func _bone_pt(bn: String, off: Vector3) -> Vector3:
		var i: int = bi[bn]
		return skel.get_bone_global_pose(i).origin + _delta(i) * off
	func _bag_update(dt: float) -> void:
		if bag_mode == "free":
			_strap_lay(bag.transform, bag.get_parent() as Node3D); return
		var frozen := dt < 0.002                                          # время почти стоит (пауза, кадр съёмки): инерцию не пересчитывать
		dt = clampf(dt, 0.001, 0.05)
		if bag_mode == "back" or bag_mode == "side" or (bag_mode == "hand" and bag_auto):   # три положения: на плече, за спиной, в руке (плавно)
			var pref := bag_pref
			if G.world != null and G.world.args.has("bagmode"): pref = str(G.world.args.bagmode)   # отладка: --bagmode=side|back|hand
			elif is_indoor: pref = "hand"                                   # в помещении — за ручки в руке
			var want := "back" if (not lad.is_empty() or climbing or not seat.is_empty()) else pref
			if want != bag_mode: _bag_from = bag.transform; _bag_blend = 0.6; bag_mode = want; bag_hand = 1; _bag_ang = Vector2(0.16, 0.0) if want == "back" else Vector2(0.0, -0.08); _bag_vel = Vector2.ZERO
		if bag_mode == "hand" and lad.is_empty() and seat.is_empty():   # несёт за ручки: рука опущена и чуть отведена (сумка не бьёт по бедру), кулак сжат
			var sdh := "L" if bag_hand == 0 else "R"
			_arm_side(sdh, 0.04, 0.2, 0.06, dt); _wr("hand." + sdh, _e(0.0)); _fingers_to(sdh, 0.95, dt)
		var anchor: Vector3; var B: Basis
		if bag_mode == "back":
			anchor = _bone_pt("spine", Vector3(0.0, 0.06, -0.155)); B = _delta(bi["spine"])
		elif bag_mode == "side":                                    # у правого бедра: ремень через правое плечо, сумка плашмя к бедру
			anchor = _bone_pt("spine", Vector3(-0.165, -0.03, -0.205)); B = _delta(bi["spine"])   # сдвинута назад: рука проходит перед сумкой
		else:
			var sd := "L" if bag_hand == 0 else "R"
			anchor = _bone_pt("hand." + sd, Vector3(0.0, -0.07, 0.015))         # середина кулака — за неё держится ручка
			B = Basis(Vector3.UP, (_delta(bi["pelvis"]).get_euler().y))
		# ускорение точки подвеса в мировых осях → эффективная тяжесть в осях опоры
		var wa: Vector3 = skel.global_transform * anchor
		if _bag_prev == Vector3.INF or (wa - _bag_prev).length() > 0.5: _bag_prev = wa; _bag_pv = Vector3.ZERO   # перенос фигуры — без рывка
		if not frozen:
			var v := (wa - _bag_prev) / dt; var acc := ((v - _bag_pv) / dt).limit_length(12.0)
			_bag_prev = wa; _bag_pv = _bag_pv.lerp(v, minf(1.0, dt * 20.0))
			var gw := Vector3(0, -9.81, 0) - acc
			var gl := (skel.global_transform.basis.orthonormalized() * B).inverse() * gw
			var eq := Vector2(atan2(-gl.z, -gl.y), atan2(gl.x, -gl.y))       # равновесие: сумка висит вдоль эффективной тяжести
			var w0 := 7.0; var z0 := 0.35 if bag_mode == "back" else 0.22
			_bag_vel += (w0 * w0 * (eq - _bag_ang) - 2.0 * z0 * w0 * _bag_vel) * dt
			_bag_ang += _bag_vel * dt
		if bag_mode == "back":
			var amin := 0.13                                                    # упор в ягодицы: не ближе к телу
			if _bag_ang.x < amin: _bag_ang.x = amin; _bag_vel.x = absf(_bag_vel.x) * 0.25
			_bag_ang.y = clampf(_bag_ang.y, -0.3, 0.3)
			_bag_ang.x = minf(_bag_ang.x, 0.55)                                 # ремень через грудь не даёт сумке отлететь от спины
		elif bag_mode == "side":
			if _bag_ang.y > -0.05: _bag_ang.y = -0.05; _bag_vel.y = -absf(_bag_vel.y) * 0.25   # упор в бедро: качается только наружу
			_bag_ang.y = maxf(_bag_ang.y, -0.6); _bag_ang.x = clampf(_bag_ang.x, -0.55, 0.55)
		else:
			_bag_ang = _bag_ang.clamp(Vector2(-0.7, -0.7), Vector2(0.7, 0.7))
		var R := B * Basis.from_euler(Vector3(_bag_ang.x, 0.0, _bag_ang.y))
		var RB := R if bag_mode == "back" else R * Basis(Vector3.UP, PI * 0.5)
		var org := anchor
		if bag_mode == "hand": org = anchor - RB * Vector3(0.0, 0.05, -BAG_D * 0.5)   # середина ручки — в кулаке, сумка висит отвесно под ней
		var tgt := Transform3D(RB, org)
		if _bag_blend > 0.0:
			_bag_blend = maxf(0.0, _bag_blend - dt)
			var k := smoothstep(0.0, 1.0, 1.0 - _bag_blend / 0.6)
			tgt = _bag_from.interpolate_with(tgt, k)
		bag.transform = tgt
		if bag_mode == "back": _strap_body()
		elif bag_mode == "side": _strap_side()
		else: _strap_lay(bag.transform, skel)
	## Ремень сумки на плече: от переднего верхнего угла по груди к правому плечу, через плечо — по спине к заднему углу
	func _strap_side() -> void:
		var bt := bag.transform
		var pts := [bt * Vector3(-BAG_W * 0.5 - 0.003, -0.02, -BAG_D * 0.5),       # передний угол (ось ширины сумки смотрит назад)
			_bone_pt("spine", Vector3(-0.19, 0.12, 0.05)),
			_bone_pt("upperarm.R", Vector3(0.05, 0.02, 0.10)),
			_bone_pt("upperarm.R", Vector3(0.045, 0.075, 0.0)),
			_bone_pt("upperarm.R", Vector3(0.035, 0.03, -0.09)),
			_bone_pt("spine", Vector3(-0.17, 0.14, -0.16)),
			bt * Vector3(BAG_W * 0.5 + 0.003, -0.02, -BAG_D * 0.5)]
		_strap_n = _body_normal
		_strap_draw(pts, skel)
	## Ремень на теле: правый верхний угол сумки → через правое плечо → по груди наискось → левый бок → левый угол сумки.
	## Точки — на одежде (кости + отступ поверх ткани), лента идёт по ним (без проникновения в тело при наклонах и шагах)
	func _strap_body() -> void:
		var bt := bag.transform
		var c0: Vector3 = bt * Vector3(-BAG_W * 0.5 - 0.003, -0.02, -BAG_D * 0.5); var sb := _bone_pt("upperarm.R", Vector3(0.03, 0.05, -0.11))
		var pts := [c0, _on_back(c0.lerp(sb, 0.33)), _on_back(c0.lerp(sb, 0.66)), sb,
			_bone_pt("upperarm.R", Vector3(0.045, 0.095, 0.0)),
			_bone_pt("upperarm.R", Vector3(0.06, 0.03, 0.115)),
			_bone_pt("chest", Vector3(0.0, 0.02, 0.17)),
			_bone_pt("spine", Vector3(0.12, 0.0, 0.155)),
			_bone_pt("spine", Vector3(0.215, -0.02, 0.02)),
			_bone_pt("spine", Vector3(0.19, 0.02, -0.15)),
			bt * Vector3(BAG_W * 0.5 + 0.003, -0.02, -BAG_D * 0.5)]
		_strap_n = _body_normal
		_strap_draw(pts, skel)
	## Точка ремня на спине: не ближе поверхности куртки (оценка по кости груди — 17,5 см за её осью), лежит на ней
	func _on_back(p: Vector3) -> Vector3:
		var i: int = bi["chest"]; var o := skel.get_bone_global_pose(i).origin; var D := _delta(i)
		var q := D.inverse() * (p - o)
		q.z = minf(q.z, -0.172) if q.z > -0.2 else q.z
		q.z = -0.172 if q.z > -0.172 else maxf(q.z, -0.185)                        # прижат к спине (не висит в воздухе)
		return o + D * q
	## Нормаль поверхности тела в точке (оси скелета): от оси корпуса наружу, у плеча — вверх
	func _body_normal(p: Vector3) -> Vector3:
		var c: Vector3 = skel.get_bone_global_pose(bi["chest"]).origin
		var n := Vector3(p.x - c.x, 0.0, p.z - c.z)
		var sh: Vector3 = skel.get_bone_global_pose(bi["upperarm.R"]).origin
		var up := clampf(1.0 - (sh.y + 0.03 - p.y) / 0.1, 0.0, 1.0) * (1.0 - clampf((Vector2(p.x - sh.x, p.z - sh.z).length() - 0.06) / 0.06, 0.0, 1.0))
		return (n.normalized() * (1.0 - up) + Vector3.UP * up).normalized()
	## Ремень, сложенный поверх сумки (в руке, на сиденье): петля над ручкой
	func _strap_lay(bt: Transform3D, par: Node3D) -> void:
		var zf := -BAG_D - 0.02                                                     # ремень сложен на наружной стороне сумки (не через руку)
		var pts := [bt * Vector3(-BAG_W * 0.5 - 0.003, -0.02, -BAG_D * 0.5), bt * Vector3(-BAG_W * 0.5 + 0.01, -0.03, zf), bt * Vector3(-0.15, -0.17, zf),
			bt * Vector3(-0.05, -0.2, zf), bt * Vector3(0.05, -0.2, zf), bt * Vector3(0.15, -0.17, zf), bt * Vector3(BAG_W * 0.5 - 0.01, -0.03, zf), bt * Vector3(BAG_W * 0.5 + 0.003, -0.02, -BAG_D * 0.5)]
		var face_n := (bt.basis * Vector3(0, 0, -1)).normalized()
		_strap_n = func(_p: Vector3) -> Vector3: return face_n
		_strap_draw(pts, par)
	## Ремень лежит плашмя: толщина — по нормали поверхности (наружу от тела или от стенки сумки), ширина — поперёк
	var _strap_n := Callable()
	func _strap_draw(pts: Array, _par: Node3D) -> void:
		for i in _bag_strap.size():
			var seg: MeshInstance3D = _bag_strap[i]
			if i + 1 >= pts.size(): seg.visible = false; continue
			seg.visible = true
			var a: Vector3 = pts[i]; var b: Vector3 = pts[i + 1]; var d := b - a; var L := maxf(d.length(), 0.001)
			var y := d / L
			var n: Vector3 = _strap_n.call((a + b) * 0.5) if _strap_n.is_valid() else Vector3.FORWARD
			n = (n - y * n.dot(y)); if n.length() < 0.05: n = y.cross(Vector3.UP).cross(y)
			n = n.normalized()
			var x := y.cross(n).normalized(); var z := x.cross(y)
			seg.transform = Transform3D(Basis(x, y * L, z), (a + b) * 0.5)

	# ---------- лестница по точкам опоры (правило трёх точек) ----------
	## lad — состояние лазания в осях родителя (машины): цели запястий и голеностопов, таз, наклон корпуса, взгляд.
	## Планировщик (ladder_up / ladder_down) перемещает по одной точке опоры за раз; поза каждый кадр собирается обратной
	## кинематикой: таз по цели, ноги — к точкам на ступенях, руки — к точкам хвата на поручнях.
	var lad := {}
	const LAD_ANKLE := 0.085          # высота голеностопа над подошвой
	const LAD_TOE := 0.1              # голеностоп позади точки опоры (середины ступени) — опора на переднюю часть стопы
	func _par_to_skel(p: Vector3) -> Vector3:
		return skel.global_transform.affine_inverse() * ((get_parent() as Node3D).global_transform * p)
	func _skel_to_par(p: Vector3) -> Vector3:
		return (get_parent() as Node3D).global_transform.affine_inverse() * (skel.global_transform * p)
	func _pose_ladder(dt: float) -> void:
		var pel_i: int = bi["pelvis"]
		rotation = Vector3(0.0, float(lad.yaw), 0.0)
		# таз — точно в цели планировщика: корень персонажа сдвигается так, чтобы таз (в позе покоя) оказался в точке
		skel.set_bone_pose_position(pel_i, skel.get_bone_rest(pel_i).origin)
		var pw: Vector3 = skel.global_transform * skel.get_bone_global_rest(pel_i).origin
		var par := get_parent() as Node3D
		position += par.global_transform.basis.inverse() * (par.global_transform * (lad.pelvis as Vector3) - pw)
		var lean: float = lad.get("lean", 0.1)
		_wr("pelvis", _e(lean * 0.3)); _wr("spine", _e(lean * 0.35)); _wr("chest", _e(lean * 0.35))
		for i in 2:   # ноги: голеностоп в точке опоры, стопа горизонтально (носок на ступени), колени — к лестнице
			var sd := "L" if i == 0 else "R"; var sg := 1.0 if i == 0 else -1.0
			_ik2("thigh." + sd, "shin." + sd, "foot." + sd, _par_to_skel(lad.foot[i]), Vector3(sg * 0.12, 0.25, 1.0))
			_wr("foot." + sd, _e(float(lad.foot_pitch[i])))
		for i in 2:   # руки: запястье у поручня, кисть пальцами вперёд, ладонь к поручню; локти вниз и в стороны
			var sd := "L" if i == 0 else "R"; var sg := 1.0 if i == 0 else -1.0
			var hr = (lad.get("hrot", [null, null]) as Array)[i]
			var pole: Vector3 = (lad.get("hpole", [null, null]) as Array)[i] if (lad.get("hpole", [null, null]) as Array)[i] != null else Vector3(sg * 0.8, -0.9, -0.3)
			_ik2("upperarm." + sd, "forearm." + sd, "hand." + sd, _par_to_skel(lad.hand[i]), Vector3(pole.x * sg if lad.has("hpole") else pole.x, pole.y, pole.z))
			_wr("hand." + sd, _e(-1.35, 0.0, sg * 0.12) if hr == null else _e(hr.x, hr.y * sg, hr.z * sg))
			_fingers_to(sd, (0.92 if lad.grip[i] else 0.28) if not lad.has("curl") else float(lad.curl[i]), dt)     # обхват поручня кулаком / раскрытая кисть при перехвате
		var lk: float = lad.get("look", -0.15)                    # взгляд: вверх на хват при подъёме, вниз на ступени при спуске
		_wr("neck", _e(lk * 0.45)); _wr("head", _e(lk * 0.55))
		if head_node != null: head_node.transform = skel.get_bone_global_pose(head_idx) * head_off
		_blend_pose(dt, "ladder")
		if head_node != null: head_node.transform = skel.get_bone_global_pose(head_idx) * head_off
		_dyn(dt)
		_face_anim(dt)
	## Текущие положения запястий и голеностопов (оси родителя) — начало лазания продолжает позу стоя без скачка
	func _lad_from_pose(yaw: float) -> void:
		var hs: Array = []; var fs: Array = []
		for sd in ["L", "R"]:
			hs.append(_skel_to_par(skel.get_bone_global_pose(bi["hand." + sd]).origin))
			fs.append(_skel_to_par(skel.get_bone_global_pose(bi["foot." + sd]).origin))
		var pel: Vector3 = _skel_to_par(skel.get_bone_global_pose(bi["pelvis"]).origin)
		lad = {"yaw": yaw, "pelvis": pel, "hand": hs, "foot": fs, "grip": [false, false], "foot_pitch": [0.0, 0.0], "lean": 0.0, "look": 0.0}
	## Перемещение одной точки опоры по дуге (отвод от лестницы), за время sec; key — "hand"/"foot", i — 0 левая, 1 правая
	func _lad_move(key: String, i: int, to: Vector3, sec: float, away: Vector3, lift := 0.0) -> void:
		var from: Vector3 = (lad[key] as Array)[i]
		if key == "hand": lad.grip[i] = false
		var mid := (from + to) * 0.5 + away + Vector3(0.0, lift, 0.0)
		var tw := create_tween()
		tw.tween_method(func(u: float) -> void:
			var e := u * u * (3.0 - 2.0 * u)
			var a := from.lerp(mid, e); var b := mid.lerp(to, e)
			(lad[key] as Array)[i] = a.lerp(b, e), 0.0, 1.0, sec)
		await tw.finished
		if key == "hand": lad.grip[i] = true
	func _lad_tween(key: String, to, sec: float) -> void:
		var from = lad[key]
		var tw2 := create_tween()
		tw2.tween_method(func(u: float) -> void:
			var e := u * u * (3.0 - 2.0 * u)
			lad[key] = lerp(from, to, e), 0.0, 1.0, sec)
		await tw2.finished
	## Плавный перенос таза (веса) к цели за sec, не дожидаясь окончания — идёт одновременно с перестановкой стопы
	func _lad_pel_to(to: Vector3, sec: float) -> void:
		var from: Vector3 = lad.pelvis
		var tw := create_tween()
		tw.tween_method(func(u: float) -> void:
			if lad.is_empty(): return
			lad.pelvis = from.lerp(to, 0.5 - 0.5 * cos(u * PI)), 0.0, 1.0, sec)
	## Точка хвата (запястье) на высоте y: ниже площадки — боковины лестницы, выше — стойки поручней над площадкой
	static func _lad_hand(L: Dictionary, i: int, y: float) -> Vector3:
		if y > float(L.rail_split): return Vector3(float(L.rail_hi[i]), y, float(L.rail_hi_z))
		return Vector3(float(L.rail[i]), y, float(L.rail_z))
	## Кисти отпускают поручни и опускаются вдоль тела
	func _lad_release() -> void:
		var pel: Vector3 = lad.pelvis
		var dx: float = 0.24
		var b: Basis = Basis(Vector3.UP, float(lad.yaw))
		_lad_move("hand", 0, pel + b * Vector3(dx, -0.16, 0.03), 0.5, b * Vector3(0.05, 0.0, -0.05))
		await _lad_move("hand", 1, pel + b * Vector3(-dx, -0.16, 0.03), 0.5, b * Vector3(-0.05, 0.0, -0.05))
		lad.grip = [false, false]
	## Таз при опоре на две стопы (подошвы sl, sr): над верхней — согнутая нога, нижняя почти выпрямлена; при опоре на землю — стоя
	static func _lad_pel_y(sl: float, sr: float) -> float:
		var lo := minf(sl, sr); var hi := maxf(sl, sr)
		return minf(lo + 0.9, hi + 0.62)
	## Подъём по вертикальной лестнице. L (оси родителя): rungs — [[y верха ступени, z середины], …] снизу вверх; ladder_x — ось
	## лестницы; foot_dx — полуразвод стоп; rail — [x левого, x правого] вертикальных поручней, rail_z, rail_y — [низ, верх] хвата;
	## top — [x, y, z] площадка; top_rail — [[x, y, z] левый, [x, y, z] правый] хват наверху; pel_z — таз на лестнице;
	## ground — высота земли. На площадке встаёт обеими ногами и только потом отпускает поручни.
	func ladder_up(L: Dictionary) -> void:
		climbing = false; walking = false
		_lad_from_pose(float(L.yaw))
		var rungs: Array = L.rungs; var cx: float = L.ladder_x; var dx: float = L.foot_dx
		var gy: float = L.ground; var pz: float = L.pel_z
		var away := Vector3(0, 0, 0.12)                                       # отвод от лестницы (лицом к −z: «назад» = +z)
		var ry0: float = L.rail_y[0]; var ry1: float = L.rail_y[1]
		lad.look = -0.12; await _lad_tween("lean", 0.12, 0.6)
		# 1) обе руки на поручни (сначала правая, затем левая), таз — к лестнице
		lad.pelvis = Vector3(cx, gy + 0.93, pz + 0.08)
		await _lad_move("hand", 1, _lad_hand(L, 1, clampf(gy + 1.5, ry0 + 0.05, ry1)), 0.55, away)
		await _lad_move("hand", 0, _lad_hand(L, 0, clampf(gy + 1.38, ry0 + 0.05, ry1)), 0.55, away)
		var foot_r := -1; var foot_l := -1                                    # номер ступени под стопой (−1 — земля)
		var sole := func(k: int) -> float: return gy if k < 0 else float(rungs[k][0])
		var fpos := func(i: int, k: int) -> Vector3:
			var x: float = cx + (-dx if i == 0 else dx)
			if k < 0: return Vector3(x, gy + LAD_ANKLE, pz + 0.05)
			return Vector3(x, float(rungs[k][0]) + LAD_ANKLE, float(rungs[k][1]) + LAD_TOE)
		var side := 1                                                         # начинает правая сторона
		while true:
			var hi_k := maxi(foot_r, foot_l)
			if hi_k >= rungs.size() - 1 and foot_r == foot_l: break
			var cur: int = foot_r if side == 1 else foot_l; var other: int = foot_l if side == 1 else foot_r
			var nk := hi_k + 1 if cur <= other else cur                       # стопа — на ступень выше верхней (через одну не шагает)
			if nk > rungs.size() - 1: nk = rungs.size() - 1
			if float(sole.call(nk)) - float(sole.call(other)) > 1.0: nk = maxi(other, 0)   # слишком высокий шаг — сначала на ту же ступень
			if nk == cur: side = 1 - side; continue
			# рука этой стороны — выше (хват не выше плеча + полруки), затем стопа; таз поднимается вместе с переносом веса
			var new_sl: float = sole.call(nk if side == 0 else foot_l); var new_sr: float = sole.call(nk if side == 1 else foot_r)
			var pel_y := _lad_pel_y(new_sl, new_sr)
			var hy := clampf(pel_y + 0.78, ry0 + 0.05, ry1 - 0.02)
			if (lad.hand[side] as Vector3).y < hy - 0.08:
				await _lad_move("hand", side, _lad_hand(L, side, hy), 0.5, away)
			_lad_pel_to(Vector3(cx, pel_y, pz), 0.8)
			lad.look = -0.25
			await _lad_move("foot", side, fpos.call(side, nk), 0.8, away * 1.2, 0.06)
			if side == 1: foot_r = nk
			else: foot_l = nk
			lad.look = -0.12
			await get_tree().create_timer(0.12, false).timeout                # вес перенесён — короткая пауза
			side = 1 - side
		# 2) наверху: руки на поручни у площадки, шаг правой, затем левой на площадку, таз над площадкой
		var tr: Array = L.top_rail; var top: Vector3 = L.top
		await _lad_move("hand", 1, tr[1], 0.55, away)
		await _lad_move("hand", 0, tr[0], 0.55, away)
		_lad_pel_to(Vector3(cx, top.y + 0.62, top.z + 0.25), 0.9)
		await _lad_move("foot", 1, Vector3(cx + dx, top.y + LAD_ANKLE, top.z + 0.05), 0.9, away, 0.1)
		_lad_pel_to(Vector3(cx, top.y + 0.93, top.z), 0.9)
		await _lad_move("foot", 0, Vector3(cx - dx, top.y + LAD_ANKLE, top.z - 0.02), 0.9, away, 0.1)
		lad.look = 0.0; await _lad_tween("lean", 0.0, 0.4)
		await get_tree().create_timer(0.3, false).timeout                     # стоит обеими ногами — отпускает поручни
		await _lad_release()
		lad = {}
		position.y = top.y
	## Спуск лицом к лестнице: отдельная последовательность — стопа нащупывает ступень ниже (медленнее, взгляд вниз), руки
	## перехватывают поручни ниже; внизу — обе ноги на земле, выпрямился, отпустил поручни.
	func ladder_down(L: Dictionary) -> void:
		climbing = false; walking = false
		_lad_from_pose(float(L.yaw))
		var rungs: Array = L.rungs; var cx: float = L.ladder_x; var dx: float = L.foot_dx
		var gy: float = L.ground; var pz: float = L.pel_z
		var tr: Array = L.top_rail; var top: Vector3 = L.top
		var away := Vector3(0, 0, 0.12)
		var ry0: float = L.rail_y[0]; var ry1: float = L.rail_y[1]
		lad.look = 0.3; await _lad_tween("lean", 0.1, 0.5)
		await _lad_move("hand", 0, tr[0], 0.55, away)
		await _lad_move("hand", 1, tr[1], 0.55, away)
		var n := rungs.size()
		var fpos := func(i: int, k: int) -> Vector3:
			var x: float = cx + (-dx if i == 0 else dx)
			if k < 0: return Vector3(x, gy + LAD_ANKLE, pz + 0.05)
			return Vector3(x, float(rungs[k][0]) + LAD_ANKLE, float(rungs[k][1]) + LAD_TOE)
		var sole := func(k: int) -> float: return gy if k < 0 else float(rungs[k][0])
		# 1) с площадки: правая стопа назад и вниз на верхнюю ступень, затем левая; таз уходит за край площадки
		_lad_pel_to(Vector3(cx, _lad_pel_y(float(rungs[n - 1][0]), top.y), pz - 0.05), 1.1)
		lad.look = 0.45
		await _lad_move("foot", 1, fpos.call(1, n - 1), 1.1, away * 1.3, 0.04)
		_lad_pel_to(Vector3(cx, _lad_pel_y(float(rungs[n - 1][0]), float(rungs[n - 1][0])), pz), 1.0)
		await _lad_move("foot", 0, fpos.call(0, n - 1), 1.0, away * 1.3, 0.04)
		var foot_r := n - 1; var foot_l := n - 1
		var side := 1
		while foot_r >= 0 or foot_l >= 0:
			var lo_k := mini(foot_r, foot_l)
			if lo_k < 0 and foot_r == foot_l: break
			var cur: int = foot_r if side == 1 else foot_l; var other: int = foot_l if side == 1 else foot_r
			var nk := lo_k - 1 if cur >= other else cur
			if nk < -1: nk = -1
			if float(sole.call(other)) - float(sole.call(nk)) > 1.0 and other >= 0: nk = other       # слишком низко — сначала на ту же ступень
			if nk == cur: side = 1 - side; continue
			var new_sl: float = sole.call(nk if side == 0 else foot_l); var new_sr: float = sole.call(nk if side == 1 else foot_r)
			var pel_y := _lad_pel_y(new_sl, new_sr) if (nk >= 0 or (side == 1 and foot_l >= 0) or (side == 0 and foot_r >= 0)) else gy + 0.93
			var hy := clampf(pel_y + 0.7, ry0 + 0.05, ry1 - 0.02)
			if (lad.hand[side] as Vector3).y > hy + 0.1 or (lad.hand[side] as Vector3).z < float(L.rail_z) - 0.05 and hy <= float(L.rail_split):
				await _lad_move("hand", side, _lad_hand(L, side, hy), 0.55, away)
			lad.look = 0.5
			_lad_pel_to(Vector3(cx, pel_y, pz), 1.0)
			await _lad_move("foot", side, fpos.call(side, nk), 1.0, away * 1.2, 0.05)   # стопа нащупывает ступень — медленнее, чем при подъёме
			await get_tree().create_timer(0.18, false).timeout
			if side == 1: foot_r = nk
			else: foot_l = nk
			lad.look = 0.3
			side = 1 - side
		# 2) внизу: обе ноги на земле — выпрямился, отпустил поручни (кисти вниз), отошёл
		_lad_pel_to(Vector3(cx, gy + 0.95, pz + 0.12), 0.7)
		lad.look = 0.0; await _lad_tween("lean", 0.0, 0.7)
		await get_tree().create_timer(0.3, false).timeout                     # выпрямился на земле — отпускает поручни
		await _lad_release()
		lad = {}
		position.y = gy

	## Подъём по лестнице в кабину: руки поочерёдно перехватывают поручни, ноги переступают по ступеням
	var climbing := false
	func climb(height: float, sec: float) -> void:
		climbing = true; walking = false; working = false
		var tw := create_tween()
		tw.tween_property(self, "position:y", position.y + height, sec)
		await tw.finished
		climbing = false
	func _pose_climb(dt: float) -> void:
		t += dt * 4.2
		for i in 2:
			var sd := "L" if i == 0 else "R"; var sgx := 1.0 if i == 0 else -1.0
			var ph := t + i * PI; var sn := sin(ph)
			_wr("upperarm." + sd, _e(-1.7 + 0.35 * sn, 0.0, sgx * -0.1))      # рука поднята к поручню, тянется вверх и подтягивает
			_wr("forearm." + sd, _e(-0.95 + 0.35 * sn))
			_wr("hand." + sd, _e(0.25 - 0.15 * sn))                              # кисть заведена за поручень
			_fingers_to(sd, 0.55 + 0.33 * clampf(sn * 3.0, -1.0, 1.0), dt)    # тянет — кулак сжат вокруг поручня; тянется к следующему — раскрыт
			_wr("thigh." + sd, _e(-0.4 - 0.45 * sn, sgx * 0.08, 0.0))            # колено поднимается на следующую ступень
			_wr("shin." + sd, _e(0.75 + 0.55 * sn))
			_wr("foot." + sd, _e(-0.2))
		_wr("pelvis", _e()); _wr("spine", _e(0.1)); _wr("chest", _e(0.08, 0.0, sin(t) * 0.04))
		_wr("neck", _e(-0.12)); _wr("head", _e(-0.2))                          # смотрит вверх на ступени
		var pi2: int = bi["pelvis"]
		skel.set_bone_pose_position(pi2, skel.get_bone_rest(pi2).origin)
		_blend_pose(dt, "climb")
		if head_node != null: head_node.transform = skel.get_bone_global_pose(head_idx) * head_off
		_face_anim(dt)
	## Сгиб пальцев кисти: 0 — расслаблены (поза покоя), 1 — сжаты в кулак или охватывают поручень. Большой палец противопоставляется.
	func _fingers(sd: String, curl: float, idx := -1.0) -> void:
		var sg := 1.0 if sd == "L" else -1.0
		var i := 0
		for nm in ["index", "middle", "ring", "pinky"]:
			var k := 1.0 + 0.1 * i; i += 1               # мизинец сгибается чуть сильнее указательного
			var c := idx if (nm == "index" and idx >= 0.0) else curl   # указательный — отдельно (жест «указать»)
			_wr("%s1.%s" % [nm, sd], _e(0.0, 0.0, -sg * c * 0.85 * k))
			_wr("%s2.%s" % [nm, sd], _e(0.0, 0.0, -sg * c * 1.05 * k))
			_wr("%s3.%s" % [nm, sd], _e(0.0, 0.0, -sg * c * 0.6 * k))
		# большой палец в модели уже прижат к кисти (tools/blender/body.py, THUMB_DIR); при сжатии ложится поверх согнутых пальцев.
		# Поворот основания мал (≤0,3 рад), чтобы корень пальца не выходил из ладони
		_wr("thumb1." + sd, _e(0.30 * curl, 0.0, -sg * curl * 0.18)); _wr("thumb2." + sd, _e(0.10 + 0.35 * curl)); _wr("thumb3." + sd, _e(0.08 + 0.35 * curl))
	## Плавный сгиб пальцев: цель задаёт поза, фактическое значение догоняет её за ~0,15 с (без рывков)
	var fcurl := {"L": 0.3, "R": 0.3}
	func _fingers_to(sd: String, goal: float, dt: float) -> void:
		fcurl[sd] = lerpf(float(fcurl[sd]), goal, minf(1.0, dt * 7.0))
		_fingers(sd, float(fcurl[sd]))
	## Кисти не входят в бёдра и таз: полуширина одетого тела по высоте (обмер тел из tools/blender/body.py, наибольшая из четырёх)
	const BODY_HW := [[0.45, 0.13], [0.5, 0.145], [0.6, 0.165], [0.7, 0.181], [0.8, 0.194], [0.85, 0.195], [0.9, 0.212], [0.95, 0.217], [1.0, 0.217], [1.05, 0.202], [1.1, 0.182], [1.15, 0.162], [1.25, 0.157]]
	static func _body_hw(y: float) -> float:
		if y <= BODY_HW[0][0]: return BODY_HW[0][1]
		for i in range(1, BODY_HW.size()):
			if y <= BODY_HW[i][0]:
				var a: Array = BODY_HW[i - 1]; var b: Array = BODY_HW[i]
				return lerpf(a[1], b[1], (y - a[0]) / (b[0] - a[0]))
		return BODY_HW[-1][1]
	var arm_clear := {"L": 0.0, "R": 0.0}
	## Насколько (м) кисть и пальцы заходят внутрь бока; точки: запястье, костяшки, кончик среднего пальца, большой палец
	func _hand_depth(sd: String) -> float:
		var sg := 1.0 if sd == "L" else -1.0; var worst := 0.0
		for bn in ["hand.", "middle1.", "middle3.", "thumb3."]:
			var tr := skel.get_bone_global_pose(bi[bn + sd])
			var pnt: Vector3 = tr.origin + tr.basis.y * (0.022 if bn != "hand." else 0.0)
			if pnt.y > 1.3 or absf(pnt.z) > 0.17: continue          # выше пояса или впереди/позади корпуса — не мешает
			var need := _body_hw(pnt.y) + 0.026                        # полутолщина кисти в перчатке/с пальцами
			worst = maxf(worst, need - sg * pnt.x)
		return worst
	## Руки вниз вдоль тела: подобрать минимальное отведение плеча, при котором кисть проходит снаружи бедра
	func _arm_side(sd: String, x: float, z_out: float, fore: float, dt: float) -> void:
		var sg := 1.0 if sd == "L" else -1.0
		_wr("upperarm." + sd, _e(x, 0.0, sg * (z_out + float(arm_clear[sd]))))
		_wr("forearm." + sd, _e(fore))
		var d := _hand_depth(sd)
		var add := 0.0
		if d > 0.0: add = d / 0.62 + 0.01                              # плечо → кисть ≈ 0,62 м
		elif d < -0.03: add = -minf(float(arm_clear[sd]), 0.01)        # кисть далеко от бока — постепенно возвращаем руку
		if add != 0.0:
			arm_clear[sd] = clampf(float(arm_clear[sd]) + add, 0.0, 0.35)
			_wr("upperarm." + sd, _e(x, 0.0, sg * (z_out + float(arm_clear[sd]))))
	## Двухзвенная обратная кинематика (плечо–предплечье, бедро–голень): сустав b1 ведёт конец цепи b3 в точку target
	## (координаты скелета), колено/локоть смотрит в сторону pole. Возвращает итоговый поворот звена b2 (для кисти/стопы).
	func _arc(a: Vector3, b: Vector3) -> Basis:
		if a.cross(b).length() < 1e-5: return Basis.IDENTITY
		return Basis(Quaternion(a.normalized(), b.normalized()))
	func _delta(i: int) -> Basis:
		if i < 0: return Basis.IDENTITY
		return skel.get_bone_global_pose(i).basis.orthonormalized() * skel.get_bone_global_rest(i).basis.orthonormalized().inverse()
	func _ik2(b1: String, b2: String, b3: String, target: Vector3, pole: Vector3) -> Basis:
		var i1: int = bi[b1]; var i2: int = bi[b2]; var i3: int = bi[b3]
		var r1 := skel.get_bone_global_rest(i1).origin; var r2 := skel.get_bone_global_rest(i2).origin; var r3 := skel.get_bone_global_rest(i3).origin
		var L1 := r1.distance_to(r2); var L2 := r2.distance_to(r3)
		var pd := _delta(skel.get_bone_parent(i1))
		var S := skel.get_bone_global_pose(i1).origin
		var dv := target - S; var dist := clampf(dv.length(), 0.05, L1 + L2 - 0.003); var dir := dv.normalized()
		var a := (L1 * L1 - L2 * L2 + dist * dist) / (2.0 * dist); var h := sqrt(maxf(0.0, L1 * L1 - a * a))
		var pp := pole - dir * pole.dot(dir)
		pp = pp.normalized() if pp.length() > 1e-4 else Vector3.UP
		var E := S + dir * a + pp * h; var T := S + dir * dist
		var D1 := _arc(r2 - r1, E - S); var D2 := _arc(r3 - r2, T - E)
		_wr(b1, pd.inverse() * D1); _wr(b2, D1.inverse() * D2)
		return D2
	## Посадка за руль: seat — цели в координатах машины-родителя (таз, руль, пол, педали); всё считается по габаритам деталей модели
	var seat := {}
	var name_label: Label3D = null
	var _seat_placed := false
	## Система координат посадки: машина-родитель (за рулём) или стул (за столом: «frame» — положение и курс стула)
	func _frame() -> Transform3D:
		return get_parent().global_transform * (seat.get("frame", Transform3D.IDENTITY) as Transform3D)
	func _veh_to_skel(p: Vector3) -> Vector3:
		return skel.global_transform.affine_inverse() * (_frame() * p)
	func _pose_sit(dt: float) -> void:
		t += dt
		if seat.has("freeze_t"): t = float(seat.freeze_t)      # отладка: застывший момент цикла для снимка
		var bus: bool = seat.get("bus", false); var tbl: bool = seat.get("table", false)
		if tbl and seat.get("work", "") == "desk": _wr("pelvis", _e()); _wr("spine", _e(0.02)); _wr("chest", _e(0.03, 0.0, 0.0))   # за пультом — ровная посадка
		elif tbl: _wr("pelvis", _e()); _wr("spine", _e(0.10)); _wr("chest", _e(0.08 + 0.03 * maxf(0.0, sin(t * 1.3)), 0.0, 0.0))   # за столом — наклон к тарелке
		elif seat.has("lean"): _wr("pelvis", _e()); _wr("spine", _e(float(seat.lean.x) * 0.5, float(seat.lean.y) * 0.5, float(seat.lean.z) * 0.5)); _wr("chest", _e(float(seat.lean.x) * 0.5, float(seat.lean.y) * 0.5, float(seat.lean.z) * 0.5))   # наклон к разъёму, к сиденью стажёра
		else: _wr("pelvis", _e()); _wr("spine", _e(-0.10 if bus else -0.24)); _wr("chest", _e(-0.06 if bus else -0.12, 0.0, sin(t * 0.7) * 0.01))   # спина на откинутой спинке (≈25° в легковой)
		var pi4: int = bi["pelvis"]
		skel.set_bone_pose_position(pi4, skel.get_bone_rest(pi4).origin)
		if name_label != null: name_label.visible = false      # в кабине табличка с именем не нужна
		if not _seat_placed:      # таз — точно над подушкой кресла (смещение считается один раз, дальше фигура едет вместе с машиной)
			var pel: Vector3 = skel.global_transform * skel.get_bone_global_rest(pi4).origin
			global_position += _frame() * (seat.hip as Vector3) - pel
			_seat_placed = true
			if tbl and _sit_from != Vector3.INF and _sit_from.distance_to(global_position) < 2.0: _start_transition(_sit_from)   # за стол садится плавно, а не переносится
			_sit_from = Vector3.INF
		var wc: Vector3 = seat.get("wheel", Vector3.ZERO); var wu: Vector3 = seat.get("wheel_up", Vector3.UP); var wr: float = seat.get("wheel_r", 0.2)
		for i in 2:
			var sd := "L" if i == 0 else "R"; var sg := 1.0 if i == 0 else -1.0
			# ноги: стопы на полу у педалей, колени вперёд-вверх, чуть разведены
			var hipj: Vector3 = skel.get_bone_global_pose(bi["thigh." + sd]).origin
			var hv: Vector3 = skel.global_transform * hipj
			var foot_v: Vector3 = _frame().affine_inverse() * hv
			var fem_s: bool = tbl and bool(person.get("female", false))          # за столом женщины сидят, сведя колени и стопы
			foot_v = Vector3(foot_v.x * 0.55 + sg * 0.015 if fem_s else foot_v.x + sg * 0.04, float(seat.floor) + 0.085, float(seat.pedal_z) - (0.03 if fem_s else 0.0))
			var narrow: bool = seat.has("feet_x")                               # тесное место (сиденье стажёра у пульта): ступни и колени сведены
			if narrow: foot_v.x = float(seat.feet_x[i])
			var Dsh := _ik2("thigh." + sd, "shin." + sd, "foot." + sd, _veh_to_skel(foot_v), Vector3(sg * (0.02 if fem_s or narrow else 0.15), 0.6, 1.0))
			_wr("foot." + sd, Dsh.inverse() * _e(-0.15))                        # стопа на полу, носок чуть приподнят к педали
			if tbl:
				_table_arm(sd, sg, dt); continue
			if seat.has("hand_tg") and (seat.hand_tg as Array)[i] != null:   # рука занята делом (сумка, кабель, ноутбук): кисть в заданной точке
				var Dh := _ik2("upperarm." + sd, "forearm." + sd, "hand." + sd, _veh_to_skel((seat.hand_tg as Array)[i]), Vector3(sg * 0.8, -1.0, -0.3))
				var hr2 = (seat.get("hand_rot", [null, null]) as Array)[i]
				if hr2 != null: _wr("hand." + sd, _e(hr2.x, hr2.y * sg, hr2.z * sg))
				_fingers_to(sd, float((seat.get("hand_curl", [0.4, 0.4]) as Array)[i]), dt)
				continue
			if seat.get("rest", false):   # машина стоит (линия готовности, двигатель на холостых): руки лежат на бёдрах, ладонями вниз
				var hipR: Vector3 = seat.hip
				var knee := hipR + Vector3(sg * 0.13, 0.13, 0.3)
				var Dr := _ik2("upperarm." + sd, "forearm." + sd, "hand." + sd, _veh_to_skel(knee), Vector3(sg * 0.8, -1.0, -0.4))
				_wr("hand." + sd, _e(0.35, -sg * 1.5, 0.0)); _fingers_to(sd, 0.25, dt)
				continue
			if seat.has("laptop"):   # ноутбук на коленях (съём VHMS): пальцы на клавиатуре, печатают; запястья над передним краем
				var lp: Vector3 = seat.laptop
				var key := lp + Vector3(sg * (0.075 + 0.01 * sin(t * 0.8 + sg)), 0.028 + 0.008 * absf(sin(t * (7.0 + sg * 1.3))), -0.055)
				var Dl := _ik2("upperarm." + sd, "forearm." + sd, "hand." + sd, _veh_to_skel(key), Vector3(sg * 0.9, -1.0, -0.2))
				_wr("hand." + sd, _e(0.22, -sg * 1.45, 0.0)); _fingers_to(sd, 0.42, dt)   # кисть пальцами вперёд, ладонью вниз, пальцы согнуты над клавишами
				continue
			# руки на ободе руля «на 10 и 2 часа»; запястье чуть ближе к водителю, чем точка хвата
			var grip: Vector3 = wc + wu * (wr * 0.5) + Vector3(sg * wr * 0.866, 0, 0)
			var wrist: Vector3 = grip + Vector3(0, -0.02, -0.06)
			var Dfa := _ik2("upperarm." + sd, "forearm." + sd, "hand." + sd, _veh_to_skel(wrist), Vector3(sg * 0.8, -1.0, -0.3))
			_wr("hand." + sd, Dfa.inverse() * Dfa * _e(0.0, 0.0, -sg * 0.25)) # кисть по оси предплечья, ладонь повёрнута к ободу
			_fingers_to(sd, 0.85, dt)                                            # обхват обода
		if seat.has("look"): _wr("neck", _e(float(seat.look.x) * 0.4, float(seat.look.y) * 0.4, 0.0)); _wr("head", _e(float(seat.look.x) * 0.6, float(seat.look.y) * 0.6, 0.0))   # взгляд на руки (разъём, сумка)
		elif seat.has("laptop"): _wr("neck", _e(0.22)); _wr("head", _e(0.32, sin(t * 0.3) * 0.05, 0.0))   # взгляд на экран ноутбука
		elif tbl and seat.get("work", "") == "desk":   # взгляд переходит между мониторами: схема карьера — таблица — показатели
			var look: float = [-0.32, 0.0, 0.3][int(fmod(t / 6.0, 3.0))]
			_wr("neck", _e(-0.04)); _wr("head", _e(-0.05, lerpf(0.0, look, 0.9), 0.0))
		elif tbl: _wr("neck", _e(0.05)); _wr("head", _e(0.12 - 0.1 * maxf(0.0, sin(t * 1.3)), 0.0, 0.0))
		else: _wr("neck", _e(0.12 if bus else 0.22)); _wr("head", _e(0.06 if bus else 0.12, sin(t * 0.25) * 0.12, 0.0))   # голова прямо, взгляд на дорогу   # смотрит на дорогу, изредка по сторонам
		_blend_pose(dt, "sit"); _tr_feet(); _breath(dt)
		if head_node != null: head_node.transform = skel.get_bone_global_pose(head_idx) * head_off
		_face_anim(dt)
	## Обед за столом, цикл 26 с: три ложки супа (зачерпнуть → ко рту → прожевать), откусить хлеб левой рукой,
	## отпить чай из стакана (голова чуть назад), поставить стакан. Точка рта — по текущему положению головы.
	var _eat_phase := ""
	func _mouth_skel() -> Vector3:
		var hb := skel.get_bone_global_pose(bi["head"])
		return hb.origin + _delta(bi["head"]) * Vector3(0.0, 0.035, 0.115)       # смещение рта от основания головы — в осях модели, с поворотом головы
	## Работа за пультом (диспетчер), цикл 40 с: левая рука набирает на клавиатуре, правая — мышь;
	## 27–35 с — радиопереговоры: левая рука подносит тангенту рации ко рту, губы двигаются
	var _radio_node: Node3D = null
	func _desk_arm(sd: String, sg: float, dt: float) -> void:
		var ty: float = seat.table_y; var pz: float = seat.plate_z
		var T := fmod(t, 40.0)
		if sd == "R":
			var mx := 0.30 + 0.025 * sin(t * 0.9) + 0.01 * sin(t * 3.1); var mz := pz - 0.02 + 0.02 * sin(t * 0.7)
			var D2 := _ik2("upperarm.R", "forearm.R", "hand.R", _veh_to_skel(Vector3(-mx, ty + 0.045, mz)), Vector3(-1.0, -0.3, -0.2))
			_wr("hand.R", _e(-0.1, 0.0, 0.3)); _fingers_to("R", 0.35 + 0.1 * maxf(0.0, sin(t * 2.3)), dt)
		else:
			var key := _veh_to_skel(Vector3(0.10 + 0.04 * sin(t * 1.7), ty + 0.035 + 0.012 * absf(sin(t * 11.0)), pz - 0.02))
			var w := key
			var radio := T >= 27.0 and T < 35.0
			if radio:
				var u := (T - 27.0) / 8.0
				var lift := smoothstep(0.0, 0.15, u) * (1.0 - smoothstep(0.85, 1.0, u))
				w = key.lerp(_mouth_skel() + Vector3(0.05, -0.07, 0.08), lift)
				mouth_open = 0.22 * absf(sin(t * 9.0)) * lift
			_radio(radio)
			var D := _ik2("upperarm.L", "forearm.L", "hand.L", w, Vector3(1.0, -0.3, -0.2))
			_wr("hand.L", _e(-0.1, 0.0, -0.3) if not radio else _e(0.2, 0.0, -1.1)); _fingers_to("L", 0.3 if not radio else 0.8, dt)
	func _radio(on: bool) -> void:
		if _radio_node == null and on:
			var ba := BoneAttachment3D.new(); ba.bone_name = "hand.L"; skel.add_child(ba)
			var inv := skel.get_bone_global_rest(bi["hand.L"]).basis.orthonormalized().inverse()
			var m := StandardMaterial3D.new(); m.albedo_color = Color(0.06, 0.06, 0.07); m.roughness = 0.5
			var root := Node3D.new(); ba.add_child(root); root.transform = Transform3D(inv, inv * Vector3(-0.02, -0.08, 0.0))
			var b := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = Vector3(0.03, 0.09, 0.055); bm.material = m; b.mesh = bm; root.add_child(b)
			_radio_node = ba
		if _radio_node != null: _radio_node.visible = on
	func _table_arm(sd: String, sg: float, dt: float) -> void:
		if seat.get("work", "") == "desk": _desk_arm(sd, sg, dt); return
		var ty: float = seat.table_y; var pz: float = seat.plate_z
		var T := fmod(t, 26.0)
		var mouth := _mouth_skel()
		if sd == "R":
			# правая рука: ложка; суп 0–15 с (три захода по 5 с), дальше ложка лежит у тарелки
			var w: Vector3
			var up := 0.0
			if T < 15.0:
				var ph := fmod(T, 5.0) / 5.0
				up = smoothstep(0.18, 0.38, ph) * (1.0 - smoothstep(0.52, 0.72, ph))
				var bowl := _veh_to_skel(Vector3(-0.10, ty + 0.12 + 0.015 * sin(ph * TAU * 2.0) * (1.0 - up), pz - 0.05))
				w = bowl.lerp(mouth + Vector3(-0.03, -0.09, 0.05), up)
				mouth_open = 0.35 * smoothstep(0.28, 0.4, ph) * (1.0 - smoothstep(0.45, 0.55, ph))
				if ph > 0.5 and ph < 0.52: chew_t = 1.8
			else:
				w = _veh_to_skel(Vector3(-0.17, ty + 0.06, pz - 0.02)); mouth_open = 0.0 if T < 22.0 else mouth_open
			var D2 := _ik2("upperarm.R", "forearm.R", "hand.R", w, Vector3(-1.0, -0.25, -0.2))
			_wr("hand.R", _e(-0.15 - 0.55 * up, 0.0, 0.5)); _fingers_to("R", 0.7, dt); _spoon(true)
		else:
			# левая рука: держит хлеб у тарелки; 15–18 с откусывает; 19–25 с пьёт чай
			var w2: Vector3; var wrot := _e(0.3, 0.0, -0.6); var grip := 0.55
			var rest := _veh_to_skel(Vector3(0.19, ty + 0.06, pz + 0.0))
			var glass := _veh_to_skel(Vector3(0.20, ty + 0.10, pz + 0.08))
			_hold_left("")
			if T >= 15.0 and T < 18.0:
				var b := sin(clampf((T - 15.0) / 3.0, 0.0, 1.0) * PI)
				w2 = rest.lerp(mouth + Vector3(0.03, -0.08, 0.06), smoothstep(0.0, 0.7, b)); _hold_left("bread")
				mouth_open = 0.3 * smoothstep(0.85, 1.0, b)
				if T > 16.4 and T < 16.6: chew_t = 2.4
			elif T >= 19.0 and T < 25.0:
				var u := (T - 19.0) / 6.0
				var reach := smoothstep(0.0, 0.15, u) * (1.0 - smoothstep(0.85, 1.0, u))      # дотянуться до стакана и вернуть
				var lift := smoothstep(0.2, 0.4, u) * (1.0 - smoothstep(0.65, 0.85, u))       # поднести ко рту
				w2 = rest.lerp(glass, reach).lerp(mouth + Vector3(0.0, -0.10, 0.07), lift)
				wrot = _e(0.1 - 0.5 * lift, 0.0, -1.2); grip = 0.45
				if reach > 0.5: _hold_left("glass")
				mouth_open = 0.15 * lift
			else:
				w2 = rest; _hold_left("bread")
			var D := _ik2("upperarm.L", "forearm.L", "hand.L", w2, Vector3(1.0, -0.25, -0.2))
			_wr("hand.L", wrot); _fingers_to("L", grip, dt)
	## Предмет в левой руке: «bread» — кусок хлеба, «glass» — стакан чая в подстаканнике (со стола он в это время «поднят»)
	var _left_items := {}
	func _hold_left(kind: String) -> void:
		if _left_items.is_empty():
			var ba := BoneAttachment3D.new(); ba.bone_name = "hand.L"; skel.add_child(ba)
			var inv := skel.get_bone_global_rest(bi["hand.L"]).basis.orthonormalized().inverse()
			var root := Node3D.new(); ba.add_child(root); root.transform = Transform3D(inv, inv * Vector3(-0.02, -0.075, 0.0))
			var mb := StandardMaterial3D.new(); mb.albedo_color = Color(0.82, 0.62, 0.36); mb.roughness = 0.9
			var br := MeshInstance3D.new(); var bb := BoxMesh.new(); bb.size = Vector3(0.012, 0.08, 0.07); bb.material = mb; br.mesh = bb; root.add_child(br)
			var mg := StandardMaterial3D.new(); mg.albedo_color = Color(0.55, 0.3, 0.08); mg.roughness = 0.1
			var mh := StandardMaterial3D.new(); mh.albedo_color = Color(0.7, 0.7, 0.72); mh.metallic = 0.8; mh.roughness = 0.3
			var gl := Node3D.new(); root.add_child(gl); gl.position = Vector3(-0.035, 0.0, 0.02)
			var g1 := MeshInstance3D.new(); var c1 := CylinderMesh.new(); c1.top_radius = 0.035; c1.bottom_radius = 0.03; c1.height = 0.1; c1.material = mg; g1.mesh = c1; gl.add_child(g1)
			var g2 := MeshInstance3D.new(); var c2 := CylinderMesh.new(); c2.top_radius = 0.04; c2.bottom_radius = 0.034; c2.height = 0.07; c2.material = mh; g2.mesh = c2; g2.position.y = -0.015; gl.add_child(g2)
			_left_items = {"bread": br, "glass": gl}
		_left_items.bread.visible = kind == "bread"; _left_items.glass.visible = kind == "glass"
		var tg = seat.get("glass_node")
		if tg != null and is_instance_valid(tg): tg.visible = kind != "glass"
	var spoon_node: Node3D = null
	func _spoon(on: bool) -> void:
		if spoon_node == null and on:
			var ba := BoneAttachment3D.new(); ba.bone_name = "hand.R"; skel.add_child(ba)
			var inv := skel.get_bone_global_rest(bi["hand.R"]).basis.orthonormalized().inverse()
			var m := StandardMaterial3D.new(); m.albedo_color = Color(0.8, 0.8, 0.82); m.metallic = 0.9; m.roughness = 0.25
			var root := Node3D.new(); ba.add_child(root); root.transform = Transform3D(inv, inv * Vector3(0.012, -0.07, 0.0))
			var h := MeshInstance3D.new(); var hb := BoxMesh.new(); hb.size = Vector3(0.006, 0.012, 0.15); hb.material = m; h.mesh = hb; h.position = Vector3(0, 0, 0.02); root.add_child(h)
			var b := MeshInstance3D.new(); var sp := SphereMesh.new(); sp.radius = 0.022; sp.height = 0.014; sp.material = m; b.mesh = sp; b.position = Vector3(0, 0, 0.105); b.scale = Vector3(1.0, 1.0, 1.4); root.add_child(b)
			spoon_node = ba
		if spoon_node != null: spoon_node.visible = on
	## Посадить за стол: стул в точке chair (мировые координаты, высота сиденья), лицом по курсу yaw; стол — table_y над полом
	func sit_table(chair: Vector3, yaw: float, floor_y: float, table_y: float) -> void:
		_sit_from = global_position if is_inside_tree() else Vector3.INF            # где стоял — отсюда начинается посадка
		seat = {"table": true, "frame": Transform3D(Basis(Vector3.UP, yaw), chair), "hip": Vector3(0, 0.07, -0.02), "floor": floor_y - chair.y,
			"pedal_z": 0.42, "table_y": table_y - chair.y, "plate_z": 0.5}
		_seat_placed = false; _turning = false
		global_position = chair; rotation.y = yaw      # сразу у стула (иначе вдали от камеры анимация не считается и посадка не происходит)
	## Отладочная поза (--lineuppose=elegant): спокойная стойка с опорой на одну ногу, рука на поясе
	var pose_test := ""
	func _pose_elegant(dt: float) -> void:
		t += dt * 1.2
		var br := sin(t) * 0.008
		_wr("pelvis", _e(0.0, 0.10, 0.04)); _wr("spine", _e(0.02, -0.04, -0.03)); _wr("chest", _e(br, -0.10, -0.04))
		_wr("thigh.L", _e(0.03, 0.02, -0.03)); _wr("shin.L", _e(0.02)); _wr("foot.L", _e(-0.03, 0.10, 0.0))
		_wr("thigh.R", _e(-0.20, -0.22, -0.06)); _wr("shin.R", _e(0.32)); _wr("foot.R", _e(-0.10, -0.15, 0.0))
		_wr("upperarm.L", _e(0.2, 0.0, 0.72)); _wr("forearm.L", _e(-0.15, 0.0, -1.42)); _wr("hand.L", _e(0.0, 0.0, 0.3)); _fingers("L", 0.25)   # кисть лежит на боку бедра, не входя в тело
		_wr("hand.R", _e(-0.04, 0.0, -0.06)); _arm_side("R", 0.06, 0.10, -0.28, dt); _fingers("R", 0.2)
		_wr("neck", _e(0.0, 0.10, 0.03)); _wr("head", _e(-0.03, 0.14, 0.05))
		var pi3: int = bi["pelvis"]
		skel.set_bone_pose_position(pi3, skel.get_bone_rest(pi3).origin)
		if head_node != null: head_node.transform = skel.get_bone_global_pose(head_idx) * head_off
		_face_anim(dt)
	## Отладочный прыжок (--lineuppose=jump): присед с отведением рук назад → толчок с махом рук вверх и подъёмом на носки →
	## полёт → касание носками → амортизация в коленях → стойка; цикл 1,6 с. Углы сгибов — относительно родительской кости
	## (поворот в _wr накапливается по цепочке): голень от вертикали = бедро + колено, стопа держится ровно на опоре.
	## Пока стопы на земле, таз опускается и уходит назад ровно на величину сгиба ног (длины бедра, голени, стопы — по скелету);
	## в полёте корень фигуры летит по параболе (g = 9,81 м/с², 0,45 с — прыжок на 25 см).
	var _jt := 0.0
	var _jbase := INF
	# [время, бедро (− вперёд), колено (+ сгиб), носок (+ вниз), спина (+ наклон), плечо (+ назад, − вверх), локоть (− сгиб)]
	const JUMP_K := [[0.00, 0.00, 0.04, 0.00, 0.02, 0.00, -0.10], [0.30, -0.95, 1.45, 0.00, 0.50, 0.75, -0.15],
		[0.48, 0.05, 0.03, 0.50, 0.05, -1.70, -0.25], [0.70, -0.35, 0.55, 0.30, 0.05, -1.55, -0.30],
		[0.93, -0.10, 0.15, 0.45, 0.05, -0.90, -0.35], [1.08, -0.75, 1.15, 0.00, 0.35, -0.35, -0.50],
		[1.40, 0.00, 0.04, 0.00, 0.02, 0.00, -0.10], [1.60, 0.00, 0.04, 0.00, 0.02, 0.00, -0.10]]
	func _jump_key(u: float) -> Array:
		var a: Array = JUMP_K[0]; var b: Array = JUMP_K[1]
		for i in range(JUMP_K.size() - 1):
			if u >= float(JUMP_K[i][0]) and u <= float(JUMP_K[i + 1][0]): a = JUMP_K[i]; b = JUMP_K[i + 1]; break
		var f := (u - float(a[0])) / maxf(0.001, float(b[0]) - float(a[0])); f = f * f * (3.0 - 2.0 * f)
		var r := []
		for j in range(1, 7): r.append(lerpf(float(a[j]), float(b[j]), f))
		return r
	## смещение таза при опоре на стопы: x — по высоте (сгиб ног вниз, подъём на носки вверх), y — назад
	func _jump_pelvis(q: Array) -> Vector2:
		var Lt: float = skel.get_bone_rest(bi["shin.L"]).origin.length(); var Ls: float = skel.get_bone_rest(bi["foot.L"]).origin.length()
		var Lf: float = skel.get_bone_rest(bi["toe.L"]).origin.length()
		var th: float = q[0]; var sa: float = float(q[0]) + float(q[1])        # бедро и голень от вертикали
		return Vector2(-((Lt + Ls) - (Lt * cos(th) + Ls * cos(sa))) + Lf * sin(maxf(0.0, float(q[2]))), Lt * sin(-th) - Ls * sin(sa))
	func _pose_jump(dt: float) -> void:
		_jt = fmod(_jt + dt, 1.6)
		if has_meta("jump_t"): _jt = float(get_meta("jump_t"))           # отладка: фаза прыжка заморожена (--jumpt=0.3 — присед)
		if _jbase == INF: _jbase = on_ground(position).y                  # на покрытии площадки, а не на рельефе под ним
		var u := _jt
		var q := _jump_key(u)
		var th: float = q[0]; var kn: float = q[1]; var pf: float = q[2]; var sp: float = q[3]; var ua: float = q[4]; var fa: float = q[5]
		for sd in ["L", "R"]:
			_wr("thigh." + sd, _e(th)); _wr("shin." + sd, _e(kn)); _wr("foot." + sd, _e(-(th + kn) + pf))
			var sg := 1.0 if sd == "L" else -1.0
			_wr("upperarm." + sd, _e(ua, 0.0, sg * 0.12)); _wr("forearm." + sd, _e(fa)); _wr("hand." + sd, _e(fa * 0.3))
			# ключицы в скелете нет — при подъёме руки выше плеча плечевой сустав приподнимается (как лопатка у человека),
			# иначе весь изгиб ложится на один сустав и рукав с плечом раздуваются шаром
			var ui: int = bi["upperarm." + sd]
			skel.set_bone_pose_position(ui, skel.get_bone_rest(ui).origin + Vector3(0.0, clampf((-ua - 0.9) / 0.8, 0.0, 1.0) * 0.026, 0.0))
			_fingers_to(sd, 0.35, dt)
		_wr("pelvis", _e()); _wr("spine", _e(sp * 0.5)); _wr("chest", _e(sp * 0.5)); _wr("neck", _e(-sp * 0.3)); _wr("head", _e(-sp * 0.3))
		var air := u > 0.48 and u < 0.93
		var off := _jump_pelvis(q)
		if air: off = _jump_pelvis(_jump_key(0.48)).lerp(_jump_pelvis(_jump_key(0.93)), (u - 0.48) / 0.45)   # в полёте ноги свободны
		var pi_: int = bi["pelvis"]
		skel.set_bone_pose_position(pi_, skel.get_bone_rest(pi_).origin + Vector3(0.0, off.x, -off.y))
		var tf := u - 0.48; var T_f := 0.45; var v0 := 9.81 * T_f * 0.5
		position.y = _jbase + (v0 * tf - 0.5 * 9.81 * tf * tf if air else 0.0)
		if head_node != null: head_node.transform = skel.get_bone_global_pose(head_idx) * head_off
		_dyn(dt)
		_face_anim(dt)
	var _rt := 0.0
	## Отладочный бег на месте (--lineuppose=run) для съёмки: цикл 1,5 Гц (шаг ≈ 3 в секунду), ноги в противофазе,
	## колено сгибается на заносе, руки согнуты и качаются против ног, корпус наклонён вперёд, таз подпрыгивает на опоре
	func _pose_run(dt: float) -> void:
		_rt = fmod(_rt + dt * TAU * 1.5, TAU)
		var p := _rt
		for i in 2:
			var sd := "L" if i == 0 else "R"; var sgx := 1.0 if i == 0 else -1.0
			var ph := p + i * PI
			var sp_ := sin(ph)
			var kn := 0.12 + 1.9 * maxf(0.0, -sin(ph + 0.9))
			_wr("thigh." + sd, _e(sp_ * 0.7 + 0.05, sgx * 0.04, 0.0))
			_wr("shin." + sd, _e(kn))
			_wr("foot." + sd, _e(sp_ * 0.35 - kn * 0.4))
			_arm_side(sd, -sp_ * 0.85, 0.05, -1.25, dt)
			_fingers_to(sd, 0.45, dt)
		var pi_: int = bi["pelvis"]
		_wr("pelvis", _e())
		skel.set_bone_pose_position(pi_, skel.get_bone_rest(pi_).origin + Vector3(0.0, absf(sin(p)) * 0.03, 0.0))
		_wr("spine", _e(0.16)); _wr("chest", _e(0.08, -sin(p) * 0.05, 0.0)); _wr("neck", _e(-0.08)); _wr("head", _e(-0.05))
		if head_node != null: head_node.transform = skel.get_bone_global_pose(head_idx) * head_off
		_dyn(dt)
		_face_anim(dt)
	func _process_skel(dt: float) -> void:
		_transition(dt)
		if not seat.is_empty():
			_was_seated = bool(seat.get("table", false)); _last_seat_pos = global_position
			_pose_sit(dt); _dyn(dt); return
		if _was_seated:                                                    # встал из-за стола: тело плавно поднимается с сиденья
			_was_seated = false
			if _last_seat_pos.distance_to(global_position) < 2.0: _start_transition(_last_seat_pos)
		if not lad.is_empty(): _pose_ladder(dt); return
		if climbing or pose_test == "climb": _pose_climb(dt); return
		if pose_test == "elegant": _pose_elegant(dt); return
		if pose_test == "jump": _pose_jump(dt); return
		if pose_test == "run": _pose_run(dt); return
		if pose_test == "work": working = true                      # отладочные позы для снимков (--lineuppose=work|carry|talk)
		elif pose_test == "carry" and carry == null:
			var bx := BoxMesh.new(); bx.size = Vector3(0.40, 0.30, 0.34); var bm := StandardMaterial3D.new(); bm.albedo_color = Color(0.7, 0.55, 0.35); bx.material = bm; hold(bx)
		elif pose_test == "talk" or pose_test.begins_with("gest:"): Staff.talk_until[G.staff.short(person)] = Staff.now_ms() + 2000
		var g := gait; var k := minf(1.0, dt * 4.0)
		var talking := int(Staff.talk_until.get(G.staff.short(person), 0)) > Staff.now_ms()
		t += dt * ((6.0 + 2.4 * float(g.cadence)) if walking else 1.5)
		var fem: bool = person.get("female", false)
		var pelvis_off := Vector3.ZERO; var spine_x := float(g.lean); var chest_y := 0.0; var chest_z := float(g.sh_tilt); var pelv_y := 0.0
		var hx := float(g.head_pitch); var hy := 0.0; var hz := float(g.head_roll)
		var clip := _mocap_clip("walk_f" if fem else "walk_m") if walking else {}
		if walking and not clip.is_empty():
			# ходьба по мокапу CMU (tools/mocap/retarget.py): фаза — по пройденному пути (ступни не скользят), на месте — по времени
			var gp := global_position; var dd := Vector2(gp.x - _mc_prev.x, gp.z - _mc_prev.z).length(); _mc_prev = gp
			if dd > 0.0005 and dd < 1.0: _mc_phase += dd / float(clip.stride)
			else: _mc_phase += dt / float(clip.dur)
			_mc_phase = fposmod(_mc_phase, 1.0)
			var fr: Array = clip.frames; var nfr := fr.size(); var ff := _mc_phase * nfr
			var i0 := int(ff) % nfr; var i1 := (i0 + 1) % nfr; var u: float = ff - floorf(ff)
			var bones: Array = clip.bones
			for bk in bones.size():
				var bn: String = bones[bk]
				if bn == "head": continue
				if carry != null and (bn.begins_with("upperarm") or bn.begins_with("forearm") or bn.begins_with("hand")): continue
				var q: Quaternion = (fr[i0][bk] as Quaternion).slerp(fr[i1][bk] as Quaternion, u)
				_wr(bn, Basis(q))
			if fem:   # женская походка: стопы ближе к одной линии (бёдра чуть сведены) — шаг «по ниточке», без раскачки
				_add_rot("thigh.L", _e(0.0, 0.0, -0.03)); _add_rot("thigh.R", _e(0.0, 0.0, 0.03))
			for i in 2:
				var sd := "L" if i == 0 else "R"; var sgx := 1.0 if i == 0 else -1.0
				if carry != null: _carry_arm(sd, sgx, dt)
				else:
					if fem: _add_rot("forearm." + sd, _e(-0.12))                       # локти мягко согнуты — рука не «болтается»
					_fingers_to(sd, 0.24 if fem else 0.34, dt)                        # у женщин кисть расслабленнее, пальцы свободнее
			var ry: Array = clip.root_y
			pelvis_off = Vector3(0.0, lerpf(float(ry[i0]), float(ry[i1]), u), 0.0)
			hx = float(g.head_pitch) - 0.02
			var lkw := _head_look(dt) * 0.7                              # на ходу — короче и меньше
			# голова держит линию взгляда, гася покачивания корпуса (у женщин — сильнее: плавная, «плывущая» походка)
			var r_free := _e(hx * 0.7 + lkw.y, lkw.x, 0.0)
			var r_stab := _delta(bi["neck"]).inverse() * _e(hx * 0.7 + lkw.y + 0.03, lkw.x, 0.0)
			_wr("head", Basis(r_free.get_rotation_quaternion().slerp(r_stab.get_rotation_quaternion(), 0.75 if fem else 0.4)))
			var pi0: int = bi["pelvis"]
			skel.set_bone_pose_position(pi0, skel.get_bone_rest(pi0).origin + pelvis_off)
			_blend_pose(dt, "walk"); _tr_feet(); _foot_ik(dt, true); _breath(dt)
			if G.world != null and G.world.args.has("postdbg"): _post_dbg("ходьба")
			if head_node != null: head_node.transform = skel.get_bone_global_pose(head_idx) * head_off
			_dyn(dt)
			if carry != null:
				var ha0: Vector3 = skel.global_transform * skel.get_bone_global_pose(bi["hand.L"]).origin
				var hb0: Vector3 = skel.global_transform * skel.get_bone_global_pose(bi["hand.R"]).origin
				carry.global_position = (ha0 + hb0) * 0.5 + Vector3(0, -0.06, 0)
			_face_anim(dt)
			return
		var iclip := _mocap_clip("idle_a" if abs(hash(str(person.get("name", "")))) % 2 == 0 else "idle_a_mirror") if not walking and not working and carry == null and not talking and pose_test == "" else {}
		if not iclip.is_empty():
			# стойка по мокапу CMU («Standing still»): вес на одной ноге, другое колено расслаблено, лёгкие переносы веса;
			# у каждого своя фаза и своя опорная нога; голова — взгляд на собеседника/наблюдателя
			if _idle_ph < 0.0: _idle_ph = randf()
			_idle_ph = fposmod(_idle_ph + dt / float(iclip.dur), 1.0)
			var ifr: Array = iclip.frames; var inf_ := ifr.size(); var iff := _idle_ph * inf_
			var j0 := int(iff) % inf_; var j1 := (j0 + 1) % inf_; var iu: float = iff - floorf(iff)
			var ib: Array = iclip.bones
			for bk in ib.size():
				var bn2: String = ib[bk]
				if bn2 == "head" or bn2 == "neck" or bn2.begins_with("upperarm") or bn2.begins_with("forearm") or bn2.begins_with("hand"): continue
				_wr(bn2, Basis((ifr[j0][bk] as Quaternion).slerp(ifr[j1][bk] as Quaternion, iu)))
			# осанка: клип стойки (CMU 111 — беременная женщина) отклоняет корпус назад на 8–9° (у женщин верх груди — ещё сильнее);
			# выпрямляем до естественной вертикали, как на ходу (−4…−6°)
			_add_rot("spine", _e(0.04)); _add_rot("chest", _e(0.05 + (0.05 if fem else 0.0)))
			var gst := _gest_arms(dt, false, _listening(dt))                     # слушает собеседника: руки в своей манере, кивки
			for i3 in 2:                                                       # руки расслаблены вдоль тела (в клипе — «руки в боки»)
				if gst: break
				var sd3 := "L" if i3 == 0 else "R"; var sg3 := 1.0 if i3 == 0 else -1.0
				_wr("hand." + sd3, _e(-0.05, 0.0, sg3 * 0.06))
				_arm_side(sd3, float(g.slouch) * 0.35 + sin(t + i3) * 0.02, float(g.arms_out) - 0.07, -0.1 - float(g.elbow) * 0.6, dt)
				_fingers_to(sd3, (0.24 if fem else 0.30) + 0.03 * sin(t * 0.5 + i3), dt)
			var lki := _head_look(dt)
			lki = lki.lerp(_g_look, minf(1.0, _g_look.length() * 3.0))
			_wr("neck", _e((float(g.head_pitch)) * 0.3, lki.x * 0.35, 0.0)); _wr("head", _e(float(g.head_pitch) * 0.7 + lki.y + _nod_v, lki.x * 0.65, _g_roll))
			var iry: Array = iclip.root_y; var ixz: Array = iclip.get("root_xz", [])
			var po := Vector3(0.0, lerpf(float(iry[j0]), float(iry[j1]), iu), 0.0)
			if ixz.size() == inf_: po.x = lerpf(float(ixz[j0][0]), float(ixz[j1][0]), iu); po.z = lerpf(float(ixz[j0][1]), float(ixz[j1][1]), iu)
			var pi5: int = bi["pelvis"]
			skel.set_bone_pose_position(pi5, skel.get_bone_rest(pi5).origin + po)
			_tool(false)
			_blend_pose(dt, "idle"); _tr_feet(); _turn_steps(dt); _foot_ik(dt, false); _breath(dt)
			if pose_test == "hug": _hug_pose()
			if G.world != null and G.world.args.has("postdbg"): _post_dbg("стойка")
			if head_node != null: head_node.transform = skel.get_bone_global_pose(head_idx) * head_off
			_dyn(dt)
			_face_anim(dt)
			return
		if walking:
			var tw := sin(t) * float(g.twist)
			for i in 2:
				var sd := "L" if i == 0 else "R"; var sgx := 1.0 if i == 0 else -1.0
				var ph := t + i * PI; var sp_ := sin(ph)
				var asy := float(g.asym) if i == 0 else 2.0 - float(g.asym)
				_wr("thigh." + sd, _e(sp_ * float(g.stride) * asy + 0.03, sgx * float(g.foot_turn) * 0.5 + tw * 0.4, -sgx * 0.025 * (1.0 + 0.5 * float(fem))))
				var knee := maxf(0.0, -sin(ph + 0.9)) * float(g.knee) + 0.04
				_wr("shin." + sd, _e(knee))
				_wr("foot." + sd, _e(sp_ * (0.42 if sp_ < 0.0 else 0.62) - knee * 0.45))
				if carry != null: _carry_arm(sd, sgx, dt)
				else:
					_wr("hand." + sd, _e(-0.06 - 0.05 * maxf(0.0, sp_), 0.0, sgx * 0.05))
					_arm_side(sd, -sp_ * float(g.swing) * (1.1 if i == 1 else 0.95) + float(g.slouch) * 0.35, float(g.arms_out) + 0.03 * absf(sp_) - 0.07, -0.18 - float(g.elbow) - maxf(0.0, sp_) * 0.28 * float(g.swing) * 2.0, dt)
					_fingers_to(sd, 0.34 + 0.06 * sp_, dt)                # при ходьбе пальцы полусогнуты, слегка «дышат» в такт
			chest_y = -tw; pelv_y = tw * 0.6
			chest_z = sin(t) * float(g.sway) + float(g.sh_tilt); spine_x = float(g.lean) + 0.035
			pelvis_off = Vector3(sin(t) * float(g.sway) * 0.55, absf(sin(t)) * float(g.bounce) - 0.01, 0.0)
			hx = float(g.head_pitch) - 0.03 - absf(sin(t)) * 0.015; hy = tw * 0.9; hz = float(g.head_roll) - sin(t) * float(g.sway) * 0.8
		else:
			var gst2 := false
			if working or carry != null: _g_on = 0.0; _g_cur = ""
			else: gst2 = _gest_arms(dt, talking, _listening(dt))
			for i in 2:
				var sd2 := "L" if i == 0 else "R"; var sgx2 := 1.0 if i == 0 else -1.0
				var off: float = 0.035 * float(g.stance) * sgx2
				_wr("thigh." + sd2, _e(off, sgx2 * float(g.foot_turn), 0.0)); _wr("shin." + sd2, _e(0.03 + absf(off) * 0.8)); _wr("foot." + sd2, _e(-off * 0.5))
				if working and welding:   # сварка: правая рука с электрододержателем у шва, левая поддерживает правую у запястья
					var trm := sin(t * 23.0) * 0.012 + sin(t * 37.0) * 0.006                # мелкая дрожь руки при ведении электрода
					if i == 1: _wr("upperarm.R", _e(-0.78 + trm, 0.0, -0.16)); _wr("forearm.R", _e(-0.92)); _wr("hand.R", _e(0.3, 0.0, 0.0)); _fingers_to("R", 0.85, dt)
					else: _wr("upperarm.L", _e(-0.88, 0.0, -0.06)); _wr("forearm.L", _e(-0.5)); _wr("hand.L", _e(0.45, 0.0, -0.1)); _fingers_to("L", 0.2, dt)   # левая ладонью упирается в борт
				elif working:   # работа инструментом: руки перед собой, ритмичные движения
					# локти согнуты, кисти перед поясом; правая проворачивает ключ (кисть и предплечье), левая придерживает деталь
					_wr("upperarm." + sd2, _e(-0.45 + sin(t * 3.0 + i * 0.8) * 0.06, 0.0, sgx2 * 0.12)); _wr("forearm." + sd2, _e(-1.0 - 0.08 * i))
					_wr("hand." + sd2, _e(0.0, (0.35 * sin(t * 3.0)) if i == 1 else 0.0, sgx2 * 0.12)); _fingers_to(sd2, 0.82 if i == 1 else 0.45, dt)
				elif carry != null: _carry_arm(sd2, sgx2, dt)
				elif gst2: pass                                                     # руки — по жесту разговора (_gest_arms)
				else:
					_wr("hand." + sd2, _e(-0.05, 0.0, sgx2 * 0.06))
					_arm_side(sd2, float(g.slouch) * 0.35 + sin(t + i) * 0.02, float(g.arms_out) - 0.07, -0.1 - float(g.elbow) * 0.6, dt)
					_fingers_to(sd2, (0.24 if fem else 0.30) + 0.03 * sin(t * 0.5 + i), dt)   # в покое пальцы естественно согнуты (у женщин свободнее)
			chest_z = float(g.sh_tilt) + sin(t * 0.4) * 0.012 + 0.012 * float(g.stance)
			pelvis_off = Vector3(0.012 * float(g.stance), sin(t) * 0.005, 0.0)
			hy = sin(t * 0.3) * 0.06
		if working and welding and not walking: spine_x += 0.2; hx += 0.28            # сварщик наклонился к шву и смотрит на дугу
		_tool(working and not walking and not welding)
		_weld_gear(working and welding and not walking, dt)
		var lk := _head_look(dt)                                         # взгляд на собеседника или наблюдателя
		lk = lk.lerp(_g_look, minf(1.0, _g_look.length() * 3.0))       # мелкое движение «посмотреть на часы»
		hy += lk.x * 0.8; hx += lk.y + _nod_v; hz += _g_roll; chest_y += lk.x * 0.2
		_wr("pelvis", _e(0.0, pelv_y, 0.0)); _wr("spine", _e(spine_x * 0.5)); _wr("chest", _e(spine_x * 0.5, chest_y, chest_z))
		_wr("neck", _e(hx * 0.3, hy * 0.35, hz * 0.3)); _wr("head", _e(hx * 0.7, hy * 0.65, hz * 0.7))
		var pi_: int = bi["pelvis"]
		skel.set_bone_pose_position(pi_, skel.get_bone_rest(pi_).origin + pelvis_off)
		_blend_pose(dt, "idle"); _tr_feet(); _turn_steps(dt); _foot_ik(dt, false); _breath(dt)
		if pose_test == "hug": _hug_pose()
		if head_node != null: head_node.transform = skel.get_bone_global_pose(head_idx) * head_off
		_dyn(dt)
		if carry != null:   # груз держится между ладонями, а не висит в воздухе
			var ha: Vector3 = skel.global_transform * skel.get_bone_global_pose(bi["hand.L"]).origin
			var hb: Vector3 = skel.global_transform * skel.get_bone_global_pose(bi["hand.R"]).origin
			carry.global_position = (ha + hb) * 0.5 + Vector3(0, -0.06, 0)
		_face_anim(dt)
	## Посадка за стол и вставание (~0,9 с): видимое тело едет от места, где человек стоял, к сиденью (таз сначала уходит
	## назад, потом опускается) и обратно; поза при этом перетекает из стойки в сидячую — без мгновенного переноса.
	var body_root: Node3D = null
	var _sit_from := Vector3.INF
	var _was_seated := false
	var _last_seat_pos := Vector3.ZERO
	var _tr_from := Vector3.ZERO
	var _tr_t := 9.0
	const TR_DUR := 0.9
	func _start_transition(from_global: Vector3) -> void:
		if body_root == null: return
		_tr_from = to_local(from_global); _tr_t = 0.0
	func _transition(dt: float) -> void:
		if body_root == null: return
		if _tr_t >= TR_DUR:
			if body_root.position != Vector3.ZERO: body_root.position = Vector3.ZERO
			return
		_tr_t += dt
		var u := clampf(_tr_t / TR_DUR, 0.0, 1.0)
		var up := _tr_from.y < 0.0                                          # вставание (тело было ниже — на сиденье)
		var kxz := 1.0 - (smoothstep(0.15, 0.9, u) if up else smoothstep(0.0, 0.75, u))   # встаёт — потом шаг в сторону; садится — сразу смещается к сиденью
		var ky := 1.0 - smoothstep(0.0, 0.9, u)                             # запасной вариант; высоту задаёт _tr_feet по стопам
		body_root.position = Vector3(_tr_from.x * kxz, _tr_from.y * ky, _tr_from.z * kxz)
	## Высота тела во время перехода — по стопам: подошвы остаются на полу, а таз опускается/поднимается ровно настолько,
	## насколько сгибаются ноги в смешиваемой позе (без «парения» и без ухода ног в пол)
	func _tr_feet() -> void:
		if body_root == null or _tr_t >= TR_DUR: return
		var sg := skel.global_transform
		var lo := INF
		for sd in ["L", "R"]:
			var ia: int = bi["foot." + sd]
			var ank: Vector3 = skel.get_bone_global_pose(ia).origin
			if seat.is_empty(): ank.y -= skel.get_bone_global_rest(ia).origin.y        # стоя — подошва на полу (как у foot IK)
			lo = minf(lo, (sg * ank).y)
		var fl: float = global_position.y if seat.is_empty() else (_frame() * Vector3(0.0, float(seat.floor) + 0.085, 0.0)).y   # сидя — щиколотка как у IK посадки
		var u := clampf(_tr_t / TR_DUR, 0.0, 1.0)
		var y: float = body_root.position.y + (fl - lo) / maxf(0.01, global_transform.basis.y.length())
		y = clampf(y, minf(0.0, _tr_from.y), maxf(0.0, _tr_from.y)) * (1.0 - smoothstep(0.88, 1.0, u))
		body_root.position.y = y
	## Плавный поворот на месте (к столу, к раздаче): ~0,3 с на 90°
	func turn_to(yaw: float) -> void:
		_yaw_goal = yaw; _turning = true
		var tt := 0.0
		while absf(angle_difference(rotation.y, yaw)) > 0.02 and tt < 2.0 and is_inside_tree():
			await get_tree().process_frame
			tt += G.fixed_dt if G.fixed_dt > 0.0 else get_process_delta_time()
		_turning = false; rotation.y = yaw
	## Поворот без ожидания (после ходьбы: к раздаче, к машине) — тело доворачивается само, с шагами на месте
	func face(yaw: float) -> void:
		_yaw_goal = yaw; _turning = true
	## Шаги на месте при развороте: ноги поочерёдно приподнимаются (~4 см) и переставляются по ходу поворота —
	## вместо скольжения ступней по полу при повороте корпуса
	var _ts_ph := 0.0
	func _turn_steps(dt: float) -> void:
		if _fid == "stamp" and not _turning and not walking and seat.is_empty():   # притоптывает на морозе: ноги поочерёдно, ~2 шага в секунду
			var hs := sin(PI * fmod(_fid_u * 2.0, 1.0)) * smoothstep(0.0, 0.3, _fid_u) * (1.0 - smoothstep(_fid_dur - 0.3, _fid_dur, _fid_u))
			var sds := "L" if int(_fid_u * 2.0) % 2 == 0 else "R"
			_add_rot("thigh." + sds, _e(-0.22 * hs)); _add_rot("shin." + sds, _e(0.48 * hs)); _add_rot("foot." + sds, _e(-0.22 * hs))
			return
		if not _turning or walking or not seat.is_empty():
			_ts_ph = 0.0; return
		var dA := angle_difference(rotation.y, _yaw_goal)
		var m := smoothstep(0.04, 0.25, absf(dA))
		if m <= 0.0: return
		var fem_ts: bool = person.get("female", false)
		_ts_ph += dt * (3.0 if fem_ts else 2.6)                              # шагов в секунду (у женщин мельче и чаще)
		var stepn := int(_ts_ph); var fr := _ts_ph - float(stepn)
		var sd := "L" if ((stepn % 2 == 0) == (dA > 0.0)) else "R"           # поворот влево — первой шагает левая нога
		var h := sin(PI * fr) * m * (0.8 if fem_ts else 1.0)
		_add_rot("thigh." + sd, _e(-0.28 * h, signf(dA) * 0.22 * h, 0.0))
		_add_rot("shin." + sd, _e(0.56 * h))
		_add_rot("foot." + sd, _e(-0.22 * h))
	## Добавочный поворот кости в осях модели (поверх уже заданной позы — клипа мокапа или процедурной)
	func _add_rot(bname: String, r: Basis) -> void:
		var i: int = bi[bname]; var par := skel.get_bone_parent(i)
		var pg: Basis = skel.get_bone_global_pose(par).basis.orthonormalized() if par >= 0 else Basis.IDENTITY
		skel.set_bone_pose_rotation(i, (pg.inverse() * r * pg * Basis(skel.get_bone_pose_rotation(i))).get_rotation_quaternion())
	## Плавные переходы между позами (стойка ↔ ходьба ↔ посадка, лестница): при смене состояния последняя поза
	## «перетекает» в новую за 0,28 с (сглаженный переход вместо скачка — упрощённая инерционная смесь, как в игровых движках)
	const BLEND_DUR := 0.28
	var _bl_prev: Array = []
	var _bl_from: Array = []
	var _bl_pel := Vector3.ZERO; var _bl_pel_from := Vector3.ZERO
	var _bl_state := ""
	var _bl_t := 1.0
	var _bl_dur := 0.28
	func _blend_pose(dt: float, state: String) -> void:
		var n := skel.get_bone_count(); var pel: int = bi.get("pelvis", 0)
		if _bl_prev.size() != n:
			_bl_prev.resize(n)
			for i in n: _bl_prev[i] = skel.get_bone_pose_rotation(i)
			_bl_pel = skel.get_bone_pose_position(pel); _bl_state = state
			return
		if state != _bl_state:
			_bl_dur = 0.8 if (state == "sit" or _bl_state == "sit") else (0.38 if bool(person.get("female", false)) else BLEND_DUR)   # посадка и вставание — медленнее; у женщин переходы мягче
			_bl_state = state; _bl_from = _bl_prev.duplicate(); _bl_pel_from = _bl_pel; _bl_t = 0.0
		if _bl_t < _bl_dur and not _bl_from.is_empty():
			_bl_t += dt
			var k := smoothstep(0.0, 1.0, clampf(_bl_t / _bl_dur, 0.0, 1.0))
			for i in n:
				skel.set_bone_pose_rotation(i, (_bl_from[i] as Quaternion).slerp(skel.get_bone_pose_rotation(i), k))
			skel.set_bone_pose_position(pel, _bl_pel_from.lerp(skel.get_bone_pose_position(pel), k))
		for i in n: _bl_prev[i] = skel.get_bone_pose_rotation(i)
		_bl_pel = skel.get_bone_pose_position(pel)
	## Подстройка стоп под рельеф (foot IK, как в больших играх): под каждой стопой луч находит опору (рельеф, дорога, пол,
	## ступень); таз опускается так, чтобы нижняя стопа достала до опоры, каждая нога решается аналитически (два звена,
	## закон косинусов, колено — в своей плоскости), стопа поворачивается по наклону опоры. На ходу — только опорная нога
	## (маховая идёт по мокапу). Сглаживание по времени; считается для фигур ближе 20 м к камере.
	var _ik_off := {"L": 0.0, "R": 0.0}
	var _ik_drop := 0.0
	var _ik_n := {"L": Vector3.UP, "R": Vector3.UP}
	func _foot_ik(dt: float, moving: bool) -> void:
		if not is_inside_tree() or not seat.is_empty() or climbing or _tr_t < TR_DUR: return   # во время посадки/вставания стопы ведёт _tr_feet
		var cam := get_viewport().get_camera_3d()
		if cam == null or cam.global_position.distance_squared_to(global_position) > 400.0: return
		var space := get_world_3d().direct_space_state
		var sg := skel.global_transform; var sgi := sg.affine_inverse()
		var k := minf(1.0, dt * 12.0)
		var want := {}; var lift := {}
		for sd in ["L", "R"]:
			var ia: int = bi["foot." + sd]
			var ank: Vector3 = skel.get_bone_global_pose(ia).origin                    # щиколотка в осях скелета
			var rest_h: float = skel.get_bone_global_rest(ia).origin.y                 # высота щиколотки над подошвой в покое
			var sole_y := ank.y - rest_h
			var wpos: Vector3 = sg * ank
			var q := PhysicsRayQueryParameters3D.create(wpos + Vector3(0, 0.6, 0), wpos + Vector3(0, -0.9, 0))
			var hit := space.intersect_ray(q)
			var gy := sole_y; var nrm := Vector3.UP
			if not hit.is_empty():
				var hp: Vector3 = sgi * (hit.position as Vector3); gy = hp.y
				nrm = (sgi.basis * (hit.normal as Vector3)).normalized()
			var planted := 1.0 - smoothstep(0.02, 0.07, sole_y) if moving else 1.0   # маховая нога — без подстройки
			want[sd] = clampf(gy - 0.0, -0.25, 0.25) * planted                         # опора выше/ниже плоскости ступней
			lift[sd] = planted
			_ik_n[sd] = (_ik_n[sd] as Vector3).lerp(nrm if nrm.y > 0.6 else Vector3.UP, k).normalized()
		for sd in ["L", "R"]: _ik_off[sd] = lerpf(float(_ik_off[sd]), float(want[sd]), k)
		_ik_drop = lerpf(_ik_drop, maxf(0.0, -minf(float(_ik_off.L), float(_ik_off.R))), k)
		if absf(float(_ik_off.L)) < 0.004 and absf(float(_ik_off.R)) < 0.004 and _ik_drop < 0.004: return   # ровная опора
		var pel: int = bi["pelvis"]
		skel.set_bone_pose_position(pel, skel.get_bone_pose_position(pel) + Vector3(0, -_ik_drop, 0))
		for sd in ["L", "R"]:
			var it: int = bi["thigh." + sd]; var ish: int = bi["shin." + sd]; var ift: int = bi["foot." + sd]
			var foot_g0: Basis = skel.get_bone_global_pose(ift).basis
			var hip: Vector3 = skel.get_bone_global_pose(it).origin
			var knee: Vector3 = skel.get_bone_global_pose(ish).origin
			var ank: Vector3 = skel.get_bone_global_pose(ift).origin
			var T := ank + Vector3(0, float(_ik_off[sd]) + _ik_drop, 0)
			var a := hip.distance_to(knee); var b := knee.distance_to(ank)
			var d := clampf(hip.distance_to(T), absf(a - b) + 0.01, a + b - 0.002)
			var dir := (T - hip).normalized()
			var kn := (knee - hip) - dir * (knee - hip).dot(dir)
			if kn.length() < 0.001: kn = Vector3(0, 0, 1)                          # колено вперёд
			kn = kn.normalized()
			var x := (a * a - b * b + d * d) / (2.0 * d); var h := sqrt(maxf(0.0, a * a - x * x))
			var K2 := hip + dir * x + kn * h
			# бедро: (knee − hip) → (K2 − hip)
			var q1 := Quaternion((knee - hip).normalized(), (K2 - hip).normalized())
			var pt: int = skel.get_bone_parent(it)
			var tg: Basis = Basis(q1) * skel.get_bone_global_pose(it).basis
			var pb: Basis = skel.get_bone_global_pose(pt).basis if pt >= 0 else Basis.IDENTITY
			skel.set_bone_pose_rotation(it, (pb.inverse() * tg).get_rotation_quaternion())
			# голень: после поворота бедра её направление → (T − K2)
			var ank1: Vector3 = skel.get_bone_global_pose(ift).origin; var kn1: Vector3 = skel.get_bone_global_pose(ish).origin
			var q2 := Quaternion((ank1 - kn1).normalized(), (T - kn1).normalized())
			var sg2: Basis = Basis(q2) * skel.get_bone_global_pose(ish).basis
			skel.set_bone_pose_rotation(ish, (skel.get_bone_global_pose(it).basis.inverse() * sg2).get_rotation_quaternion())
			# стопа: прежняя ориентация, наклонённая по опоре (только опорная)
			var tilt := Quaternion(Vector3.UP, _ik_n[sd] as Vector3).slerp(Quaternion.IDENTITY, 1.0 - float(lift[sd]))
			var fg: Basis = Basis(tilt) * foot_g0
			skel.set_bone_pose_rotation(ift, (skel.get_bone_global_pose(ish).basis.inverse() * fg).get_rotation_quaternion())
	## Дыхание: грудная клетка чуть раскрывается на вдохе (≈16 вдохов в минуту в покое, чаще при ходьбе и работе),
	## голова при этом не качается. На морозе (ниже +5 °C, на улице) на выдохе и при разговоре изо рта идёт пар:
	## облачко вылетает вперёд по направлению взгляда, растёт, его сносит ветром, и оно тает за ~1,7 с.
	var is_indoor := false
	var _br_ph := randf()
	var _vap: GPUParticles3D = null
	static var _vap_pm: ParticleProcessMaterial = null
	static var _vap_mesh: QuadMesh = null
	func _breath(dt: float) -> void:
		var rate := 0.42 if walking else (0.5 if working else 0.27)
		_br_ph = fmod(_br_ph + dt * rate, 1.0)
		var inh := smoothstep(0.0, 0.4, _br_ph) * (1.0 - smoothstep(0.45, 1.0, _br_ph))   # вдох 0–0,4 цикла, выдох — остальное
		_add_rot("chest", _e(-0.016 * inh)); _add_rot("neck", _e(0.011 * inh))
		_vapor((_br_ph > 0.46 and _br_ph < 0.82) or (_g_cur == "blow" and fmod(_g_t, 1.2) > 0.5))
	func _vapor(exhale: bool) -> void:
		var env = G.world.get("env_ctrl") if G.world != null else null
		var cam := get_viewport().get_camera_3d()
		var on: bool = env != null and float(env.temp) < 5.0 and not is_indoor and is_visible_in_tree() and cam != null and not G.world.args.has("novapor") \
			and cam.global_position.distance_squared_to(global_position) < 900.0                     # дальше 30 м пар не разглядеть
		if not on:
			if _vap != null and _vap.visible: _vap.emitting = false; _vap.visible = false
			return
		if _vap_pm == null:
			var pm := ParticleProcessMaterial.new()
			pm.direction = Vector3(0.0, -0.15, 1.0); pm.spread = 14.0
			pm.initial_velocity_min = 0.35; pm.initial_velocity_max = 0.6; pm.damping_min = 0.35; pm.damping_max = 0.6
			var sc := Curve.new(); sc.add_point(Vector2(0.0, 0.3)); sc.add_point(Vector2(0.35, 1.0)); sc.add_point(Vector2(1.0, 2.2))
			var st := CurveTexture.new(); st.curve = sc; pm.scale_curve = st; pm.scale_min = 0.8; pm.scale_max = 1.2
			var gr := Gradient.new(); gr.offsets = PackedFloat32Array([0.0, 0.22, 0.55, 1.0])   # у губ пар ещё прозрачен (конденсируется в нескольких сантиметрах)
			gr.colors = PackedColorArray([Color(1, 1, 1, 0.0), Color(1, 1, 1, 0.21), Color(1, 1, 1, 0.11), Color(1, 1, 1, 0.0)])   # заметное облачко, но не «шарик»
			var gt := GradientTexture1D.new(); gt.gradient = gr; pm.color_ramp = gt
			pm.angle_min = 0.0; pm.angle_max = 360.0
			_vap_pm = pm
			var qm := QuadMesh.new(); qm.size = Vector2(0.2, 0.2)
			var m := StandardMaterial3D.new(); m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
			m.vertex_color_use_as_albedo = true; m.albedo_color = Color(0.9, 0.92, 0.95); m.roughness = 1.0; m.metallic_specular = 0.0
			var rg := Gradient.new(); rg.offsets = PackedFloat32Array([0.0, 0.3, 0.65, 1.0])                   # мягкий край облачка
			rg.colors = PackedColorArray([Color(1, 1, 1, 1), Color(1, 1, 1, 0.75), Color(1, 1, 1, 0.25), Color(1, 1, 1, 0)])
			var rt := GradientTexture2D.new(); rt.gradient = rg; rt.fill = GradientTexture2D.FILL_RADIAL; rt.fill_from = Vector2(0.5, 0.5); rt.fill_to = Vector2(1.0, 0.5); rt.width = 64; rt.height = 64
			m.albedo_texture = rt; m.disable_receive_shadows = true
			qm.material = m; _vap_mesh = qm
		var wv: Vector3 = env.wind if env.get("wind") != null else Vector3.ZERO
		_vap_pm.gravity = Vector3(wv.x * 0.35, 0.10, wv.z * 0.35)                    # тёплый пар чуть поднимается, его сносит ветром
		if _vap == null:
			_vap = GPUParticles3D.new(); _vap.amount = 16; _vap.lifetime = 1.7; _vap.local_coords = false
			_vap.process_material = _vap_pm; _vap.draw_pass_1 = _vap_mesh; _vap.emitting = false
			_vap.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			_vap.visibility_aabb = AABB(Vector3(-2.5, -1.5, -2.5), Vector3(5, 4, 5))
			add_child(_vap)
		_vap.visible = true
		_vap.global_transform = skel.global_transform * Transform3D(_delta(bi["head"]), _mouth_skel())   # у рта, по направлению взгляда
		_vap.amount_ratio = clampf((5.0 - float(env.temp)) / 18.0, 0.35, 1.0)        # чем холоднее, тем гуще
		_vap.emitting = exhale or jaw_v > 0.2
	## Отладка (--postdbg): наклон корпуса — угол отрезка «таз → шея» и «таз → голова» от вертикали (+ вперёд), в среднем за 3 с
	var _pd_acc := Vector3.ZERO; var _pd_t := 0.0
	func _post_dbg(tag: String) -> void:
		var pv := skel.get_bone_global_pose(bi["pelvis"]).origin; var nv := skel.get_bone_global_pose(bi["neck"]).origin
		var hv := skel.get_bone_global_pose(bi["head"]).origin; var cv := skel.get_bone_global_pose(bi["chest"]).origin
		var a1 := rad_to_deg(atan2((nv - pv).z, (nv - pv).y)); var a2 := rad_to_deg(atan2((hv - pv).z, (hv - pv).y)); var a3 := rad_to_deg(atan2((nv - cv).z, (nv - cv).y))
		_pd_acc += Vector3(a1, a2, a3); _pd_t += 1.0
		if _pd_t >= 90.0:
			print("ОСАНКА ", tag, " ", G.staff.short(person), " таз→шея %.1f°, таз→голова %.1f°, грудь→шея %.1f°" % [_pd_acc.x / _pd_t, _pd_acc.y / _pd_t, _pd_acc.z / _pd_t])
			_pd_acc = Vector3.ZERO; _pd_t = 0.0
	## Дружеское объятие за плечи (отладочная поза --lineuppose=hug, двое рядом): кисть внутренней руки лежит на дальнем
	## плече соседки («shoulder») или на её лопатке за спиной («back»); корпус и голова чуть повёрнуты и наклонены к ней
	var hug_partner = null; var hug_side := ""; var hug_kind := "shoulder"
	func _hug_pose() -> void:
		if hug_partner == null or not is_instance_valid(hug_partner) or hug_partner.skel == null or hug_side == "": return
		var sd := hug_side; var sg := 1.0 if sd == "L" else -1.0
		var ps: Skeleton3D = hug_partner.skel; var pb: Dictionary = hug_partner.bi
		var sh_w: Vector3 = ps.global_transform * ps.get_bone_global_pose(pb["upperarm." + sd]).origin   # дальнее плечо соседки
		var ch_w: Vector3 = ps.global_transform * ps.get_bone_global_pose(pb["chest"]).origin
		var fwd_p: Vector3 = (hug_partner.global_transform.basis.z * Vector3(1, 0, 1)).normalized()
		var nk_w: Vector3 = ps.global_transform * ps.get_bone_global_pose(pb["neck"]).origin
		var lat: Vector3 = sh_w - nk_w; lat.y = 0.0; lat = lat.normalized()                  # наружу, к дальнему плечу соседки
		# «shoulder»: запястье на верху дальнего плеча, ближе к шее (кисть не висит в воздухе за плечом)
		var tgt_w: Vector3 = sh_w - lat * 0.01 + Vector3(0, 0.10, 0) + fwd_p * 0.005 if hug_kind == "shoulder" else sh_w.lerp(ch_w, 0.3) + Vector3(0, -0.10, 0) - fwd_p * 0.09
		var tgt: Vector3 = skel.global_transform.affine_inverse() * tgt_w
		var D2 := _ik2("upperarm." + sd, "forearm." + sd, "hand." + sd, tgt, Vector3(sg * 0.35, -0.55 if hug_kind == "shoulder" else -0.9, -1.0))
		if hug_kind == "shoulder":   # ладонь лежит на верху плеча, пальцы обхватывают его спереди (видны на передней стороне плеча)
			var ib := skel.global_transform.basis.orthonormalized().inverse()
			var f1: Vector3 = (ib * (fwd_p * 0.75 + Vector3.DOWN * 0.55 + lat * 0.25)).normalized()
			var n1: Vector3 = ib * Vector3.DOWN; n1 = (n1 - f1 * n1.dot(f1)).normalized()            # ладонь — вниз, на плечо
			var rh := skel.get_bone_global_rest(bi["hand." + sd]).origin
			var f0: Vector3 = (skel.get_bone_global_rest(bi.get("middle1." + sd, bi["middle3." + sd])).origin - rh).normalized()
			var t0: Vector3 = skel.get_bone_global_rest(bi["thumb2." + sd]).origin - rh; t0 = (t0 - f0 * t0.dot(f0)).normalized()
			var n0: Vector3 = f0.cross(t0) * sg                                                       # нормаль ладони в позе покоя
			var Dh := Basis(f1, n1, f1.cross(n1)) * Basis(f0, n0, f0.cross(n0)).inverse()
			_wr("hand." + sd, D2.inverse() * Dh); _fingers_to(sd, 0.5, 1.0)
		else:
			_wr("hand." + sd, _e(0.25, 0.0, sg * 0.35)); _fingers_to(sd, 0.45, 1.0)
		_add_rot("chest", _e(0.0, sg * 0.10, -sg * 0.05))
		_add_rot("neck", _e(0.02, sg * 0.12, -sg * 0.09))   # наклон к соседке — шеей (поворот одной головы открывает шов под подбородком)
		_add_rot("head", _e(0.01, sg * 0.05, -sg * 0.03))
	## Жесты при разговоре (как у живых собеседников, а не один повторяющийся взмах): говорящий меняет жест каждые
	## 1,6–3,4 с — акцент кистью в такт слогам, обе руки перед собой, раскрытые ладони, указание, пожатие плечами,
	## рука на поясе; переход между жестами плавный (0,45 с). Слушающий стоит в своей манере (руки скрещены, рука на
	## поясе или свободно) и время от времени кивает. Углы — для правой руки (левая зеркально); пустой список — рука свободна.
	## [подъём вперёд, отведение, к середине, локоть, сгиб кисти, поворот ладони (−1,3 — ладонь вверх), отклонение кисти, сгиб пальцев
	##  (<0 — указательный вытянут)]; углы плеча и локтя подобраны решателем по целевым точкам локтя и кисти (ошибка ≤2 см)
	const GEST := {
		"beat": [[], [-0.23, 0.14, 0.55, -1.28, -0.10, -0.35, 0.0, 0.35]],
		"beat2": [[-0.28, 0.14, 0.62, -1.22, -0.05, -0.15, 0.0, 0.25], [-0.28, 0.14, 0.62, -1.22, -0.05, -0.15, 0.0, 0.25]],
		"open": [[-0.39, 0.20, -0.21, -1.04, 0.15, -1.30, 0.0, 0.08], [-0.39, 0.20, -0.21, -1.04, 0.15, -1.30, 0.0, 0.08]],
		"point": [[], [-1.41, 0.07, 0.04, -0.21, 0.0, 0.90, 0.0, -1.0]],
		"shrug": [[-0.12, 0.0, -0.67, -1.45, 0.20, -1.45, 0.0, 0.08], [-0.12, 0.0, -0.67, -1.45, 0.20, -1.45, 0.0, 0.08]],
		"hip": [[0.77, -0.15, 1.30, -1.49, 0.25, 0.0, 0.0, 0.45], [-0.23, 0.14, 0.55, -1.28, -0.10, -0.35, 0.0, 0.35]],
		"cross": [[-0.15, 0.38, 1.52, -1.48, 0.10, 0.10, 0.0, 0.50], [-0.09, 0.30, 1.59, -1.44, 0.10, 0.10, 0.0, 0.50]],
		"lhip": [[0.77, -0.15, 1.30, -1.49, 0.25, 0.0, 0.0, 0.45], []],
		"rest": [[], []],
		# мелкие движения в стойке (на морозе и просто так)
		"rub": [[-0.22, 0.20, 0.85, -1.37, 0.0, 0.0, 0.0, 0.25], [-0.22, 0.20, 0.85, -1.37, 0.0, 0.0, 0.0, 0.25]],
		"blow": [[-0.35, 0.34, 0.96, -2.11, -0.15, 0.0, 0.0, 0.45], [-0.35, 0.34, 0.96, -2.11, -0.15, 0.0, 0.0, 0.45]],
		"watch": [[-0.19, 0.13, 0.71, -1.61, 0.0, 1.20, 0.0, 0.35], []],
		"hug": [[-0.15, 0.38, 1.52, -1.48, 0.10, 0.10, 0.0, 0.70], [-0.09, 0.30, 1.59, -1.44, 0.10, 0.10, 0.0, 0.70]],
		"clasp": [[0.03, -0.03, 1.07, -0.75, 0.15, 0.20, 0.0, 0.45], [-0.03, -0.03, 1.08, -0.65, 0.15, 0.20, 0.0, 0.50]],   # кисти сложены впереди
		# отладка осей (--lineuppose=gesttest): по одной оси на правую руку
		"zero": [[0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]],
		"t1": [[], [-0.8, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.3]], "t2": [[], [0.0, 0.0, 0.8, -1.5, 0.0, 0.0, 0.0, 0.3]],
		"t3": [[], [0.0, 0.0, -0.8, -1.5, 0.0, 0.0, 0.0, 0.3]], "t4": [[], [0.0, 0.0, 0.0, -1.5, 0.0, 0.0, 0.0, 0.3]],
		"t5": [[], [0.0, 0.0, 0.0, -1.5, 0.0, 1.2, 0.0, 0.0]], "t6": [[], [0.0, 0.0, 0.0, -1.5, 0.0, -1.2, 0.0, 0.0]],
		"t7": [[], [0.0, 0.8, 0.0, 0.0, 0.0, 0.0, 0.0, 0.3]], "t8": [[], [-0.5, 0.0, 0.0, -1.5, 0.6, 0.0, 0.0, 0.0]],
		"t9": [[], [-0.5, 0.0, 0.0, -1.5, 0.0, 0.0, 0.6, 0.0]],
	}
	const GEST_TALK := ["beat", "beat", "beat2", "open", "point", "shrug", "hip", "beat2", "open", "beat"]
	const GEST_LISTEN := ["cross", "lhip", "rest", "cross", "rest"]
	var _g_cur := ""; var _g_t := 0.0; var _g_dur := 2.0; var _g_on := 0.0
	var _g_from: Array = []; var _g_vals: Array = []; var _g_beat := 0.0
	var _nod_v := 0.0; var _g_roll := 0.0; var _nod_t := 2.0; var _nod_u := -1.0
	var _lis := false; var _lis_t := 0.0
	## Слушает: рядом (до 3 м) говорит другой человек (проверка раз в 0,5 с)
	func _listening(dt: float) -> bool:
		_lis_t -= dt
		if _lis_t > 0.0: return _lis
		_lis_t = 0.5; _lis = false
		if not is_inside_tree() or G.get("staff") == null: return false
		var now := Staff.now_ms()
		for w in get_tree().get_nodes_in_group("workers_all"):
			if w == self or not (w as Node3D).is_visible_in_tree(): continue
			if (w as Node3D).global_position.distance_squared_to(global_position) < 9.0 and int(Staff.talk_until.get(G.staff.short(w.person), 0)) > now:
				_lis = true; break
		return _lis
	func _gest_rest(sd: String) -> Array:
		return [float(gait.slouch) * 0.35, float(gait.arms_out) - 0.07 + float(arm_clear[sd]), 0.0, -0.1 - float(gait.elbow) * 0.6, -0.05, 0.0, 0.06, 0.30]
	## Руки по жесту; true — руки заданы (вызывающий их не трогает). Кивки и наклон головы — в _nod_v и _g_roll.
	## Мелкие движения в стойке раз в 12–40 с: на морозе (ниже −5 °C) растирает руки, дышит в ладони, обхватывает себя
	## руками, притоптывает; в тепло — смотрит на часы, ставит руку на пояс
	var _fid := ""; var _fid_t := randf_range(6.0, 25.0); var _fid_u := 0.0; var _fid_dur := 0.0
	var _g_look := Vector2.ZERO
	func _fidget(dt: float, busy: bool) -> String:
		if busy or walking or working or carry != null or pose_test != "":
			_fid = ""; _fid_t = maxf(_fid_t, 4.0); return ""
		if _fid != "":
			_fid_u += dt
			if _fid_u < _fid_dur: return _fid
			_fid = ""; _fid_t = randf_range(12.0, 40.0)
		_fid_t -= dt
		if _fid_t > 0.0: return ""
		var env = G.world.get("env_ctrl") if G.world != null else null
		var cold: bool = env != null and float(env.temp) < -5.0 and not is_indoor
		var fem_f: bool = person.get("female", false)
		var opts: Array = ["rub", "blow", "hug", "stamp", "rub", "watch"] if cold else (["clasp", "watch", "clasp", "lhip"] if fem_f else ["watch", "lhip", "watch", "hip"])
		_fid = opts[randi() % opts.size()]; _fid_u = 0.0
		_fid_dur = {"rub": 3.2, "blow": 2.6, "hug": 7.0, "stamp": 2.4, "watch": 2.2, "lhip": 6.0, "hip": 6.0, "clasp": 8.0}.get(_fid, 3.0)
		return _fid
	func _gest_arms(dt: float, talking: bool, listening: bool) -> bool:
		var forced := pose_test.begins_with("gest:")
		var fid := _fidget(dt, talking or listening or forced or not seat.is_empty())
		if fid == "stamp": fid = ""                                         # притоптывание — ногами (_turn_steps), руки свободны
		if fid == "hip": fid = "lhip"
		var active := talking or listening or forced or fid != ""
		_g_on = 1.0 if forced else move_toward(_g_on, 1.0 if active else 0.0, dt / 0.4)
		_nod_t -= dt                                                     # кивки слушающего: два коротких кивка раз в 2,5–7 с
		if listening and not talking and not forced and _nod_t < 0.0 and _nod_u < 0.0: _nod_u = 0.0; _nod_t = randf_range(2.5, 7.0)
		var nod := 0.0
		if _nod_u >= 0.0:
			_nod_u += dt / 0.9
			if _nod_u >= 1.0: _nod_u = -1.0
			else: nod = 0.09 * pow(sin(_nod_u * TAU), 2.0)
		_g_beat = lerpf(_g_beat, clampf((jaw_v - 0.22) * 2.5, -0.6, 0.6) if talking and not forced else 0.0, minf(1.0, dt * 10.0))
		_nod_v = nod + 0.03 * _g_beat                                    # говорящий слегка кивает на ударных слогах
		_g_roll = 0.0
		if _g_on <= 0.0: _g_cur = ""; return false
		_g_t += dt
		var lp_opts: Array = ["clasp", "cross", "rest", "clasp", "lhip"] if bool(person.get("female", false)) else GEST_LISTEN
		var listen_pose: String = lp_opts[abs(hash(str(person.get("name", "")))) % lp_opts.size()]
		if forced:
			_g_cur = pose_test.substr(5); _g_t = 5.0; _g_from = []
		elif fid != "" and not talking and not listening:
			if _g_cur != fid: _g_from = _g_vals.duplicate(true); _g_cur = fid; _g_t = 0.0
		elif active:
			var want_new := _g_cur == "" or (talking and (_g_t >= _g_dur or not GEST_TALK.has(_g_cur))) or (not talking and _g_cur != listen_pose)
			if want_new:
				_g_from = _g_vals.duplicate(true)
				var nxt: String = GEST_TALK[randi() % GEST_TALK.size()] if talking else listen_pose
				if talking and nxt == _g_cur: nxt = "beat2" if _g_cur != "beat2" else "open"
				_g_cur = nxt; _g_t = 0.0; _g_dur = randf_range(1.6, 3.4) if _g_cur != "shrug" else 1.4
		var k := smoothstep(0.0, 0.45, _g_t)
		var gdef: Array = GEST.get(_g_cur, GEST["rest"])
		var vals: Array = []
		for i in 2:
			var sd := "L" if i == 0 else "R"; var sg := 1.0 if i == 0 else -1.0
			var rest := _gest_rest(sd)
			var own: Array = gdef[i]
			var tg: Array = rest if own.is_empty() else own
			var fr: Array = _g_from[i] if _g_from.size() == 2 else rest
			var v: Array = []
			for j in 8: v.append(lerpf(float(fr[j]), float(tg[j]), k))
			if not own.is_empty():
				if _g_cur in ["beat", "hip", "point"] and i == 1 or _g_cur == "beat2":   # акценты в такт речи
					v[3] += 0.22 * _g_beat; v[0] += 0.06 * _g_beat; v[4] += 0.25 * _g_beat
				if _g_cur == "open": v[1] += 0.12 * smoothstep(0.3, 1.6, _g_t)       # ладони медленно расходятся
				if _g_cur == "rub":                                                 # ладони трутся друг о друга (~2,5 Гц, руки в противофазе)
					var o := sin(_g_t * 15.7 + float(i) * PI) * smoothstep(0.3, 0.6, _g_t)
					v[0] -= 0.02 * o; v[1] += 0.05 * o; v[2] += 0.02 * o; v[3] -= 0.11 * o
				if _g_cur == "shrug": v[0] -= 0.10 * sin(clampf(_g_t / 1.2, 0.0, 1.0) * PI)
			vals.append(v)
			var a: Array = []
			for j in 8: a.append(lerpf(float(rest[j]), float(v[j]), _g_on))
			_wr("upperarm." + sd, _e(a[0], -sg * a[2], sg * a[1]))
			_wr("forearm." + sd, _e(a[3]))
			_wr("hand." + sd, _e(a[4], -sg * a[5], sg * a[6]))
			if float(a[7]) < 0.0:
				fcurl[sd] = lerpf(float(fcurl[sd]), 0.9, minf(1.0, dt * 7.0)); _fingers(sd, float(fcurl[sd]), 0.05)
			else: _fingers_to(sd, a[7], dt)
		if _g_cur == "shrug": _g_roll = 0.09 * sin(clampf(_g_t / 1.2, 0.0, 1.0) * PI) * _g_on   # голова к плечу
		var lk_w := 0.0
		if _g_cur == "watch": lk_w = smoothstep(0.3, 0.7, _g_t) * _g_on                   # взгляд на часы на левом запястье
		_g_look = Vector2(0.28, 0.38) * lk_w
		if _g_cur == "blow": _nod_v += 0.12 * smoothstep(0.2, 0.6, _g_t) * _g_on             # голова к ладоням
		if forced and not has_meta("gdbg"):
			set_meta("gdbg", true)
			var sh := skel.get_bone_global_pose(bi["upperarm.R"]).origin; var el := skel.get_bone_global_pose(bi["forearm.R"]).origin; var wr := skel.get_bone_global_pose(bi["hand.R"]).origin
			var shL := skel.get_bone_global_pose(bi["upperarm.L"]).origin; var elL := skel.get_bone_global_pose(bi["forearm.L"]).origin; var wrL := skel.get_bone_global_pose(bi["hand.L"]).origin
			var md := skel.get_bone_global_pose(bi["middle3.R"]).origin
			print("GDBG ", _g_cur, " плечо ", sh, " локоть-плечо ", el - sh, " кисть-локоть ", wr - el, " | L плечо ", shL, " локоть-плечо ", elL - shL, " кисть-локоть ", wrL - elL, " | палец-кисть ", md - wr)
		_g_vals = vals
		return true
	## Взгляд головой (как у прохожих в больших играх): на собеседника рядом или на наблюдателя, если он близко и впереди;
	## посмотрит 2,5–5 с, отведёт глаза 1,5–3 с. Поворот плавный (пружина), не больше 60° вбок и 25° вверх-вниз.
	var _lk := Vector2.ZERO; var _lk_v := Vector2.ZERO; var _lk_t := 0.0; var _lk_on := false; var _lk_off := Vector2.ZERO
	var _talk_tgt: Node3D = null                                         # собеседник (на него смотрят и глаза)
	func _head_look(dt: float) -> Vector2:
		_lk_t -= dt
		if not _lk_on or _lk_t <= 0.0: _talk_tgt = null
		if _lk_t < 0.0:
			_lk_on = not _lk_on
			_lk_t = randf_range(2.5, 5.0) if _lk_on else randf_range(1.5, 3.0)
			_lk_off = Vector2(randf_range(-0.35, 0.35), randf_range(-0.05, 0.12))
		var goal := Vector2.ZERO
		var tgt := Vector3.INF
		if _lk_on and is_inside_tree():
			var me := G.staff.short(person) if G.get("staff") else ""
			var talking := int(Staff.talk_until.get(me, 0)) > Staff.now_ms()
			var best := 9.0
			for w in get_tree().get_nodes_in_group("workers_all"):
				if w == self or not (w as Node3D).is_visible_in_tree(): continue
				var d: float = (w as Node3D).global_position.distance_to(global_position)
				if d < 3.0 and d < best:
					var other_talk := int(Staff.talk_until.get(G.staff.short(w.person), 0)) > Staff.now_ms()
					if talking or other_talk: best = d; tgt = (w as Node3D).global_position + Vector3(0, 1.62, 0); _talk_tgt = w
			if tgt == Vector3.INF:
				var cam := get_viewport().get_camera_3d()
				if cam != null and cam.global_position.distance_to(global_position) < 6.0: tgt = cam.global_position
		if tgt != Vector3.INF:
			var l: Vector3 = global_transform.affine_inverse() * tgt
			var yaw := atan2(l.x, l.z); var pitch := -atan2(l.y - 1.6, Vector2(l.x, l.z).length())
			if absf(yaw) < 1.7: goal = Vector2(clampf(yaw, -1.05, 1.05), clampf(pitch, -0.42, 0.42))
		elif not _lk_on: goal = _lk_off * 0.4                          # просто отводит взгляд
		# плавный поворот: критически демпфированная пружина (~0,25 с)
		var w0 := 9.0
		_lk_v += ((goal - _lk) * w0 * w0 - _lk_v * 2.0 * w0) * minf(dt, 0.05)
		_lk += _lk_v * minf(dt, 0.05)
		return _lk
	## Клипы мокапа (JSON из tools/mocap/retarget.py): повороты костей — кватернионы в виде, который принимает _wr
	static var _mocap := {}
	var _mc_phase := 0.0
	var _idle_ph := -1.0
	var _mc_prev := Vector3.ZERO
	static func _mocap_clip(nm: String) -> Dictionary:
		if _mocap.has(nm): return _mocap[nm]
		if nm.ends_with("_mirror"):                                     # зеркальный клип: левая и правая стороны меняются местами
			var src := _mocap_clip(nm.trim_suffix("_mirror"))
			if src.is_empty(): _mocap[nm] = {}; return {}
			var bones: Array = src.bones; var idx := {}
			for k in bones.size(): idx[bones[k]] = k
			var frs: Array = []
			for fr in src.frames:
				var qs: Array = []
				for k in bones.size():
					var bn: String = bones[k]
					var mb := bn.replace(".L", ".#").replace(".R", ".L").replace(".#", ".R")
					var q: Quaternion = fr[idx.get(mb, k)]
					qs.append(Quaternion(q.x, -q.y, -q.z, q.w))               # отражение относительно плоскости симметрии тела (x → −x)
				frs.append(qs)
			var xz: Array = []
			for v in src.get("root_xz", []): xz.append([-float(v[0]), float(v[1])])
			var dm := src.duplicate(); dm.frames = frs; dm.root_xz = xz
			_mocap[nm] = dm; return dm
		var path := "res://assets/anim/%s.json" % nm
		var d := {}
		if FileAccess.file_exists(path):
			var js = JSON.parse_string(FileAccess.get_file_as_string(path))
			if js is Dictionary:
				var frs: Array = []
				for fr in js.frames:
					var qs: Array = []
					for q in fr: qs.append(Quaternion(float(q[0]), float(q[1]), float(q[2]), float(q[3])).normalized())
					frs.append(qs)
				d = {"bones": js.bones, "frames": frs, "root_y": js.root_y, "root_xz": js.get("root_xz", []), "stride": float(js.stride), "dur": float(js.dur)}
		_mocap[nm] = d
		return d
	## Ноша двумя руками перед собой: плечи чуть вперёд и в стороны, предплечья горизонтально, ладони обхватывают бока груза
	func _carry_arm(sd: String, sg: float, dt: float) -> void:
		_wr("upperarm." + sd, _e(-0.42, 0.0, sg * 0.20)); _wr("forearm." + sd, _e(-1.05))
		_wr("hand." + sd, _e(0.15, 0.0, -sg * 0.35)); _fingers_to(sd, 0.55, dt)
	## Гаечный ключ в правой руке при работе (крепится к кости кисти, рукоять поперёк ладони — под сжатые пальцы)
	var tool_node: Node3D = null
	func _tool(on: bool) -> void:
		if tool_node == null:
			if not on: return
			var ba := BoneAttachment3D.new(); ba.bone_name = "hand.R"; skel.add_child(ba)
			var inv := skel.get_bone_global_rest(bi["hand.R"]).basis.orthonormalized().inverse()
			var m := StandardMaterial3D.new(); m.albedo_color = Color(0.72, 0.73, 0.75); m.metallic = 0.85; m.roughness = 0.35
			var root := Node3D.new(); ba.add_child(root)
			root.transform = Transform3D(inv, inv * Vector3(0.018, -0.072, 0.0))
			var h := MeshInstance3D.new(); var hb := BoxMesh.new(); hb.size = Vector3(0.012, 0.024, 0.20); hb.material = m; h.mesh = hb; h.position = Vector3(0, 0, 0.03); root.add_child(h)
			var hd := MeshInstance3D.new(); var cm := CylinderMesh.new(); cm.top_radius = 0.024; cm.bottom_radius = 0.024; cm.height = 0.014; cm.material = m
			hd.mesh = cm; hd.rotation = Vector3(0, 0, PI / 2); hd.position = Vector3(0, 0, 0.145); root.add_child(hd)
			tool_node = ba
		tool_node.visible = on
	## Снаряжение сварщика: электрододержатель с электродом в правой руке, щиток на каске (тёмная пластина со светофильтром),
	## дуга — мерцающий голубовато-белый свет у кончика электрода, искры и дымок от шва
	var weld_node: Node3D = null
	var weld_hold: Node3D = null
	var weld_tip: Node3D = null
	var weld_mask: Node3D = null
	var weld_light: OmniLight3D = null
	var _spark_t := 0.0
	func _weld_gear(on: bool, dt: float) -> void:
		if weld_node == null:
			if not on: return
			var ba := BoneAttachment3D.new(); ba.bone_name = "hand.R"; skel.add_child(ba)
			var inv := skel.get_bone_global_rest(bi["hand.R"]).basis.orthonormalized().inverse()
			var root := Node3D.new(); ba.add_child(root); root.transform = Transform3D(inv, inv * Vector3(0.018, -0.072, 0.0))
			var blk := StandardMaterial3D.new(); blk.albedo_color = Color(0.05, 0.05, 0.055); blk.roughness = 0.55
			var cu := StandardMaterial3D.new(); cu.albedo_color = Color(0.62, 0.45, 0.3); cu.metallic = 0.85; cu.roughness = 0.4
			weld_hold = Node3D.new(); root.add_child(weld_hold); root = weld_hold                  # держатель направляется к шву (см. ниже)
			var h := MeshInstance3D.new(); var hc := CylinderMesh.new(); hc.top_radius = 0.016; hc.bottom_radius = 0.02; hc.height = 0.19; hc.material = blk
			h.mesh = hc; h.rotation = Vector3(PI / 2, 0, 0); h.position = Vector3(0, 0, 0.02); root.add_child(h)          # рукоять в кулаке
			var j := MeshInstance3D.new(); var jb := BoxMesh.new(); jb.size = Vector3(0.026, 0.032, 0.06); jb.material = cu; j.mesh = jb; j.position = Vector3(0, 0, 0.14); root.add_child(j)
			var ed := Vector3(0, -0.5, 0.87).normalized()                                 # электрод зажат под 30° вниз
			var e := MeshInstance3D.new(); var ec := CylinderMesh.new(); ec.top_radius = 0.0022; ec.bottom_radius = 0.0022; ec.height = 0.25
			var em := StandardMaterial3D.new(); em.albedo_color = Color(0.5, 0.48, 0.44); em.metallic = 0.6; em.roughness = 0.5; ec.material = em
			e.mesh = ec; e.transform = Transform3D(Basis(Quaternion(Vector3.UP, ed)), Vector3(0, 0, 0.16) + ed * 0.125); root.add_child(e)
			weld_tip = Node3D.new(); weld_tip.position = Vector3(0, 0, 0.16) + ed * 0.25; root.add_child(weld_tip)
			weld_light = OmniLight3D.new(); weld_light.light_color = Color(0.78, 0.86, 1.0); weld_light.omni_range = 7.0; weld_light.shadow_enabled = false
			weld_tip.add_child(weld_light)
			weld_node = ba
			if head_node != null:   # щиток опущен на лицо: верх — впереди козырька каски, низ — у подбородка (начало координат головы — линия зрачков)
				weld_mask = Node3D.new(); head_node.add_child(weld_mask)
				var sh := MeshInstance3D.new(); var sb := BoxMesh.new(); sb.size = Vector3(0.23, 0.25, 0.012); sb.material = blk
				sh.mesh = sb; sh.position = Vector3(0, -0.055, 0.155); sh.rotation.x = 0.2; weld_mask.add_child(sh)
				var gl := MeshInstance3D.new(); var gb := BoxMesh.new(); gb.size = Vector3(0.11, 0.05, 0.004)
				var gm := StandardMaterial3D.new(); gm.albedo_color = Color(0.04, 0.1, 0.05); gm.metallic = 0.3; gm.roughness = 0.08; gb.material = gm
				gl.mesh = gb; gl.position = Vector3(0, 0.06, 0.008); sh.add_child(gl)                 # светофильтр на уровне глаз
		weld_node.visible = on; weld_light.visible = on
		if weld_mask != null: weld_mask.visible = on
		if not on: return
		var fw: Vector3 = global_transform.basis.z; fw.y = 0.0
		weld_hold.global_basis = Basis.looking_at(-(fw.normalized() * 0.93 + Vector3.DOWN * 0.36).normalized(), Vector3.UP)   # держатель — вперёд и чуть вниз, к шву
		weld_light.light_energy = randf_range(1.2, 4.5)                                 # дуга мерцает
		_spark_t -= dt
		if _spark_t <= 0.0 and G.world != null and G.world.get("fx") != null:
			_spark_t = 0.07
			G.world.fx.spark(weld_tip.global_position)
			if randf() < 0.12: G.world.fx.exhaust(weld_tip.global_position + Vector3(0, 0.1, 0), 0.25, Color(0.72, 0.72, 0.7))   # сварочный дымок
	## Мимика: моргание, рот при разговоре, взгляд. Формы «blink» и «jaw» и глазные яблоки приходят из головы (tools/blender/heads_game.py).
	var face_bs: Array = []
	var mouth_open := 0.0       # 0..1 — насколько открыт рот (еда, питьё); задаёт поза за столом
	var chew_t := 0.0           # сколько ещё секунд жевать
	var eyes: Array = []
	var blink_t := 2.0
	var jaw_v := 0.0
	var gaze := Vector2.ZERO
	var gaze_goal := Vector2.ZERO
	var gaze_t := 0.0
	var face_clock := 0.0
	static var face_test := ""      # отладка (--face=blink|talk|look): застывшее выражение для снимка
	func _face_anim(dt: float) -> void:
		if face_bs.is_empty() and eyes.is_empty(): return
		var cam0 := get_viewport().get_camera_3d() if is_inside_tree() else null
		if face_test == "" and (not is_visible_in_tree() or (cam0 != null and global_position.distance_to(cam0.global_position) > 35.0)): return    # издалека мимика не видна — не считаем
		face_clock += dt
		var bv := 0.0
		blink_t -= dt
		if blink_t < 0.0:                                   # моргание: 0,16 с, раз в 2–5,5 с, иногда двойное
			var ph := -blink_t / 0.16
			if ph >= 1.0: blink_t = 0.22 if randf() < 0.12 else randf_range(2.2, 5.5)
			else: bv = sin(ph * PI)
		var jt := 0.0
		if int(Staff.talk_until.get(G.staff.short(person), 0)) > Staff.now_ms():     # говорит: рот открывается в такт слогам
			jt = 0.10 + 0.40 * absf(sin(face_clock * 9.5)) * (0.55 + 0.45 * sin(face_clock * 2.3 + 1.0))
		if mouth_open > 0.0: jt = maxf(jt, mouth_open)                                            # рот навстречу ложке, стакану, хлебу
		elif chew_t > 0.0:                                                                         # жевание: рот почти закрыт, ритм ~1,6 Гц
			chew_t -= dt; jt = maxf(jt, 0.04 + 0.10 * absf(sin(face_clock * 5.0)))
		jaw_v = lerpf(jaw_v, jt, minf(1.0, dt * 16.0))
		var goal := gaze_goal; var cam := get_viewport().get_camera_3d() if is_inside_tree() else null
		var on_cam := false
		if cam != null and head_node != null:               # взгляд на наблюдателя, если он близко и перед лицом; иначе глаза «гуляют»
			var l: Vector3 = head_node.global_transform.affine_inverse() * cam.global_position
			if l.z > 0.15 and global_position.distance_to(cam.global_position) < 7.0:
				var yaw := atan2(l.x, l.z); var pitch := -atan2(l.y, Vector2(l.x, l.z).length())
				if absf(yaw) < 0.55 and absf(pitch) < 0.35: goal = Vector2(yaw, pitch); on_cam = true
		if not on_cam and _talk_tgt != null and is_instance_valid(_talk_tgt) and head_node != null:   # в беседе глаза — на лицо собеседника
			var lt: Vector3 = head_node.global_transform.affine_inverse() * (_talk_tgt.global_position + Vector3(0, 1.6, 0))
			if lt.z > 0.15:
				var yw2 := atan2(lt.x, lt.z); var pt2 := -atan2(lt.y, Vector2(lt.x, lt.z).length())
				if absf(yw2) < 0.6 and absf(pt2) < 0.4: goal = Vector2(yw2, pt2); on_cam = true
		gaze_t -= dt
		if gaze_t < 0.0:
			var old_g := gaze_goal
			gaze_goal = Vector2(randf_range(-0.22, 0.22), randf_range(-0.07, 0.07)) if randf() < 0.7 else Vector2.ZERO; gaze_t = randf_range(0.8, 3.2)
			if on_cam and randf() < 0.5: gaze_t = randf_range(1.5, 4.0)
			if (gaze_goal - old_g).length() > 0.25 and blink_t > 0.3 and randf() < 0.6: blink_t = 0.0   # большой перевод взгляда — с морганием
		if on_cam and fmod(face_clock, 7.0) > 5.2: goal = gaze_goal      # время от времени отводит взгляд
		gaze = gaze.lerp(goal, minf(1.0, dt * 12.0))
		match face_test:
			"blink": bv = 1.0
			"talk": jaw_v = 0.55
			"look": gaze = Vector2(0.32, 0.0); jaw_v = 0.25
		if G.world != null and G.world.args.has("facehd"): bv = 0.05 + 0.95 * bv   # опытный вид: веко в покое чуть опущено
		if G.world != null and G.world.args.has("noblink"): bv = 0.0            # портретная съёмка: глаза открыты
		if Staff.head_id(person) in LASH_ON: bv = 0.1 + 0.9 * bv               # верхнее веко чуть прикрывает радужку
		for ln in lash_nodes: (ln as Node3D).visible = bv < 0.45                 # 3D-ресницы: при моргании скрыты
		for fb in face_bs:
			var mi: MeshInstance3D = fb[0]
			if int(fb[1]) >= 0 and absf(mi.get_blend_shape_value(int(fb[1])) - bv) > 0.004: mi.set_blend_shape_value(int(fb[1]), bv)
			if int(fb[2]) >= 0 and absf(mi.get_blend_shape_value(int(fb[2])) - jaw_v) > 0.004: mi.set_blend_shape_value(int(fb[2]), jaw_v)
		for e in eyes:
			var en: MeshInstance3D = e[0]
			en.transform.basis = (e[1] as Basis) * Basis.from_euler(Vector3(clampf(gaze.y, -0.25, 0.25), clampf(gaze.x, -0.42, 0.42), 0.0))
	func _apron() -> StandardMaterial3D:
		var m := StandardMaterial3D.new(); m.albedo_color = Color(0.85, 0.2, 0.25); return m
	func _cap(mat: Material, r: float, h: float) -> MeshInstance3D:
		var mi := MeshInstance3D.new(); var c := CapsuleMesh.new(); c.radius = r; c.height = h; c.radial_segments = 10; c.rings = 3; c.material = mat; mi.mesh = c; return mi
	## В помещении (столовая, диспетчерская, городок) каску снимают; табличку с именем можно скрыть для снимков
	var helmet_mats: Array = []
	# ---- мужские стрижки MakeHuman (CC0): видны без каски, подогнаны под череп персонажа
	var haircut: Node3D = null
	const HAIR_REF := {"half_w": 0.0762, "top": 0.1189, "back": 0.1183}      # опорные размеры головы MakeHuman (hair_ref.json)
	const HAIR_REF_F := {"half_w": 0.0811, "top": 0.1234, "back": 0.1041}    # женская голова MakeHuman (hair_ref_f.json)
	const HAIR_F_BY_STYLE := {"long_wavy": "long01", "bob_long": "bob02", "long": "long01", "bob": "bob02"}
	## Женская причёска из прядей MakeHuman (CC0): длинные волосы, каре — по описанию сотрудницы; садится по своду черепа
	## модели головы, пряди с прозрачными краями, та же физика прядей (ветер, инерция, отталкивание от шеи и спины).
	## Исходные волосы модели головы (сплошная оболочка с лентами) скрываются.
	## Подгонка причёски под описание: длинные (long01 у MakeHuman — до поясницы) сжимаются по длине ниже ушей до середины спины
	## (кончики прядей с прозрачными концами сохраняются); у каре (bob02) убирается чёлка перед лицом ниже линии роста волос.
	## xf — из осей сетки в оси головы (+Y вверх, +Z — лицо, начало — линия зрачков).
	static func _reshape_hair(src: Mesh, xf: Transform3D, style: String) -> Mesh:
		var am := ArrayMesh.new(); var inv := xf.affine_inverse()
		for si in src.get_surface_count():
			var arr: Array = src.surface_get_arrays(si)
			var vv: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
			if style == "long01":
				for i in vv.size():
					var h := xf * vv[i]
					if h.y < -0.12: h.y = -0.12 + (h.y + 0.12) * 0.55
					vv[i] = inv * h
				arr[Mesh.ARRAY_VERTEX] = vv
			elif style == "bob02" and arr[Mesh.ARRAY_INDEX] != null:
				var src_i: PackedInt32Array = arr[Mesh.ARRAY_INDEX]; var out := PackedInt32Array()
				for t in range(0, src_i.size(), 3):
					var a := xf * vv[src_i[t]]; var b := xf * vv[src_i[t + 1]]; var c := xf * vv[src_i[t + 2]]
					var cz := (a.z + b.z + c.z) / 3.0; var cy := (a.y + b.y + c.y) / 3.0
					var cx := absf((a.x + b.x + c.x) / 3.0)
					if cz > 0.045 and cy < 0.075: continue                 # чёлка перед лицом
					if cz > 0.015 and cy < 0.06 and cx < 0.078: continue    # пряди сбоку по щекам (лицо открыто)
					out.append(src_i[t]); out.append(src_i[t + 1]); out.append(src_i[t + 2])
				arr[Mesh.ARRAY_INDEX] = out
			am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
			am.surface_set_material(si, src.surface_get_material(si))
		return am
	var hair_f: Node3D = null
	func _hair_female() -> void:
		if head_node == null or hair_f != null: return
		var nm: String = HAIR_F_BY_STYLE.get(str(person.get("hair_style", "")), "")
		if nm == "" or not ResourceLoader.exists("res://assets/hair/%s.glb" % nm): return
		_hair_len = 0.84 if nm.begins_with("long") else 0.24
		if Staff.head_id(person) in LASH_ON: _hair_len = 1.0                       # длинные волосы ниже плеч
		var hc: Node3D = (load("res://assets/hair/%s.glb" % nm) as PackedScene).instantiate()
		var hw := 0.0; var top := 0.0; var back := 0.0
		for mi in head_node.find_children("skull*", "MeshInstance3D", true, false):
			var xf: Transform3D = head_node.global_transform.affine_inverse() * (mi as MeshInstance3D).global_transform
			for si in (mi as MeshInstance3D).mesh.get_surface_count():
				for q in (mi as MeshInstance3D).mesh.surface_get_arrays(si)[Mesh.ARRAY_VERTEX]:
					var w: Vector3 = xf * q
					if w.y > 0.04: hw = maxf(hw, absf(w.x))
					top = maxf(top, w.y)
					if w.y > -0.02: back = maxf(back, -w.z)
		if hw > 0.03 and top > 0.05 and back > 0.05:
			hc.scale = Vector3(hw / HAIR_REF_F.half_w, top / HAIR_REF_F.top, back / HAIR_REF_F.back) * 1.03
		var vol: float = HAIR_VOLUME.get(Staff.head_id(person), 1.0)
		if vol > 1.0: hc.scale *= Vector3(vol, 1.0 + (vol - 1.0) * 0.4, vol)          # пышнее: объём в стороны и назад, макушка — чуть
		var hair_c: Color = person.get("hair", Color(0.2, 0.14, 0.09))
		var old_hair: Array = hair_mi.duplicate(); hair_mi.clear()
		for h in old_hair: (h as MeshInstance3D).visible = false                 # ленты волос модели головы
		for mi2: MeshInstance3D in head_node.find_children("*", "MeshInstance3D", true, false):
			if String(mi2.name).begins_with("hair_shell"): mi2.visible = false     # сплошная оболочка волос
		for hm in hc.find_children("*", "MeshInstance3D", true, false):
			var m3 := hm as MeshInstance3D
			var tex: Texture2D = null
			var sm0: Material = m3.mesh.surface_get_material(0)
			if sm0 is StandardMaterial3D: tex = (sm0 as StandardMaterial3D).albedo_texture
			var sp := "res://assets/hair/%s_strands.png" % nm            # прядевая текстура 4K (без запечённой светотени), если есть
			var strand_tex: Texture2D = load(sp) as Texture2D if ResourceLoader.exists(sp) else null
			if strand_tex != null: tex = strand_tex
			var xf := hc.transform; var n: Node = m3
			var chain := Transform3D.IDENTITY
			while n != null and n != hc:
				if n is Node3D: chain = (n as Node3D).transform * chain
				n = n.get_parent()
			m3.mesh = _hair_strands(_reshape_hair(m3.mesh, xf * chain, nm))
			var hsm := ShaderMaterial.new(); hsm.shader = HAIR_SH
			hsm.set_shader_parameter("hair_color", hair_c); hsm.set_shader_parameter("rough", 0.55)
			hsm.set_shader_parameter("amp", 1.0); hsm.set_shader_parameter("hair_len", _hair_len)   # физика на максимуме: полный размах
			if tex:
				hsm.set_shader_parameter("hair_tex", tex); hsm.set_shader_parameter("use_tex", 1.0)
				hsm.set_shader_parameter("tex_lum", 0.5 if strand_tex != null else 0.3)   # прядевая текстура — средняя яркость 0,5
				_hair_fringe(hsm)
			if vol > 1.0:                                                       # мягкие волны, ровный тон, тёмные корни, блеск — не «солома»
				for hp_m in [hsm, hsm.next_pass]:
					if hp_m is ShaderMaterial:
						var hq := hp_m as ShaderMaterial
						hq.set_shader_parameter("wave", 0.012); hq.set_shader_parameter("tex_con", 0.45)
						hq.set_shader_parameter("root_dark", 0.35); hq.set_shader_parameter("sheen", 1.0)
			m3.material_override = hsm; m3.set_instance_shader_parameter("phase", randf() * 20.0)
			m3.visibility_range_end = 60.0
			if Staff.head_id(person) in LASH_ON: m3.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF   # без тени волос на щеке (тёмное пятно у челюсти на фото нет)
			hair_mi.append(m3)
			if vol > 1.0:                                                       # второй слой прядей поверх: густые волосы без просветов
				var l2 := MeshInstance3D.new(); l2.mesh = m3.mesh; l2.transform = m3.transform
				l2.scale *= Vector3(1.035, 1.012, 1.035); l2.material_override = hsm
				l2.set_instance_shader_parameter("phase", randf() * 20.0); l2.visibility_range_end = 60.0
				m3.get_parent().add_child(l2); hair_mi.append(l2)
		head_node.add_child(hc); hair_f = hc
		if helmet_shown: _trim_under_helmet(hc, true)
	const HAIR_BY_STYLE := {"short_textured": "short01", "very_short_receding": "short01", "side_combed": "short03", "buzz": "short01",
		"crew": "short01", "short_fringe": "short02", "receding": "short01"}
	func _haircut_attach(show: bool) -> void:
		if head_node == null or person.get("female", false): return
		if haircut == null:
			var st := str(person.get("hair_style", ""))
			var nm: String = HAIR_BY_STYLE.get(st, ["short01", "short02", "short03"][abs(hash(str(person.get("name", "")))) % 3])
			var path := "res://assets/hair/%s.glb" % nm
			if not ResourceLoader.exists(path): return
			var hc: Node3D = (load(path) as PackedScene).instantiate()
			var hw := 0.0; var top := 0.0; var back := 0.0
			for mi in head_node.find_children("skull*", "MeshInstance3D", true, false):
				var xf: Transform3D = head_node.global_transform.affine_inverse() * (mi as MeshInstance3D).global_transform
				for si in (mi as MeshInstance3D).mesh.get_surface_count():
					var vv: PackedVector3Array = (mi as MeshInstance3D).mesh.surface_get_arrays(si)[Mesh.ARRAY_VERTEX]
					for q in vv:
						var w := xf * q
						if w.y > 0.04: hw = maxf(hw, absf(w.x))
						top = maxf(top, w.y)
						if w.y > -0.02: back = maxf(back, -w.z)
			if hw > 0.03 and top > 0.05 and back > 0.05:
				hc.scale = Vector3(hw / HAIR_REF.half_w, top / HAIR_REF.top, back / HAIR_REF.back) * 1.02   # по своду черепа (+2 % на толщину)
			var hair_c: Color = person.get("hair", Color(0.12, 0.09, 0.07))
			for hm in hc.find_children("*", "MeshInstance3D", true, false):
				for si in (hm as MeshInstance3D).mesh.get_surface_count():
					var sm0: Material = (hm as MeshInstance3D).mesh.surface_get_material(si)
					if sm0 is StandardMaterial3D:
						var m2: StandardMaterial3D = (sm0 as StandardMaterial3D).duplicate()
						m2.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR; m2.alpha_scissor_threshold = 0.35
						m2.alpha_antialiasing_mode = BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE
						m2.cull_mode = BaseMaterial3D.CULL_DISABLED; m2.roughness = 0.55; m2.metallic_specular = 0.38
						m2.anisotropy_enabled = true; m2.anisotropy = 0.5                 # мягкий блик вдоль волос
						m2.albedo_color = Color(clampf(hair_c.r / 0.28, 0.1, 2.0), clampf(hair_c.g / 0.24, 0.1, 2.0), clampf(hair_c.b / 0.21, 0.1, 2.0))
						(hm as MeshInstance3D).set_surface_override_material(si, m2)
				(hm as MeshInstance3D).visibility_range_end = 60.0
			head_node.add_child(hc); haircut = hc
		_haircut_show = show
		haircut.visible = show and not helmet_shown              # под каской стрижку не видно (обрезки прядей у висков — тёмные пятна)
		_haircut_helmet(helmet_shown)
	## Под каской — только волосы ниже её края (виски, затылок): треугольники стрижки выше края каски убираются, иначе
	## пряди чёлки проходили сквозь купол тёмной дугой. Без каски (в помещении) — стрижка целиком.
	var helmet_shown := false
	var _hc_full := {}
	var _haircut_show := true
	func _haircut_helmet(on: bool) -> void:
		if haircut != null: _trim_under_helmet(haircut, on); haircut.visible = _haircut_show and not on
		if hair_f != null: _trim_under_helmet(hair_f, on)
	func _trim_under_helmet(node: Node3D, on: bool) -> void:
		for hm in node.find_children("*", "MeshInstance3D", true, false):
			var mi3 := hm as MeshInstance3D
			if not _hc_full.has(mi3): _hc_full[mi3] = mi3.mesh
			if not on: mi3.mesh = _hc_full[mi3]; continue
			var xf := Transform3D.IDENTITY; var n: Node = mi3
			while n != null and n != head_node:
				if n is Node3D: xf = (n as Node3D).transform * xf
				n = n.get_parent()
			var full: Mesh = _hc_full[mi3]; var am := ArrayMesh.new()
			var lift: float = float(HELMET_UP.get(Staff.head_id(person), 0.0))
			if node == hair_f and Staff.head_id(person) in LASH_ON:          # длинные волосы — под каску: выше обода прижаты к голове (без обрезанных концов)
				var inv := xf.affine_inverse()
				for si in full.get_surface_count():
					var arr: Array = full.surface_get_arrays(si)
					var vv: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
					for i in vv.size():
						var v := xf * vv[i]
						var rim := 0.022 + lift + 0.013 * clampf(v.z / 0.12, -1.0, 1.0)
						if v.y > rim - 0.004:
							var k := v.y - (rim - 0.004)
							var c0 := Vector3(0.0, rim, -0.012)
							var hz := Vector2(v.x - c0.x, v.z - c0.z) * (1.0 - clampf(k / 0.05, 0.0, 1.0) * 0.12)
							v = Vector3(c0.x + hz.x, rim - 0.004 + k * 0.25, c0.z + hz.y)
						vv[i] = inv * v
					arr[Mesh.ARRAY_VERTEX] = vv
					am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
					am.surface_set_material(si, full.surface_get_material(si))
				mi3.mesh = am; continue
			for si in full.get_surface_count():
				var arr: Array = full.surface_get_arrays(si)
				var vv: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]; var src: PackedInt32Array = arr[Mesh.ARRAY_INDEX]; var out := PackedInt32Array()
				for t in range(0, src.size(), 3):
					var a := xf * vv[src[t]]; var b := xf * vv[src[t + 1]]; var c := xf * vv[src[t + 2]]
					# край каски в осях головы (каска наклонена назад на 6°): спереди ≈ +3,5 см над линией зрачков, сзади ≈ +0,9 см
					var rim := 0.022 + 0.013 * clampf((a.z + b.z + c.z) / 3.0 / 0.12, -1.0, 1.0)
					if maxf(a.y, maxf(b.y, c.y)) < rim + 0.006: out.append(src[t]); out.append(src[t + 1]); out.append(src[t + 2])
				arr[Mesh.ARRAY_INDEX] = out
				am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
				am.surface_set_material(si, full.surface_get_material(si))
			mi3.mesh = am
	func indoor() -> void:
		is_indoor = true
		helmet_shown = false
		if hair_f != null: _trim_under_helmet(hair_f, false)
		for m in helmet_mats:
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.albedo_color.a = 0.0
		if cloth_mi != null: cloth_mi.set_instance_shader_parameter("wind_k", 0.0)      # в помещении ветра нет
		for h: MeshInstance3D in hair_mi: h.set_instance_shader_parameter("wind_k", 0.0)
		_hair_natural()
	## Мужская стрижка: пряди MakeHuman по своду черепа; гладкая заготовка волос модели головы — матовая, в цвет волос (под прядями)
	func _hair_natural() -> void:
		_haircut_attach(true)                                                  # настоящая стрижка (и под каской — ниже ободка)
		# у мужских коротких стрижек зона роста волос окрашена под каску (смесь кожи и волос) — без каски она в цвет волос
		if head_node != null and not person.get("female", false) and not has_meta("hair_cap"):
			set_meta("hair_cap", true)
			var hair_c := Color(0.12, 0.09, 0.07)
			for mi2: MeshInstance3D in head_node.find_children("*", "MeshInstance3D", true, false):
				for si in mi2.mesh.get_surface_count():
					var sm0: Material = mi2.mesh.surface_get_material(si)
					if sm0 is StandardMaterial3D and String(sm0.resource_name) == "hair": hair_c = (sm0 as StandardMaterial3D).albedo_color
			if person.has("hair"): hair_c = person.hair
			for mi2: MeshInstance3D in head_node.find_children("*", "MeshInstance3D", true, false):
				for si in mi2.mesh.get_surface_count():
					var sm1: Material = mi2.get_surface_override_material(si) if mi2.get_surface_override_material(si) else mi2.mesh.surface_get_material(si)
					if sm1 is StandardMaterial3D and String(sm1.resource_name) == "scalp":
						var sc: StandardMaterial3D = (sm1 as StandardMaterial3D).duplicate(); sc.albedo_color = hair_c * 0.9; sc.albedo_color.a = 1.0; sc.roughness = 0.9
						mi2.set_surface_override_material(si, sc)
					elif sm1 is StandardMaterial3D and String(sm1.resource_name) == "hair":      # заготовка волос — матовая (не «чёрный шлем»)
						var hs_: StandardMaterial3D = (sm1 as StandardMaterial3D).duplicate(); hs_.albedo_color = hair_c * 0.85; hs_.albedo_color.a = 1.0
						hs_.roughness = 0.92; hs_.metallic_specular = 0.2; hs_.clearcoat_enabled = false
						mi2.set_surface_override_material(si, hs_)
	func _init(p: Dictionary, vest: Color, helmet: Color) -> void:
		person = p
		add_to_group("workers_all")
		var M := Kit.mats()
		var skin := StandardMaterial3D.new(); skin.albedo_color = p.get("skin", Color(0.78, 0.6, 0.48))   # цвет кожи
		var vm := StandardMaterial3D.new(); vm.albedo_color = vest
		var hm := StandardMaterial3D.new(); hm.albedo_color = helmet; hm.roughness = 0.35
		var cloth: Material = M.dark_grey
		var kind: String = Staff.uniform_kind(p)          # спецодежда по образцам заказчика
		if kind != "":
			var cm := StandardMaterial3D.new(); cm.albedo_color = Color(0.05, 0.08, 0.2) if kind == "itr" else Color(0.1, 0.14, 0.4); cm.roughness = 0.85; cloth = cm
			hm.albedo_color = Color(0.95, 0.95, 0.95) if kind == "itr" else Color(0.98, 0.45, 0.05)   # каски: ИТР — белые, рабочие — оранжевые
		var boots := StandardMaterial3D.new(); boots.albedo_color = Color(0.1, 0.08, 0.07)
		var hid: String = Staff.head_id(p)               # голова по фотографии (Blender → GLB) вместо шара
		var head_scene: PackedScene = load("res://assets/heads/%s.glb" % hid) if hid != "" and ResourceLoader.exists("res://assets/heads/%s.glb" % hid) else null
		var bpath := "res://assets/bodies/%s_%s.glb" % ["female" if p.get("female", false) else "male", "itr" if kind == "itr" else "work"]
		var outfit := str(p.get("outfit", ""))                # повседневная одежда вне смены (p.outfit = casual1…)
		if outfit != "":
			var cp := "res://assets/bodies/%s_%s.glb" % ["female" if p.get("female", false) else "male", outfit]
			if ResourceLoader.exists(cp): bpath = cp; kind = ""
		if ResourceLoader.exists(bpath) and head_scene != null:               # тело из Blender (если для сотрудника есть голова; иначе запасная фигура) со скелетом (рабочая версия); ниже — запасная фигура из примитивов
			_init_skeleton(p, load(bpath), kind, head_scene, vest, hm.albedo_color)
			return
		# корпус (покачивается при ходьбе): куртка, жилет со светоотражающими полосами, голова, каска с козырьком
		torso = Node3D.new(); torso.position = Vector3(0, 0.95, 0); add_child(torso)
		var k := Kit.new()
		var fem: bool = p.get("female", false)
		if fem and p.get("dept", "") != "canteen":   # женская фигура в рабочей одежде: куртка, светоотражающий жилет, причёска
			var hair2 := StandardMaterial3D.new(); hair2.albedo_color = p.get("hair", Color(0.15, 0.1, 0.07)); hair2.roughness = 0.5
			var bw: float = p.get("build", 1.0)   # телосложение
			_body(k, cloth, kind, true, bw, vm if kind == "" and p.get("dept", "") != "accounting" else null)
			if head_scene == null:
				k.cyl(skin, 0.045, 0.05, 0.08, Vector3(0, 0.62, 0)); k.sphere(skin, 0.105, Vector3(0, 0.75, 0), Vector3(0.92, 1.08, 1.0))
				k.sphere(hair2, 0.114, Vector3(0, 0.79, -0.015)); k.sphere(hair2, 0.07, Vector3(0, 0.7, -0.12), Vector3(0.9, 1.5, 0.8))
		elif fem:   # женская фигура: стройнее, поварская форма с фартуком, косынка, причёска
			var white := StandardMaterial3D.new(); white.albedo_color = Color(0.96, 0.96, 0.97)
			var hair := StandardMaterial3D.new(); hair.albedo_color = p.get("hair", Color(0.15, 0.1, 0.07)); hair.roughness = 0.5
			cloth = white
			_body(k, white, "", true, 1.0, null)
			k.box(_apron(), Vector3(0.24, 0.5, 0.016), Vector3(0, 0.15, 0.128))
			k.cyl(skin, 0.045, 0.05, 0.08, Vector3(0, 0.62, 0))
			k.sphere(skin, 0.105, Vector3(0, 0.75, 0), Vector3(0.92, 1.08, 1.0))
			k.sphere(hair, 0.112, Vector3(0, 0.78, -0.015), Vector3(1.0, 1.0, 1.0))
			k.sphere(white, 0.115, Vector3(0, 0.83, 0.0), Vector3(1.0, 0.55, 1.05))                       # косынка
			k.sphere(hair, 0.06, Vector3(0, 0.74, -0.12), Vector3(0.9, 1.3, 0.9))                          # хвост / пучок
		else:
			_body(k, cloth, kind, false, 1.0, vm if kind == "" else null)
			if head_scene == null:
				k.cyl(skin, 0.05, 0.06, 0.08, Vector3(0, 0.63, 0))
				k.sphere(skin, 0.115, Vector3(0, 0.76, 0), Vector3(0.95, 1.05, 1.0))
				k.sphere(hm, 0.135, Vector3(0, 0.84, 0), Vector3(1.0, 0.72, 1.08))
				k.box(hm, Vector3(0.22, 0.02, 0.1), Vector3(0, 0.79, 0.15))
			if head_scene == null and p.get("brows", false):   # чёрные прямые волосы из-под каски, тонкие брови
				var hm2 := StandardMaterial3D.new(); hm2.albedo_color = p.get("hair", Color(0.05, 0.05, 0.05))
				k.box(hm2, Vector3(0.2, 0.05, 0.04), Vector3(0, 0.79, -0.1)); k.box(hm2, Vector3(0.05, 0.012, 0.01), Vector3(-0.04, 0.785, 0.11)); k.box(hm2, Vector3(0.05, 0.012, 0.01), Vector3(0.04, 0.785, 0.11))
			if head_scene == null and p.get("beard", false):   # борода
				var bm := StandardMaterial3D.new(); bm.albedo_color = Color(0.2, 0.14, 0.1); bm.roughness = 0.95
				k.sphere(bm, 0.095, Vector3(0, 0.69, 0.05), Vector3(1.0, 0.85, 0.75)); k.box(bm, Vector3(0.16, 0.025, 0.04), Vector3(0, 0.735, 0.105))
		k.build(torso)
		if head_scene != null: _attach_head(head_scene, hm, kind != "" or not fem and p.get("dept", "") != "accounting")
		# руки: плечо с дельтовидной и двуглавой, предплечье сужается к запястью, кисть с пальцами и большим пальцем
		for sx in [-1.0, 1.0]:
			var sh := Node3D.new(); sh.position = Vector3(sx * (0.19 if fem else 0.236), 0.53, 0); torso.add_child(sh)
			var ka := Kit.new(); var ar := 0.84 if fem else 1.0
			ka.sphere(cloth, 0.054 * ar, Vector3(0, -0.018, 0), Vector3(1.0, 1.0, 1.0), 14)                                         # дельтовидная
			ka.cyl(cloth, 0.056 * ar, 0.049 * ar, 0.17, Vector3(0, -0.09, 0), Vector3.ZERO, 14)                                      # плечо, верх
			ka.cyl(cloth, 0.049 * ar, 0.043 * ar, 0.17, Vector3(0, -0.25, 0), Vector3.ZERO, 14)                                      # плечо, низ
			ka.sphere(cloth, 0.05 * ar, Vector3(0, -0.15, 0.008), Vector3(0.9, 1.5, 0.9), 12)                                       # двуглавая
			ka.build(sh)
			var el := Node3D.new(); el.position = Vector3(0, -0.33, 0); sh.add_child(el)
			var kf := Kit.new()
			kf.sphere(cloth, 0.045 * ar, Vector3.ZERO, Vector3.ONE, 12)                                                              # локоть
			kf.cyl(cloth, 0.046 * ar, 0.038 * ar, 0.15, Vector3(0, -0.085, 0), Vector3.ZERO, 14)                                     # предплечье, верх (мышечное)
			kf.cyl(cloth, 0.038 * ar, 0.03 * ar, 0.15, Vector3(0, -0.22, 0), Vector3.ZERO, 14)                                       # предплечье, низ
			var hs := 0.88 if fem else 1.0
			kf.sphere(skin, 0.036 * hs, Vector3(0, -0.345 * 1.0, 0.003), Vector3(1.0, 1.3, 0.5), 12)                                  # ладонь
			for fi in 4:                                                                                                              # пальцы: две фаланги с лёгким сгибом
				var fx := (fi - 1.5) * 0.0165 * hs; var fl := (0.05 if fi != 3 else 0.043) * hs * (1.06 if fi == 1 or fi == 2 else 1.0)
				kf.cyl(skin, 0.0082 * hs, 0.0074 * hs, fl * 0.55, Vector3(fx, -0.375 - fl * 0.27, 0.007), Vector3(0.18, 0, 0), 8)
				kf.cyl(skin, 0.0074 * hs, 0.0062 * hs, fl * 0.5, Vector3(fx, -0.375 - fl * 0.72, 0.017), Vector3(0.45, 0, 0), 8)
			kf.cyl(skin, 0.0105 * hs, 0.008 * hs, 0.04 * hs, Vector3(-sx * 0.031 * hs, -0.345, 0.014), Vector3(0.5, 0, sx * 0.5), 8)    # большой палец
			kf.build(el)
			if kind != "":
				el.add_child(_band(0.043 * ar, 0.04, Vector3(0, -0.14, 0), _refl()))                                                 # световозвращающая полоса на рукаве
				if kind == "itr": sh.add_child(_band(0.056 * ar, 0.04, Vector3(0, -0.14, 0), _refl())); el.add_child(_band(0.034 * ar, 0.034, Vector3(0, -0.285, 0), _col(Color(0.96, 0.76, 0.05))))
			arms.append([sh, el])
		# ноги: бедро (квадрицепс), колено, голень с икрой, голеностоп; стопа — отдельный шарнир: рабочий ботинок на шнуровке с носком, подошвой и каблуком
		for sx in [-1.0, 1.0]:
			var hip := Node3D.new(); hip.position = Vector3(sx * (0.112 if fem else 0.1), 0.93, 0); add_child(hip)
			var kt := Kit.new(); var lr := 0.92 if fem else 1.0
			kt.cyl(cloth, 0.092 * lr, 0.074 * lr, 0.23, Vector3(0, -0.115, 0), Vector3.ZERO, 14)                                    # бедро, верх
			kt.cyl(cloth, 0.074 * lr, 0.06 * lr, 0.23, Vector3(0, -0.335, 0), Vector3.ZERO, 14)                                     # бедро, низ
			kt.build(hip)
			var kn := Node3D.new(); kn.position = Vector3(0, -0.45, 0); hip.add_child(kn)
			var ks := Kit.new()
			ks.sphere(cloth, 0.062 * lr, Vector3.ZERO, Vector3.ONE, 12)                                                              # колено
			ks.cyl(cloth, 0.058 * lr, 0.044 * lr, 0.2, Vector3(0, -0.1, 0), Vector3.ZERO, 14)                                        # голень, верх
			ks.cyl(cloth, 0.044 * lr, 0.038 * lr, 0.23, Vector3(0, -0.31, 0), Vector3.ZERO, 14)                                      # голень, низ
			ks.sphere(cloth, 0.052 * lr, Vector3(0, -0.12, -0.022), Vector3(0.95, 1.5, 0.95), 12)                                    # икра
			if kind != "": ks.box(_col(Color(0.03, 0.09, 0.07) if kind == "itr" else Color(0.05, 0.07, 0.24)), Vector3(0.09, 0.13, 0.012), Vector3(0, -0.03, 0.062))   # наколенник
			ks.build(kn)
			if kind != "":
				kn.add_child(_band(0.048 * lr, 0.045, Vector3(0, -0.25, 0), _refl()))                                                # полосы на брюках ниже колена
				if kind == "itr": kn.add_child(_band(0.048 * lr, 0.045, Vector3(0, -0.34, 0), _refl()))
			var ft := Node3D.new(); ft.position = Vector3(0, -0.43, 0); kn.add_child(ft); ft.rotation.y = 0.0
			var kb := Kit.new(); var fs := 0.9 if fem else 1.0
			kb.cyl(boots, 0.052 * fs, 0.049 * fs, 0.15, Vector3(0, 0.03, -0.004), Vector3.ZERO, 14)                                 # голенище поверх штанины
			kb.cyl(cloth, 0.05 * fs, 0.05 * fs, 0.012, Vector3(0, 0.1, -0.004), Vector3.ZERO, 14)
			kb.sphere(boots, 0.05 * fs, Vector3(0, -0.04, 0.062), Vector3(1.0, 0.82, 2.05), 14)                                      # подъём и носок
			kb.sphere(boots, 0.044 * fs, Vector3(0, -0.03, 0.15 * fs), Vector3(1.05, 0.72, 1.15), 12)                                # защитный носок
			kb.sphere(boots, 0.048 * fs, Vector3(0, -0.05, -0.03), Vector3(1.0, 0.8, 1.1), 12)                                       # пятка
			kb.box(M.rubber, Vector3(0.094 * fs, 0.022, 0.225 * fs), Vector3(0, -0.092, 0.05 * fs))                                   # подошва с протектором
			kb.box(M.rubber, Vector3(0.1 * fs, 0.03, 0.06), Vector3(0, -0.086, -0.045))                                              # каблук
			for li in 3: kb.box(M.chrome, Vector3(0.05 * fs, 0.006, 0.008), Vector3(0, 0.008 + li * 0.026, 0.047 + li * 0.002), Vector3(-0.3, 0, 0))   # шнуровка
			kb.build(ft)
			feet.append(ft)
			legs.append(hip); shins.append(kn)
		var nm := Label3D.new(); nm.text = "%s\n%s" % [G.staff.short(p), p.position]; nm.pixel_size = 0.003; nm.font_size = 48
		nm.billboard = BaseMaterial3D.BILLBOARD_ENABLED; nm.position = Vector3(0, 2.15, 0); nm.outline_size = 6; nm.visibility_range_end = 35.0; add_child(nm)
		if not p.get("female", false): torso.scale = Vector3(p.get("build", 1.0), 1.0, p.get("build", 1.0))   # телосложение
		gait = Staff.pose(p)
		torso.rotation.x = gait.lean                                   # осанка: наклон корпуса, сутулость, перекос плеч
		for i2 in 2:
			arms[i2][0].rotation.x = gait.slouch * 0.35; arms[i2][0].rotation.z = (1.0 if i2 == 1 else -1.0) * gait.arms_out
		if head_node != null: head_node.rotation = Vector3(gait.head_pitch, 0.0, gait.head_roll)
		var hf: float = float(Staff.height_cm(p)) / 186.0           # модель до верха головы ≈ 186 см; рост задан в сантиметрах
		var wf := 1.0 + (hf - 1.0) * 0.35
		scale = Vector3(wf, hf, wf)
	func hold(mesh: Mesh) -> void:
		if carry: carry.queue_free(); carry = null
		if mesh:
			carry = MeshInstance3D.new(); carry.mesh = mesh; carry.position = Vector3(0, 1.0, 0.32); add_child(carry)
	func _process(dt: float) -> void:
		if G.fixed_dt > 0.0: dt = G.fixed_dt                    # пошаговая съёмка анимации: ровный шаг
		_mute_t -= dt
		if _mute_t <= 0.0 and not figures:                      # инструмент в руках и одежда появляются позже фигуры
			_mute_t = 0.7
			_mute()
		if not is_visible_in_tree(): return                      # скрытая фигура (в кабине, в здании) не анимируется
		if not walking and seat.is_empty() and lad.is_empty() and not climbing and pose_test != "jump": position = on_ground(position)   # стоит — на покрытии, не в нём
		if _turning:                                                       # плавный поворот: не быстрее ~290°/с, к концу — замедление
			var dA := angle_difference(rotation.y, _yaw_goal)
			var fem_t: bool = person.get("female", false)
			rotation.y += clampf(dA * minf(1.0, dt * (5.5 if fem_t else 7.0)), -(4.0 if fem_t else 5.0) * dt, (4.0 if fem_t else 5.0) * dt)
			if not walking and absf(dA) < 0.003: rotation.y = _yaw_goal; _turning = false
		var cam_ := get_viewport().get_camera_3d()
		if cam_ != null and global_position.distance_squared_to(cam_.global_position) > 14400.0: return    # дальше 120 м движения конечностей не видны
		if skel != null:
			_process_skel(dt)
			if bag != null: _bag_update(dt)
			if neck_ring != null: _neck_ring_update()
			return
		if not seat.is_empty():
			_sit_simple(dt); return
		if gait.is_empty(): return
		var g := gait
		t += dt * ((6.0 + 2.4 * float(g.cadence)) if walking else 1.5)
		var fem: bool = person.get("female", false)
		if walking:
			var tw := sin(t) * float(g.twist)
			for i in 2:
				var sd := -1.0 if i == 0 else 1.0                                  # сторона тела (i=0 — левая)
				var ph := t + i * PI
				var asy := float(g.asym) if i == 0 else 2.0 - float(g.asym)         # у человека правый и левый шаг чуть различаются
				legs[i].rotation.x = sin(ph) * float(g.stride) * asy + 0.03
				legs[i].rotation.y = lerpf(legs[i].rotation.y, sd * float(g.foot_turn) * 0.5 + tw * 0.4, minf(1.0, dt * 8.0))   # стопы развёрнуты наружу, таз поворачивается
				legs[i].rotation.z = lerpf(legs[i].rotation.z, -sd * 0.025 * (1.0 + 0.5 * float(fem)), minf(1.0, dt * 8.0)) # бёдра сходятся к линии шага
				shins[i].rotation.x = maxf(0.0, -sin(ph + 0.9)) * float(g.knee) + 0.04  # колено сгибается при выносе ноги
				var sp := sin(ph)
				feet[i].rotation.x = sp * (0.42 if sp < 0.0 else 0.62) - shins[i].rotation.x * 0.45   # пятка → перекат → отталкивание носком
				arms[i][0].rotation.x = -sin(ph) * float(g.swing) * (1.1 if i == 1 else 0.95) + float(g.slouch) * 0.35   # руки в противофазе ногам
				arms[i][0].rotation.z = -sd * (float(g.arms_out) + 0.03 * absf(sin(ph)))
				arms[i][1].rotation.x = -0.18 - float(g.elbow) - maxf(0.0, sin(ph)) * 0.28 * float(g.swing) * 2.0
			torso.rotation.y = -tw                                                 # плечи скручиваются против таза
			torso.rotation.z = sin(t) * float(g.sway) + float(g.sh_tilt)            # перенос веса с ноги на ногу
			torso.rotation.x = float(g.lean) + 0.035
			torso.position.x = sin(t) * float(g.sway) * 0.55
			torso.position.y = 0.95 + absf(sin(t)) * float(g.bounce) - 0.01
			if head_node != null: head_node.rotation = Vector3(float(g.head_pitch) - 0.03 - absf(sin(t)) * 0.015, tw * 0.9, float(g.head_roll) - sin(t) * float(g.sway) * 0.8)   # голова стабилизируется
		else:
			var k := minf(1.0, dt * 4.0)
			for i in 2:
				var sd := -1.0 if i == 0 else 1.0
				var off: float = 0.035 * float(g.stance) * sd                       # в покое одна нога чуть выставлена вперёд, вес на другой
				legs[i].rotation.x = lerpf(legs[i].rotation.x, off, k); legs[i].rotation.y = lerpf(legs[i].rotation.y, sd * float(g.foot_turn), k)
				legs[i].rotation.z = lerpf(legs[i].rotation.z, 0.0, k)
				shins[i].rotation.x = lerpf(shins[i].rotation.x, 0.03 + absf(off) * 0.8, k); feet[i].rotation.x = lerpf(feet[i].rotation.x, -off * 0.5, k)
			if working:   # работа инструментом: руки перед собой, ритмичные движения
				arms[0][0].rotation.x = -1.1 + sin(t * 3.0) * 0.25; arms[1][0].rotation.x = -1.0 + sin(t * 3.0 + 0.8) * 0.2
				arms[0][1].rotation.x = -0.6; arms[1][1].rotation.x = -0.7
			else:
				for i in 2:
					var sd2 := -1.0 if i == 0 else 1.0
					arms[i][0].rotation.x = lerpf(arms[i][0].rotation.x, float(g.slouch) * 0.35 + sin(t + i) * 0.02, k)
					arms[i][0].rotation.z = lerpf(arms[i][0].rotation.z, -sd2 * float(g.arms_out), k)
					arms[i][1].rotation.x = lerpf(arms[i][1].rotation.x, -0.1 - float(g.elbow) * 0.6, k)
			torso.rotation.y = lerpf(torso.rotation.y, 0.0, k)
			torso.rotation.x = lerpf(torso.rotation.x, float(g.lean), k)
			torso.rotation.z = lerpf(torso.rotation.z, float(g.sh_tilt) + sin(t * 0.4) * 0.012 + 0.012 * float(g.stance), k)   # лёгкое покачивание, вес на опорной ноге
			torso.position.x = lerpf(torso.position.x, 0.012 * float(g.stance), k)
			torso.position.y = 0.95 + sin(t) * 0.005                               # дыхание
			if head_node != null: head_node.rotation = head_node.rotation.lerp(Vector3(float(g.head_pitch), sin(t * 0.3) * 0.06, float(g.head_roll)), k)
	## Посадка запасной фигуры (без головы по фото нет и скелета): таз на сиденье, бёдра вперёд, голени вниз,
	## кисти к столу или к рулю. Без этого фигура стояла на стуле
	func _sit_simple(dt: float) -> void:
		t += dt
		var desk: bool = seat.get("table", false)
		var hip: Vector3 = seat.get("hip", Vector3(0.0, 0.07, -0.02))
		global_position = _frame() * hip - global_transform.basis * Vector3(0.0, 0.93, 0.0)
		for i in 2:
			var sd := -1.0 if i == 0 else 1.0
			legs[i].rotation = Vector3(-1.52, sd * 0.09, 0.0)
			shins[i].rotation.x = 1.48
			feet[i].rotation.x = 0.04
			arms[i][0].rotation = Vector3(-0.42 if desk else -0.75, 0.0, -sd * 0.06)
			arms[i][1].rotation.x = (-1.20 if desk else -0.60) + sin(t * 2.3 + float(i) * 2.0) * 0.03
		torso.rotation = Vector3(0.07 if desk else -0.12, 0.0, 0.0)
		torso.position = Vector3(0.0, 0.95 + sin(t) * 0.004, 0.0)
		if head_node != null:
			head_node.rotation = Vector3(0.05, sin(t * 0.3) * 0.12, 0.0)
	## Пешком к точке (1,3 м/с; с тележкой/грузом — 1,0 м/с)
	## Ходьба к точке: корпус плавно поворачивается к цели (а не разворачивается мгновенно), скорость нарастает и спадает
	## по трапеции (разгон и торможение ≈0,45 с) — вместе с плавным переходом поз старт и остановка как у живого человека.
	## Шаг по видимой поверхности: на дороге и площадке ступни на покрытии, а не в нём.
	var _yaw_goal := 0.0
	var _turning := false
	func walk_to(p: Vector3) -> void:
		var d := Vector2(p.x - position.x, p.z - position.z)
		var L := d.length()
		if L < 0.2: return
		_yaw_goal = atan2(d.x, d.y); _turning = true
		walking = true
		var a := position
		var fem_w: bool = person.get("female", false)
		var v := (0.95 if carry else 1.22) if fem_w else (1.0 if carry else 1.3)
		var ta := 0.6 if fem_w else 0.45                                   # разгон и торможение, с (у женщин — мягче)
		var T: float
		if L >= v * ta: T = L / v + ta                                     # трапеция: разгон — равномерно — торможение
		else: ta = sqrt(L / v * ta); T = 2.0 * ta; v = L / ta              # короткий путь — треугольник скорости
		var prof := func(t: float) -> float:                               # пройденная доля пути за время t
			var x: float
			if t < ta: x = 0.5 * v / ta * t * t
			elif t < T - ta: x = 0.5 * v * ta + v * (t - ta)
			else: var r := T - t; x = L - 0.5 * v / ta * r * r
			return clampf(x / L, 0.0, 1.0)
		var tw := create_tween()
		tw.tween_method(func(t: float) -> void: position = on_ground(a.lerp(p, prof.call(t))), 0.0, T, T)
		await tw.finished
		walking = false; _turning = false                                # дальше поворот задаёт вызвавший код (очередь, стул)
	## Точка (в координатах родителя) поднята на покрытие дороги/площадки, если стоит на уровне рельефа;
	## на этаже, крыльце, ступени, в кабине (выше рельефа на 0,2 м и более) высота не меняется
	func on_ground(p: Vector3) -> Vector3:
		var par := get_parent() as Node3D
		if par == null or G.world == null or G.world.get("roads") == null: return p
		var gp: Vector3 = par.global_transform * p
		var h: float = G.world.terrain.height_at(gp.x, gp.z)
		if gp.y > h + 0.2 or gp.y < h - 0.35: return p
		var gy: float = G.world.ground_at(gp.x, gp.z)
		if gp.y >= gy - 0.004: return p
		gp.y = gy
		return par.global_transform.affine_inverse() * gp
	## Проход по цепочке точек (через ворота и двери — не сквозь стены)
	func walk_path(pts: Array) -> void:
		for p in pts: await walk_to(p)
	func work(sec: float) -> void:
		working = true
		await get_tree().create_timer(sec, false).timeout
		working = false
