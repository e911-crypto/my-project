class_name OutdoorToilet
extends Node3D
## Уличный туалетный модуль на промплощадке (6×2,4 м, утеплённый, с отоплением): две кабины М и Ж с дверями на петлях,
## табличками «СВОБОДНО / ЗАНЯТО», внутри — унитаз с бачком, держатель бумаги, крючок, умывальник с зеркалом и дозатором
## мыла, корзина, светильник, вентиляционная решётка, обогреватель. Крыльцо со ступенями, фонарь над входом.
## Работники смены подходят, открывают дверь, заходят и закрывают её (табличка — «ЗАНЯТО»), через несколько минут выходят;
## уборщица дважды в смену убирает кабины и пополняет расходники.

var doors: Array = []        # {pivot, busy, sign: Label3D, x}
var cleaner_busy := false
var _gy := 0.0
const CANDIDATES := [Vector3(118, 0, 128), Vector3(112, 0, 60), Vector3(176, 0, 128), Vector3(60, 0, 104), Vector3(150, 0, 140)]

func setup() -> void:
	var T = G.world.terrain; var R = G.world.roads
	var best := CANDIDATES[0]; var bd := -1.0
	for c in CANDIDATES:
		var dmin := 1e9
		for e in R.edges:
			for q in e.pts: dmin = minf(dmin, Vector2(q.x - c.x, q.z - c.z).length())
		var slope := absf(T.height_at(c.x - 4, c.z) - T.height_at(c.x + 4, c.z)) + absf(T.height_at(c.x, c.z - 3) - T.height_at(c.x, c.z + 3))
		var score := minf(dmin, 25.0) - slope * 6.0
		if score > bd: bd = score; best = c
	_gy = T.height_at(best.x, best.z)
	position = Vector3(best.x, _gy, best.z)
	print("ТУАЛЕТ ", best)
	_build()
	if G.world.args.has("toiletshow"): _show()
	_visitors()
	_cleaner()

