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
	origin = _gy(origin); bay = _gy(bay); waste_pos = _gy(waste_pos)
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

func _label(text: String, pos: Vector3, size := 0.5, col := Color.WHITE, parent: Node3D = self) -> Label3D:
	var l := Label3D.new(); l.text = text; l.pixel_size = size / 64.0; l.font_size = 64; l.modulate = col
	l.outline_size = 8; l.outline_modulate = Color(0, 0, 0, 0.8); l.billboard = BaseMaterial3D.BILLBOARD_ENABLED; l.position = pos
	parent.add_child(l); return l

## Склад ТМЦ и ГСМ: каркас, обшивка, кровля, стеллажи с ячейками по каталожным номерам, зона бочек
func _build_shed() -> void:
	var k := Kit.new(); var o := origin
	var W := 32.0; var D := 16.0; var H := 7.0
	k.box(M.grey, Vector3(W + 1, 0.2, D + 1), o + Vector3(0, 0.1, 0))                       # бетонный пол
	for x in range(-16, 17, 8):
		for z in [-8.0, 8.0]: k.box(M.steel, Vector3(0.3, H, 0.3), o + Vector3(x, H / 2, z))  # колонны
	k.box(M.grey, Vector3(W, H, 0.12), o + Vector3(0, H / 2, D / 2))                      # задняя стена
	for sx in [-1, 1]: k.box(M.grey, Vector3(0.12, H, D), o + Vector3(sx * W / 2, H / 2, 0))
	k.box(M.grey, Vector3(10.0, H, 0.12), o + Vector3(-11, H / 2, -D / 2)); k.box(M.grey, Vector3(10.0, H, 0.12), o + Vector3(11, H / 2, -D / 2))
	k.box(M.dark_grey, Vector3(12.0, 1.5, 0.12), o + Vector3(0, H - 0.75, -D / 2))           # проём ворот
	for sz in [-1, 1]: k.box(M.blue, Vector3(W + 1.2, 0.15, D / 2 + 0.8), o + Vector3(0, H + 0.6, sz * D / 4), Vector3(-sz * 0.15, 0, 0))   # двускатная кровля
	# стеллажи: 3 ряда, по 4 яруса
	for row in 3:
		var z := 5.5 - row * 4.0
		for x in range(-14, 3, 4): k.box(M.steel_light, Vector3(0.1, 3.2, 1.0), o + Vector3(x, 1.6, z))
		for lvl in 4: k.box(M.orange, Vector3(16.2, 0.08, 1.0), o + Vector3(-6, 0.25 + lvl * 0.8, z))
	k.box(M.steel, Vector3(3.0, 0.9, 1.2), o + Vector3(4, 0.45, -5.5))                       # стол комплектации
	k.build(self)
	_label("СКЛАД ТМЦ И ГСМ", o + Vector3(0, H + 1.6, -D / 2), 1.0, Color(1, 0.8, 0.2))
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
			_label(str(it.cat), s.pos + Vector3(0, 0.55, -0.55), 0.18, Color(0.9, 0.95, 1.0))
		else:
			s.pos = o + Vector3(7 + (oi % 2) * 4.5, 0.1, 5.5 - (oi / 2) * 3.4)
			s.take = s.pos + Vector3(0, 0, -1.6)
			oi += 1
			_label(it.name.replace("Масло ", "") + "\n" + it.unit, s.pos + Vector3(0, 2.0, 0), 0.22, Color(0.9, 0.95, 1.0))
		s.mm = _mm(it, false); add_child(s.mm)
		s.mm_rmu = _mm(it, true); add_child(s.mm_rmu)
		slots[key] = s