func _build() -> void:
	var M := Kit.mats(); var k := Kit.new()
	var wall: Material = M.blue_light; var inn: Material = M.white
	k.box(M.grey, Vector3(6.4, 0.35, 2.8), Vector3(0, 0.0, 0))                                  # фундаментные блоки
	k.box(M.dark_grey, Vector3(6.0, 0.1, 2.4), Vector3(0, 0.22, 0))                              # пол
	k.box(M.steel_light, Vector3(5.9, 0.012, 2.3), Vector3(0, 0.276, 0))                         # покрытие пола (противоскользящее)
	k.box(wall, Vector3(6.0, 2.5, 0.08), Vector3(0, 1.5, -1.16))                                 # задняя стена
	for sx in [-1, 1]: k.box(wall, Vector3(0.08, 2.5, 2.4), Vector3(sx * 2.96, 1.5, 0))         # торцы
	k.box(inn, Vector3(0.06, 2.4, 2.3), Vector3(0, 1.48, 0))                                     # перегородка М/Ж
	# фасад с двумя дверными проёмами 0,8 × 2,0 (x = ±1,5)
	k.box(wall, Vector3(1.06, 2.5, 0.08), Vector3(-2.47, 1.5, 1.16)); k.box(wall, Vector3(1.06, 2.5, 0.08), Vector3(2.47, 1.5, 1.16))
	k.box(wall, Vector3(2.2, 2.5, 0.08), Vector3(0, 1.5, 1.16))
	for sx in [-1, 1]: k.box(wall, Vector3(0.82, 0.5, 0.08), Vector3(sx * 1.5, 2.5, 1.16))
	k.box(M.dark_grey, Vector3(6.3, 0.18, 2.7), Vector3(0, 2.84, 0))                             # кровля
	k.box(M.orange, Vector3(6.32, 0.06, 0.03), Vector3(0, 2.8, 1.36))                            # фасция
	for sx in [-1, 1]:
		var cx: float = sx * 1.5
		for dz in [-0.42, 0.42]: k.box(M.dark_grey, Vector3(0.05, 2.04, 0.1), Vector3(cx + dz, 1.27, 1.16))   # дверная коробка
		k.box(M.dark_grey, Vector3(0.9, 0.05, 0.1), Vector3(cx, 2.3, 1.16))
		k.box(M.grey, Vector3(1.0, 0.16, 0.45), Vector3(cx, 0.11, 1.42))                          # крыльцо-ступень
		k.box(M.steel, Vector3(1.0, 0.012, 0.45), Vector3(cx, 0.195, 1.42))
		# кабина: унитаз с бачком, сиденье, держатель бумаги, крючок, корзина, умывальник, зеркало, дозатор, обогреватель
		var ix: float = sx * 1.9
		k.cyl(inn, 0.17, 0.2, 0.36, Vector3(ix, 0.46, -0.72))
		k.cyl(inn, 0.21, 0.19, 0.06, Vector3(ix, 0.66, -0.68))
		k.cyl(M.black_paint, 0.2, 0.2, 0.02, Vector3(ix, 0.7, -0.68))
		k.box(inn, Vector3(0.42, 0.38, 0.16), Vector3(ix, 0.92, -1.02))
		k.box(M.steel, Vector3(0.06, 0.02, 0.03), Vector3(ix, 1.12, -1.0))
		k.cyl(M.steel, 0.012, 0.012, 0.14, Vector3(ix + sx * 0.5, 0.8, -0.65), Vector3(0, 0, PI / 2))
		k.cyl(inn, 0.055, 0.055, 0.11, Vector3(ix + sx * 0.5, 0.8, -0.65), Vector3(0, 0, PI / 2), 18)   # рулон бумаги
		k.cyl(M.steel, 0.012, 0.012, 0.1, Vector3(ix - sx * 0.45, 1.7, -1.1), Vector3(PI / 2, 0, 0))     # крючок
		k.cyl(M.dark_grey, 0.13, 0.11, 0.32, Vector3(ix + sx * 0.55, 0.43, -0.25))                       # корзина
		var wb: float = sx * 0.35
		k.box(inn, Vector3(0.45, 0.14, 0.35), Vector3(wb, 0.9, -0.95))                                  # умывальник
		k.cyl(M.chrome, 0.015, 0.015, 0.18, Vector3(wb, 1.04, -1.08))
		k.box(M.glass, Vector3(0.45, 0.6, 0.01), Vector3(wb, 1.55, -1.11))                              # зеркало
		k.box(M.white, Vector3(0.1, 0.18, 0.08), Vector3(wb + sx * 0.32, 1.25, -1.08))                  # дозатор мыла
		k.box(M.white, Vector3(0.28, 0.34, 0.1), Vector3(wb + sx * 0.32, 1.65, -1.07))                  # бумажные полотенца
		k.box(M.white, Vector3(0.6, 0.4, 0.08), Vector3(ix + sx * 0.95, 0.6, 0.6), Vector3(0, PI / 2, 0))   # конвектор отопления
		for i in 5: k.box(M.dark_grey, Vector3(0.3, 0.02, 0.02), Vector3(ix, 2.2 + i * 0.04, -1.11))   # решётка вытяжки
		k.box(M.light, Vector3(0.5, 0.03, 0.2), Vector3(sx * 1.4, 2.56, -0.2))                          # светильник
		k.box(M.light, Vector3(0.18, 0.08, 0.1), Vector3(cx, 2.65, 1.25))                               # фонарь над входом
	var mi := k.build(self)
	# свет в кабинах и над входом
	for sx in [-1, 1]:
		var L := OmniLight3D.new(); L.light_energy = 0.8; L.omni_range = 3.5; L.shadow_enabled = false; add_child(L); L.position = Vector3(sx * 1.4, 2.4, -0.2)
		var L2 := OmniLight3D.new(); L2.light_energy = 1.2; L2.omni_range = 7.0; L2.light_color = Color(1, 0.92, 0.8); add_child(L2); L2.position = Vector3(sx * 1.5, 2.55, 1.5)
	# столкновения (стены — для пешехода)
	var sb := StaticBody3D.new(); sb.collision_layer = 2; sb.collision_mask = 0; add_child(sb)
	for b in [[Vector3(6.0, 2.5, 0.08), Vector3(0, 1.5, -1.16)], [Vector3(0.08, 2.5, 2.4), Vector3(-2.96, 1.5, 0)], [Vector3(0.08, 2.5, 2.4), Vector3(2.96, 1.5, 0)], [Vector3(0.06, 2.4, 2.3), Vector3(0, 1.48, 0)],
			[Vector3(1.06, 2.5, 0.08), Vector3(-2.47, 1.5, 1.16)], [Vector3(1.06, 2.5, 0.08), Vector3(2.47, 1.5, 1.16)], [Vector3(2.2, 2.5, 0.08), Vector3(0, 1.5, 1.16)], [Vector3(6.0, 0.3, 2.4), Vector3(0, 0.12, 0)]]:
		var cs := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = b[0]; cs.shape = bs; cs.position = b[1]; sb.add_child(cs)
	# двери на петлях и таблички
	for sx in [-1, 1]:
		var cx: float = sx * 1.5
		var pv := Node3D.new(); add_child(pv); pv.position = Vector3(cx - 0.39, 0.28, 1.19)
		var dk := Kit.new(); dk.box(Kit.mats().white, Vector3(0.78, 1.98, 0.045), Vector3(0.39, 0.99, 0)); dk.box(Kit.mats().steel, Vector3(0.03, 0.14, 0.05), Vector3(0.7, 1.0, 0.03))
		pv.add_child(dk.build())
		var plate := Kit.plate("М" if sx < 0 else "Ж", 0.32, 0.32, Color(0.1, 0.38, 0.78), Color.WHITE); add_child(plate); plate.position = Vector3(cx, 2.45, 1.21)
		var st := Label3D.new(); st.text = "СВОБОДНО"; st.font_size = 40; st.pixel_size = 0.004; st.modulate = Color(0.2, 0.85, 0.3); st.outline_size = 6
		add_child(st); st.position = Vector3(cx + sign(cx) * 0.78, 1.7, 1.215)      # на стене рядом с проёмом (не на полотне двери)
		doors.append({"pivot": pv, "busy": false, "sign": st, "x": cx})
	var wc := Kit.plate("WC · ТУАЛЕТ", 1.2, 0.3, Color(0.1, 0.38, 0.78), Color.WHITE); add_child(wc); wc.position = Vector3(0, 2.45, 1.21)