func _mm(it: Dictionary, small: bool) -> MultiMeshInstance3D:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D
	var mesh: Mesh
	if it.kind == "filter":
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
	k.box(M.grey, Vector3(26, 0.2, 18), o + Vector3(0, 0.1, 0))
	for x in range(-12, 13, 6):
		for z in [-8.5, 8.5]: k.box(M.steel, Vector3(0.35, 10, 0.35), o + Vector3(x, 5, z))
	k.box(M.grey, Vector3(26, 10, 0.12), o + Vector3(0, 5, 9)); for sx in [-1, 1]: k.box(M.grey, Vector3(0.12, 10, 18), o + Vector3(sx * 13, 5, 0))
	k.box(M.yellow, Vector3(26.5, 0.2, 18.5), o + Vector3(0, 10.2, 0))
	for x in range(-11, -3, 4): k.box(M.steel_light, Vector3(0.1, 2.4, 0.8), o + Vector3(x, 1.2, 7.5))
	for lvl in 3: k.box(M.orange, Vector3(8.2, 0.08, 0.8), o + Vector3(-7, 0.25 + lvl * 0.8, 7.5))
	k.box(M.yellow, Vector3(9, 0.05, 14), _gy(bay) + Vector3(0, 0.03, 0))                  # разметка поста ТО
	k.build(self)
	_label("Склад РМУ (выданные комплекты)", o + Vector3(-7, 2.8, 7.5), 0.35)
	_label("Пост ТО", bay + Vector3(0, 0.6, 7.5), 0.6, Color(1, 0.9, 0.3))
	rmu_point = o + Vector3(-7, 0, 6.2)
	var i := 0
	for key in slots:
		var it: Dictionary = inv.items[key]
		slots[key].rmu_pos = o + Vector3(-10.5 + (i % 8) * 1.0, 0.3 + ((i / 8) % 3) * 0.8, 7.5) if it.kind == "filter" else o + Vector3(-3 + (i % 3) * 1.1, 0.0, 6.5 - (i / 3 % 2) * 1.1)
		i += 1

## Площадка отходов: маркированные контейнеры и ёмкость отработанного масла
func _build_waste() -> void:
	var k := Kit.new(); var o := waste_pos
	k.box(M.grey, Vector3(22, 0.25, 8), o + Vector3(0, 0.12, 0))
	k.build(self)
	_label("ПЛОЩАДКА ВРЕМЕННОГО ХРАНЕНИЯ ОТХОДОВ", o + Vector3(0, 4.2, 0), 0.8, Color(1, 0.8, 0.2))

func add_container(cat: String, title: String, idx: int, col: Color, tank := false) -> void:
	var p := waste_pos + Vector3(-8.0 + idx * 4.0, 0.25, 0)
	var k := Kit.new(); var h := 1.6
	var m := StandardMaterial3D.new(); m.albedo_color = col; m.roughness = 0.6
	if tank:
		h = 2.4
		k.cyl(M.steel_light, 1.1, 1.1, h, p + Vector3(0, h / 2, 0), Vector3.ZERO, 20)
	else:
		k.box(m, Vector3(0.1, h, 2.0), p + Vector3(-1.2, h / 2, 0)); k.box(m, Vector3(0.1, h, 2.0), p + Vector3(1.2, h / 2, 0))
		k.box(m, Vector3(2.5, h, 0.1), p + Vector3(0, h / 2, 1.0)); k.box(m, Vector3(2.5, h, 0.1), p + Vector3(0, h / 2, -1.0))
		k.box(m, Vector3(2.5, 0.1, 2.0), p + Vector3(0, 0.05, 0))
	k.build(self)
	var fill := MeshInstance3D.new(); var fb := BoxMesh.new()
	fb.size = Vector3(1.8, 1.0, 1.4) if tank else Vector3(2.3, 1.0, 1.8)
	var fm := StandardMaterial3D.new(); fm.albedo_color = Color(0.1, 0.08, 0.05) if tank else Color(0.3, 0.28, 0.25); fb.material = fm
	fill.mesh = fb; fill.position = p + Vector3(0, 0.1, 0) if not tank else p + Vector3(0, 0.1, -1.2); fill.scale = Vector3(1, 0.001, 1); add_child(fill)
	var lab := _label(title, p + Vector3(0, h + 0.7, 0), 0.26)
	waste_vis[cat] = {"fill": fill, "label": lab, "h": h - 0.2, "title": title, "base": fill.position}