## Отладка для снимков (--toiletshow): кабина Ж открыта (видно интерьер), к кабине М подходит работник
func _show() -> void:
	doors[1].pivot.rotation.y = -1.7
	var si: Dictionary = G.shift_info()
	var pool: Array = G.staff.people.filter(func(q): return q.crew == si.crew and not q.get("female", false) and q.dept != "canteen")
	if pool.is_empty(): return
	var w = Warehouse.Worker.new(pool[0], Color(1.0, 0.45, 0.0), Color(1.0, 0.85, 0.1)); G.world.add_child(w)
	w.position = _w(doors[0].x, 2.4); w.rotation.y = PI      # лицом к двери
	if G.world.args.has("nolabels"):
		for lb in w.find_children("*", "Label3D", true, false): lb.visible = false

func _door(d: Dictionary, open: bool) -> void:
	var tw := create_tween(); tw.tween_property(d.pivot, "rotation:y", -1.7 if open else 0.0, 0.9).set_trans(Tween.TRANS_SINE)
	await tw.finished

func _set_busy(d: Dictionary, on: bool) -> void:
	d.busy = on; d.sign.text = "ЗАНЯТО" if on else "СВОБОДНО"; d.sign.modulate = Color(0.95, 0.25, 0.2) if on else Color(0.2, 0.85, 0.3)

func _w(lx: float, lz: float) -> Vector3: return global_transform * Vector3(lx, 0.28, lz)

## Посещения: работник дежурной бригады подходит, открывает, заходит, закрывает; выходит через 2–5 минут
func _visitors() -> void:
	await get_tree().create_timer(randf_range(60.0, 600.0), false).timeout
	while is_inside_tree():
		var si: Dictionary = G.shift_info()
		var pool: Array = G.staff.people.filter(func(q): return q.crew == si.crew and q.dept != "canteen" and not str(q.position).begins_with("Горный диспетчер"))
		var free := doors.filter(func(d): return not d.busy)
		if not pool.is_empty() and not free.is_empty():
			var p: Dictionary = pool[randi() % pool.size()]
			var d: Dictionary = doors[0] if (not p.get("female", false) and not doors[0].busy) else (doors[1] if p.get("female", false) and not doors[1].busy else {})
			if not d.is_empty(): _visit(p, d)
		await get_tree().create_timer(randf_range(600.0, 1800.0), false).timeout

func _visit(p: Dictionary, d: Dictionary) -> void:
	_set_busy(d, true)
	var w = Warehouse.Worker.new(p, Color(1.0, 0.45, 0.0), Color(1.0, 0.85, 0.1)); G.world.add_child(w)
	w.position = _w(d.x + randf_range(-6, 6), 14.0)
	await w.walk_to(_w(d.x, 2.0))
	await _door(d, true)
	await w.walk_to(_w(d.x, 0.6)); w.visible = false                   # зашёл
	await _door(d, false)
	await get_tree().create_timer(randf_range(120.0, 300.0), false).timeout
	await _door(d, true); w.visible = true; w.rotation.y = 0.0
	await w.walk_to(_w(d.x, 2.0)); await _door(d, false)
	_set_busy(d, false)
	await w.walk_to(_w(d.x + randf_range(-8, 8), 16.0))
	w.queue_free()

## Уборка: уборщица дважды в смену — ведро, швабра, пополнение бумаги и мыла
func _cleaner() -> void:
	while is_inside_tree():
		await get_tree().create_timer(3600.0, false).timeout
		var h := G.hour_f()
		if not ((h >= 10.0 and h < 11.0) or (h >= 16.0 and h < 17.0)): continue
		var cl: Array = G.staff.people.filter(func(q): return str(q.position).begins_with("Уборщица"))
		if cl.is_empty(): continue
		var w = Warehouse.Worker.new(cl[0], Color(0.3, 0.55, 0.8), Color(0.3, 0.55, 0.8)); G.world.add_child(w)
		w.position = _w(0, 14.0)
		for d in doors:
			while d.busy: await get_tree().create_timer(30.0, false).timeout
			_set_busy(d, true); d.sign.text = "УБОРКА"; d.sign.modulate = Color(1, 0.75, 0.1)
			await w.walk_to(_w(d.x, 2.0)); await _door(d, true)
			await w.walk_to(_w(d.x, 0.4)); await w.work(240.0)             # моет пол и сантехнику, пополняет бумагу и мыло
			await w.walk_to(_w(d.x, 2.0)); await _door(d, false); _set_busy(d, false)
		await w.walk_to(_w(0, 16.0)); w.queue_free()