func update_waste(cat: String, frac: float, txt: String) -> void:
	if not waste_vis.has(cat): return
	var w: Dictionary = waste_vis[cat]
	var hh: float = maxf(0.001, clampf(frac, 0.0, 1.0) * w.h)
	w.fill.scale = Vector3(1, hh, 1); w.fill.position = w.base + Vector3(0, hh / 2.0, 0)
	w.label.text = "%s\n%s" % [w.title, txt]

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
			p = base + Vector3((i % 3) * 0.33 - 0.33, 0.19 + (i / 9) * 0.4, ((i / 3) % 3) * 0.2 - 0.2)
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
	var torso: Node3D
	var working := false
	func _col(c: Color, r := 0.8) -> StandardMaterial3D:
		var m := StandardMaterial3D.new(); m.albedo_color = c; m.roughness = r; return m
	func _refl() -> StandardMaterial3D:   # световозвращающая лента
		var m := _col(Color(0.84, 0.85, 0.86), 0.3); m.metallic = 0.25; return m
	func _band(r: float, h: float, pos: Vector3, mat: Material) -> MeshInstance3D:
		var mi := MeshInstance3D.new(); var c := CylinderMesh.new(); c.top_radius = r; c.bottom_radius = r; c.height = h; c.radial_segments = 10; c.material = mat; mi.mesh = c; mi.position = pos; return mi
	## Куртка спецодежды: ИТР — зелёная с жёлтым воротником, клапанами карманов, кокеткой на спине и поясом;
	## рабочие — синяя с оранжевой кокеткой. Световозвращающая полоса по груди и спине.
	## Женский силуэт: плечи уже, талия заметно тоньше, бёдра шире (без выраженной груди)
	func _fem_body(k: Kit, cloth: Material, w: float, d: float) -> void:
		k.box(cloth, Vector3(w * 0.96, 0.27, d * 0.96), Vector3(0, 0.455, 0))                  # грудной отдел и плечи
		k.box(cloth, Vector3(w * 0.8, 0.15, d * 0.84), Vector3(0, 0.255, 0))                   # талия
		k.box(cloth, Vector3(w * 1.12, 0.2, d * 1.08), Vector3(0, 0.08, 0))                    # бёдра
	func _uniform_torso(k: Kit, cloth: Material, kind: String, w: float, d: float, fem := false) -> void:
		if fem: _fem_body(k, cloth, w, d)
		else: k.box(cloth, Vector3(w, 0.58, d), Vector3(0, 0.3, 0)); k.box(cloth, Vector3(w + 0.02, 0.2, d + 0.02), Vector3(0, 0.07, 0))
		var st := _refl()
		if kind == "itr":
			var y := _col(Color(0.96, 0.76, 0.05))
			k.box(y, Vector3(w * 0.5, 0.05, d * 0.85), Vector3(0, 0.6, 0))                                  # воротник-стойка
			k.box(st, Vector3(w + 0.014, 0.05, d + 0.014), Vector3(0, 0.455, 0))                            # полоса по груди и спине
			k.box(y, Vector3(w + 0.008, 0.09, 0.012), Vector3(0, 0.53, -d / 2.0 - 0.002))                   # кокетка на спине
			for sx in [-1.0, 1.0]: k.box(y, Vector3(w * 0.3, 0.045, 0.012), Vector3(sx * w * 0.25, 0.4, d / 2.0 + 0.003))   # клапаны карманов
			k.box(y, Vector3(w + 0.03, 0.05, d + 0.03), Vector3(0, -0.01, 0))                               # пояс куртки
		else:
			var o := _col(Color(0.98, 0.42, 0.03))
			k.box(o, Vector3(w + 0.012, 0.11, d + 0.012), Vector3(0, 0.535, 0))                             # оранжевая кокетка
			k.box(st, Vector3(w + 0.016, 0.045, d + 0.016), Vector3(0, 0.457, 0))                           # полоса под кокеткой
			k.box(cloth, Vector3(w * 0.5, 0.04, d * 0.85), Vector3(0, 0.605, 0))                            # отложной воротник
	func _apron() -> StandardMaterial3D:
		var m := StandardMaterial3D.new(); m.albedo_color = Color(0.85, 0.2, 0.25); return m
	func _cap(mat: Material, r: float, h: float) -> MeshInstance3D:
		var mi := MeshInstance3D.new(); var c := CapsuleMesh.new(); c.radius = r; c.height = h; c.radial_segments = 10; c.rings = 3; c.material = mat; mi.mesh = c; return mi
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
			var cm := StandardMaterial3D.new(); cm.albedo_color = Color(0.05, 0.2, 0.15) if kind == "itr" else Color(0.07, 0.09, 0.24); cm.roughness = 0.85; cloth = cm
			hm.albedo_color = Color(0.95, 0.95, 0.95) if kind == "itr" else Color(0.98, 0.45, 0.05)   # каски: ИТР — белые, рабочие — оранжевые
		var boots := StandardMaterial3D.new(); boots.albedo_color = Color(0.1, 0.08, 0.07)
		# корпус (покачивается при ходьбе): куртка, жилет со светоотражающими полосами, голова, каска с козырьком
		torso = Node3D.new(); torso.position = Vector3(0, 0.95, 0); add_child(torso)
		var k := Kit.new()
		var fem: bool = p.get("female", false)
		if fem and p.get("dept", "") != "canteen":   # женская фигура в рабочей одежде: куртка, светоотражающий жилет, причёска
			var hair2 := StandardMaterial3D.new(); hair2.albedo_color = p.get("hair", Color(0.15, 0.1, 0.07)); hair2.roughness = 0.5
			var bw: float = p.get("build", 1.0)   # телосложение
			if kind != "":
				_uniform_torso(k, cloth, kind, 0.34 * bw, 0.21 * bw, true)
				k.sphere(hm, 0.128, Vector3(0, 0.83, 0), Vector3(1.0, 0.7, 1.08)); k.box(hm, Vector3(0.2, 0.02, 0.09), Vector3(0, 0.785, 0.14))   # на рабочем месте все в касках
			else:
				_fem_body(k, cloth, 0.34 * bw, 0.21 * bw); k.box(vm, Vector3(0.33 * bw, 0.3, 0.215 * bw), Vector3(0, 0.45, 0))
				if p.get("dept", "") != "accounting":   # у офисной одежды нет светоотражающих полос
					k.box(M.white, Vector3(0.38 * bw, 0.04, 0.24 * bw + 0.01), Vector3(0, 0.22, 0)); k.box(M.white, Vector3(0.38 * bw, 0.04, 0.24 * bw + 0.01), Vector3(0, 0.37, 0))
			k.cyl(skin, 0.045, 0.05, 0.08, Vector3(0, 0.62, 0)); k.sphere(skin, 0.105, Vector3(0, 0.75, 0), Vector3(0.92, 1.08, 1.0))
			k.sphere(hair2, 0.114, Vector3(0, 0.79, -0.015)); k.sphere(hair2, 0.07, Vector3(0, 0.7, -0.12), Vector3(0.9, 1.5, 0.8))
		elif fem:   # женская фигура: стройнее, поварская форма с фартуком, косынка, причёска
			var white := StandardMaterial3D.new(); white.albedo_color = Color(0.96, 0.96, 0.97)
			var hair := StandardMaterial3D.new(); hair.albedo_color = p.get("hair", Color(0.15, 0.1, 0.07)); hair.roughness = 0.5
			cloth = white
			_fem_body(k, white, 0.34, 0.21)
			k.box(_apron(), Vector3(0.3, 0.55, 0.02), Vector3(0, 0.12, 0.115))
			k.cyl(skin, 0.045, 0.05, 0.08, Vector3(0, 0.62, 0))
			k.sphere(skin, 0.105, Vector3(0, 0.75, 0), Vector3(0.92, 1.08, 1.0))
			k.sphere(hair, 0.112, Vector3(0, 0.78, -0.015), Vector3(1.0, 1.0, 1.0))
			k.sphere(white, 0.115, Vector3(0, 0.83, 0.0), Vector3(1.0, 0.55, 1.05))                       # косынка
			k.sphere(hair, 0.06, Vector3(0, 0.74, -0.12), Vector3(0.9, 1.3, 0.9))                          # хвост / пучок
		else:
			if kind != "": _uniform_torso(k, cloth, kind, 0.4 * float(p.get("build", 1.0)), 0.24 * float(p.get("build", 1.0)))
			else:
				k.box(cloth, Vector3(0.4, 0.58, 0.24), Vector3(0, 0.3, 0))
				k.box(vm, Vector3(0.43, 0.46, 0.26), Vector3(0, 0.32, 0))
				k.box(M.white, Vector3(0.44, 0.045, 0.27), Vector3(0, 0.2, 0)); k.box(M.white, Vector3(0.44, 0.045, 0.27), Vector3(0, 0.36, 0))
			k.cyl(skin, 0.05, 0.06, 0.08, Vector3(0, 0.63, 0))
			k.sphere(skin, 0.115, Vector3(0, 0.76, 0), Vector3(0.95, 1.05, 1.0))
			k.sphere(hm, 0.135, Vector3(0, 0.84, 0), Vector3(1.0, 0.72, 1.08))
			k.box(hm, Vector3(0.22, 0.02, 0.1), Vector3(0, 0.79, 0.15))
			if p.get("brows", false):   # чёрные прямые волосы из-под каски, тонкие брови
				var hm2 := StandardMaterial3D.new(); hm2.albedo_color = p.get("hair", Color(0.05, 0.05, 0.05))
				k.box(hm2, Vector3(0.2, 0.05, 0.04), Vector3(0, 0.79, -0.1)); k.box(hm2, Vector3(0.05, 0.012, 0.01), Vector3(-0.04, 0.785, 0.11)); k.box(hm2, Vector3(0.05, 0.012, 0.01), Vector3(0.04, 0.785, 0.11))
			if p.get("beard", false):   # борода
				var bm := StandardMaterial3D.new(); bm.albedo_color = Color(0.2, 0.14, 0.1); bm.roughness = 0.95
				k.sphere(bm, 0.095, Vector3(0, 0.69, 0.05), Vector3(1.0, 0.85, 0.75)); k.box(bm, Vector3(0.16, 0.025, 0.04), Vector3(0, 0.735, 0.105))
		k.build(torso)
		# руки: плечевой и локтевой шарниры
		for sx in [-1.0, 1.0]:
			var sh := Node3D.new(); sh.position = Vector3(sx * (0.225 if fem else 0.25), 0.55, 0); torso.add_child(sh)
			var up := _cap(cloth, 0.055, 0.32); up.position = Vector3(0, -0.15, 0); sh.add_child(up)
			var el := Node3D.new(); el.position = Vector3(0, -0.3, 0); sh.add_child(el)
			var fo := _cap(cloth, 0.05, 0.3); fo.position = Vector3(0, -0.14, 0); el.add_child(fo)
			if kind != "":
				el.add_child(_band(0.054, 0.04, Vector3(0, -0.1, 0), _refl()))                       # световозвращающая полоса на рукаве
				if kind == "itr": sh.add_child(_band(0.059, 0.04, Vector3(0, -0.12, 0), _refl())); el.add_child(_band(0.054, 0.035, Vector3(0, -0.25, 0), _col(Color(0.96, 0.76, 0.05))))   # вторая полоса и жёлтая манжета
			var hd := MeshInstance3D.new(); var sm := SphereMesh.new(); sm.radius = 0.05; sm.height = 0.1; sm.material = boots; hd.mesh = sm; hd.position = Vector3(0, -0.3, 0); el.add_child(hd)   # перчатка
			arms.append([sh, el])
		# ноги: тазобедренный и коленный шарниры, ботинки
		for sx in [-1.0, 1.0]:
			var hip := Node3D.new(); hip.position = Vector3(sx * (0.108 if fem else 0.1), 0.93, 0); add_child(hip)
			var th := _cap(cloth, 0.075, 0.48); th.position = Vector3(0, -0.22, 0); hip.add_child(th)
			var kn := Node3D.new(); kn.position = Vector3(0, -0.45, 0); hip.add_child(kn)
			var sn := _cap(cloth, 0.065, 0.46); sn.position = Vector3(0, -0.21, 0); kn.add_child(sn)
			if kind != "":
				kn.add_child(_band(0.069, 0.045, Vector3(0, -0.24, 0), _refl()))                    # полосы на брюках ниже колена
				if kind == "itr": kn.add_child(_band(0.069, 0.045, Vector3(0, -0.34, 0), _refl()))
			var ft := MeshInstance3D.new(); var fb := BoxMesh.new(); fb.size = Vector3(0.12, 0.09, 0.26); fb.material = boots; ft.mesh = fb; ft.position = Vector3(0, -0.44, 0.05); kn.add_child(ft)
			legs.append(hip); shins.append(kn)
		var nm := Label3D.new(); nm.text = "%s\n%s" % [G.staff.short(p), p.position]; nm.pixel_size = 0.003; nm.font_size = 48
		nm.billboard = BaseMaterial3D.BILLBOARD_ENABLED; nm.position = Vector3(0, 2.15, 0); nm.outline_size = 6; nm.visibility_range_end = 35.0; add_child(nm)
		if not p.get("female", false): torso.scale = Vector3(p.get("build", 1.0), 1.0, p.get("build", 1.0))   # телосложение
		scale = Vector3(1, p.get("height_k", 1.0), 1) * (1.0 + (p.get("height_k", 1.0) - 1.0) * 0.3)   # рост
	func hold(mesh: Mesh) -> void:
		if carry: carry.queue_free(); carry = null
		if mesh:
			carry = MeshInstance3D.new(); carry.mesh = mesh; carry.position = Vector3(0, 1.0, 0.32); add_child(carry)
	func _process(dt: float) -> void:
		t += dt * (7.0 if walking else 2.0)
		if walking:
			for i in 2:
				var ph := t + i * PI
				legs[i].rotation.x = sin(ph) * 0.5
				shins[i].rotation.x = maxf(0.0, -sin(ph + 0.6)) * 0.9          # колено сгибается при выносе ноги
				arms[i][0].rotation.x = -sin(ph) * 0.45                          # руки в противофазе ногам
				arms[i][1].rotation.x = -0.25 - maxf(0.0, sin(ph)) * 0.3
			torso.position.y = 0.95 + absf(sin(t)) * 0.025
		else:
			for i in 2:
				legs[i].rotation.x = lerpf(legs[i].rotation.x, 0.0, minf(1.0, dt * 6.0)); shins[i].rotation.x = lerpf(shins[i].rotation.x, 0.0, minf(1.0, dt * 6.0))
			if working:   # работа инструментом: руки перед собой, ритмичные движения
				arms[0][0].rotation.x = -1.1 + sin(t * 3.0) * 0.25; arms[1][0].rotation.x = -1.0 + sin(t * 3.0 + 0.8) * 0.2
				arms[0][1].rotation.x = -0.6; arms[1][1].rotation.x = -0.7
			else:
				for i in 2: arms[i][0].rotation.x = lerpf(arms[i][0].rotation.x, sin(t) * 0.03, minf(1.0, dt * 4.0)); arms[i][1].rotation.x = lerpf(arms[i][1].rotation.x, -0.12, minf(1.0, dt * 4.0))
			torso.position.y = 0.95 + sin(t) * 0.006                           # дыхание
	## Пешком к точке (1,3 м/с; с тележкой/грузом — 1,0 м/с)
	func walk_to(p: Vector3) -> void:
		var d := Vector2(p.x - position.x, p.z - position.z)
		if d.length() < 0.2: return
		rotation.y = atan2(d.x, d.y)
		walking = true
		var tw := create_tween()
		tw.tween_property(self, "position", p, d.length() / (1.0 if carry else 1.3))
		await tw.finished
		walking = false
	## Проход по цепочке точек (через ворота и двери — не сквозь стены)
	func walk_path(pts: Array) -> void:
		for p in pts: await walk_to(p)
	func work(sec: float) -> void:
		working = true
		await get_tree().create_timer(sec, false).timeout
		working = false
