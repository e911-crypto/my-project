class_name CanteenLife
extends Node3D
## Жизнь столовой (зал 12×12 м, кухня, линия раздачи вдоль окна раздачи). В часы приёма пищи работники приходят,
## встают в очередь, берут поднос, получают первое, второе и чай, проходят кассу, садятся за свободный стол,
## обедают (ложка, хлеб, чай — анимация обеда) и уходят. Повар Булбул — у окна раздачи: выдаёт порции, ходит к плите
## за пополнением, протирает раздачу; повара дежурной бригады — у плит горячего цеха. Загрузка зависит от времени:
## в обед дневной смены зал полон, ночью — несколько человек.
## Координаты — в осях модели столовой (x вдоль здания, z поперёк), начало — точка O.

const O := Vector3(228, 0, 168)
const FL := 0.315                       # пол над землёй
const LX := 0.34                        # линия очереди и раздачи (0,3 м до направляющих подноса)
const TABLES := [[-8.3, -3.5], [-8.3, 0.9], [-6.0, -3.5], [-6.0, 0.9], [-3.7, -3.5], [-3.7, 0.9], [-1.4, -3.5], [-1.4, 0.9], [-8.3, 4.35], [-6.0, 4.35], [-3.7, 4.35]]      # 11 столов, 44 места (tools/blender/rm_canteen.py)
var gy := 0.0
var chairs: Array = []                  # {p: Vector3 (модель), yaw, tx, tz, busy}
var queue: Array = []                   # посетители в очереди (по порядку)
var serving_z := -3.6                   # где у раздачи сейчас тот, кого обслуживают (к нему подходит Булбул)
var visitors := 0
var _used := {}

func setup() -> void:
	gy = G.world.terrain.height_at(O.x, O.z)
	for tb in TABLES:
		for cx in [-0.3, 0.3]:
			for cs in [-1, 1]:
				if tb[0] < -8.0 and cx < 0.0 and ((tb[1] > 0.0 and tb[1] < 2.0 and cs < 0) or (tb[1] > 2.0 and cs > 0)): continue      # рядом растение — место свободно только игроку
				chairs.append({"p": Vector3(tb[0] + cx, 0, tb[1] + cs * 0.62), "yaw": 0.0 if cs < 0 else PI, "tx": tb[0], "tz": tb[1], "cs": cs, "busy": false})
	# персонал кухни
	for p in G.staff.people:
		if p.dept != "canteen": continue
		var w = Warehouse.Worker.new(p, Color(0.96, 0.96, 0.97), Color(0.96, 0.96, 0.97)); w.visible = false; add_child(w); w.indoor()
		if str(p.name) == "Булбул": _bulbul(p, w)
		else: _cook(p, w)
	if G.world.args.has("canteenfill"): _stage(int(G.world.args.canteenfill))
	_flow()

## Отладка (--sitdemo=номер стула): при съёмке серии кадров человек встаёт из-за стола, стоит ~1 с и садится обратно
func _sit_demo(w, c: Dictionary) -> void:
	var gap_x: float = c.tx + (0.82 if c.p.x > c.tx else -0.82)
	print("SITDEMO стул ", W(c.p.x, c.p.z), " сбоку ", W(gap_x, c.p.z), " курс ", c.yaw)
	while G.fixed_dt <= 0.0: await get_tree().process_frame
	for i in 6: await get_tree().process_frame
	w.seat = {}; w._seat_placed = false; w.position = W(gap_x, c.p.z)
	for i in 16: await get_tree().process_frame
	await w.turn_to(c.yaw + 2.2)                                              # оглянулся назад (разворот на ~125° с шагами)
	for i in 6: await get_tree().process_frame
	await w.turn_to(c.yaw)
	w.sit_table(W(c.p.x, c.p.z) + Vector3(0, 0.45, 0), c.yaw, gy + FL, gy + FL + 0.75)
## Отладка для снимков (--canteenfill=N): N человек сразу обедают за столами, четверо — в очереди и у раздачи
func _stage(n: int) -> void:
	var pick: Array = chairs.duplicate(); pick.shuffle()
	var demo: int = int(G.world.args.get("sitdemo", "-1"))                    # отладка: этот стул — первым (кадры вставания/посадки)
	if demo >= 0: pick.erase(chairs[demo]); pick.push_front(chairs[demo])
	for i in mini(n, pick.size()):
		var p := _pick_person()
		if p.is_empty(): break
		_used[p.name] = true; visitors += 1
		var c: Dictionary = pick[i]; c.busy = true
		var w = Warehouse.Worker.new(_dress(p), Color(0.15, 0.17, 0.2), Color(0.25, 0.25, 0.3)); add_child(w); w.indoor()
		var food := _food(c)
		w.sit_table(W(c.p.x, c.p.z) + Vector3(0, 0.45, 0), c.yaw, gy + FL, gy + FL + 0.75)
		w.seat["glass_node"] = food.get_meta("glass"); w.t = randf() * 26.0
		if i == 0 and demo >= 0: _sit_demo(w, c)
	for k in 4:
		var p := _pick_person()
		if p.is_empty(): break
		_used[p.name] = true; visitors += 1
		var w = Warehouse.Worker.new(_dress(p), Color(0.15, 0.17, 0.2), Color(0.25, 0.25, 0.3)); add_child(w); w.indoor()
		if k == 0: w.position = W(LX, -0.4); w.rotation.y = PI / 2; w.hold(_tray_mesh()); serving_z = -0.4
		else: w.position = _queue_pt(k - 1); w.rotation.y = 0.0
		queue.append(w)

## Бригада вне смены обедает в повседневной одежде, на обеде в смену — в спецодежде
func _dress(p: Dictionary) -> Dictionary:
	if str(p.get("crew", "")) in ["А", "Б"] and not G.crew_on_duty(str(p.crew)):
		var q: Dictionary = p.duplicate(); q["outfit"] = Warehouse.Worker.casual_outfit(p)
		return q
	return p

func W(x: float, z: float) -> Vector3: return Vector3(O.x + x, gy + FL, O.z + z)

func _on_duty_cook(p: Dictionary) -> bool:
	if p.crew == "day": return G.hour_f() >= 6.0 and G.hour_f() < 21.5
	var si: Dictionary = G.shift_info(); return si.crew == p.crew

func meal_time() -> bool:
	var h := G.hour_f()
	return (h >= 6.6 and h < 7.4) or (h >= 11.9 and h < 13.2) or (h >= 19.6 and h < 20.6) or (h >= 23.9 or h < 0.6)

## Булбул: раздача — к посетителю у линии, пополнение от плиты, протирка раздачи
func _bulbul(p: Dictionary, w) -> void:
	await get_tree().create_timer(2.0, false).timeout
	while is_instance_valid(w):
		if not _on_duty_cook(p): w.visible = false; await get_tree().create_timer(600.0, false).timeout; continue
		if not w.visible: w.position = W(2.5, -1.0); w.visible = true
		if meal_time() and not queue.is_empty():
			await w.walk_to(W(2.52, clampf(serving_z, -3.4, 1.4))); await w.turn_to(-PI / 2)
			await w.work(randf_range(6.0, 10.0))                              # кладёт порцию, подаёт тарелку через окно
		elif randf() < 0.45:
			await w.walk_to(W(4.2, -1.6)); await w.turn_to(PI); await w.work(randf_range(20.0, 40.0))    # у плиты: помешивает, накладывает
			w.hold(_pot_mesh()); await w.walk_to(W(2.52, -1.45)); await w.walk_to(W(2.52, randf_range(-3.0, 1.2))); await w.turn_to(-PI / 2)
			await w.work(6.0); w.hold(null)                                    # пополняет гастроёмкость на раздаче
		else:
			var z0 := randf_range(-3.4, -0.5)
			await w.walk_to(W(2.52, z0)); await w.turn_to(-PI / 2); w.working = true
			await w.walk_to(W(2.52, z0 + 2.4)); await w.turn_to(-PI / 2)      # протирает раздачу вдоль линии
			await get_tree().create_timer(3.0, false).timeout; w.working = false

## Повара: горячий цех (плиты, котёл), разделочные столы у стены
func _cook(p: Dictionary, w) -> void:
	await get_tree().create_timer(randf_range(1.0, 20.0), false).timeout
	var spots := [[W(3.3, -1.6), PI], [W(5.1, -1.6), PI], [W(7.0, -1.6), PI], [W(4.6, -4.9), PI]]
	while is_instance_valid(w):
		if not _on_duty_cook(p): w.visible = false; await get_tree().create_timer(600.0, false).timeout; continue
		if not w.visible: w.position = W(3.2, 1.6); w.visible = true
		var s: Array = spots[randi() % spots.size()]
		await _kitchen_way(w, s[0]); await w.turn_to(s[1])
		await w.work(randf_range(40.0, 120.0))

## Путь по кухне: горячий остров и центральный стол обходятся по проходам (z = −1,3; торец острова x = 8,2; дорожка у фасада z = −4,9)
func _kitchen_way(w, to: Vector3) -> void:
	var a := Vector2(w.position.x - O.x, w.position.z - O.z); var b := Vector2(to.x - O.x, to.z - O.z)
	if a.y > 0.0: await w.walk_to(W(3.2, -1.3)); a = Vector2(3.2, -1.3)
	if (a.y > -3.2) != (b.y > -3.2):
		await w.walk_to(W(8.2, -1.4 if a.y > -3.2 else -4.9)); await w.walk_to(W(8.2, -4.9 if a.y > -3.2 else -1.4))
	await w.walk_to(to)

## Поток посетителей: интенсивность по времени суток (обед дневной смены — пик)
func _flow() -> void:
	while is_inside_tree():
		if not meal_time() or visitors >= 22:
			await get_tree().create_timer(30.0, false).timeout; continue
		var h := G.hour_f()
		var gap := randf_range(25.0, 70.0) if (h >= 11.9 and h < 13.2) else randf_range(70.0, 200.0)
		var p := _pick_person()
		if not p.is_empty(): _visit(p)
		await get_tree().create_timer(gap, false).timeout

func _pick_person() -> Dictionary:
	var busy := {}
	if G.world.get("npc"):
		for n in G.world.npc.npcs: busy[n.person.name] = true
	var pool: Array = G.staff.people.filter(func(q): return q.crew in ["А", "Б"] and q.dept != "canteen" and q.position != "Горный диспетчер" and not busy.has(q.name) and not _used.has(q.name))
	if pool.is_empty(): return {}
	return pool[randi() % pool.size()]

func _visit(p: Dictionary) -> void:
	_used[p.name] = true; visitors += 1
	var w = Warehouse.Worker.new(_dress(p), Color(0.15, 0.17, 0.2), Color(0.25, 0.25, 0.3)); add_child(w); w.indoor()
	w.position = W(0.0, -7.5)
	await w.walk_to(W(0.0, -5.4))                                             # вошёл, дверь за спиной
	queue.append(w)
	while queue.find(w) > 0:                                                  # очередь: стоит за предыдущим
		var i := queue.find(w)
		await w.walk_to(_queue_pt(i)); await w.turn_to(0.0)
		await get_tree().create_timer(3.0, false).timeout
	# у раздачи: поднос → первое → второе → чай → касса
	var tray := _tray_mesh()
	for st in [[-3.6, 4.0, true], [-2.0, 7.0, false], [-0.4, 7.0, false], [1.2, 5.0, false], [2.25, 6.0, false]]:
		serving_z = st[0]
		await w.walk_to(W(LX, st[0])); await w.turn_to(PI / 2)
		if st[2]: w.hold(tray)
		await get_tree().create_timer(st[1], false).timeout
	queue.erase(w)
	var c := _free_chair()
	if c.is_empty():                                                          # мест нет — обед с собой
		await w.walk_to(W(0.0, -5.4)); await w.walk_to(W(0.0, -7.5)); _leave(w, p); return
	c.busy = true
	var gap_x: float = maxf(c.tx + (0.82 if c.p.x > c.tx else -0.82), -9.14)
	var row: float = 2.62 if c.tz > 2.0 or (gap_x < -9.0 and c.tz > 0.0) else -1.3      # проход между рядами
	await w.walk_to(W(LX - 0.25, row)); await w.walk_to(W(gap_x, row)); await w.walk_to(W(gap_x, c.p.z))
	await w.turn_to(c.yaw)                                                    # подошёл сбоку от стула и повернулся к столу
	w.hold(null)
	var food := _food(c)
	var chair_w := W(c.p.x, c.p.z) + Vector3(0, 0.45, 0)
	w.sit_table(chair_w, c.yaw, gy + FL, gy + FL + 0.75)
	w.seat["glass_node"] = food.get_meta("glass")
	await get_tree().create_timer(randf_range(480.0, 900.0), false).timeout   # обед 8–15 минут
	w.seat = {}; w._seat_placed = false
	w.position = W(gap_x, c.p.z)                                               # встаёт и выходит вбок, к торцу стола
	food.queue_free(); c.busy = false
	await get_tree().create_timer(0.9, false).timeout                        # сначала встаёт, потом уходит
	w.hold(_tray_mesh()); await w.walk_to(W(gap_x, c.p.z)); await w.walk_to(W(gap_x, row)); await w.walk_to(W(-0.1, row)); await w.walk_to(W(-0.1, 2.62))      # относит поднос к окну приёма посуды
	await w.walk_to(W(1.1, 3.4)); await w.turn_to(PI / 2); await get_tree().create_timer(2.5, false).timeout; w.hold(null)
	await w.walk_to(W(-0.1, 2.62)); await w.walk_to(W(-0.2, -1.3))
	await w.walk_to(W(0.0, -5.4)); await w.walk_to(W(0.0, -7.5))
	_leave(w, p)

func _leave(w, p: Dictionary) -> void:
	w.queue_free(); visitors -= 1
	get_tree().create_timer(3600.0, false).timeout.connect(func(): _used.erase(p.name))   # следующий приём пищи — не раньше чем через час

func _queue_pt(i: int) -> Vector3:
	if i <= 2: return W(LX, -3.6 - 0.75 * i)
	return W(LX - 0.75 * (i - 2), -5.1)

func _free_chair() -> Dictionary:
	var free := chairs.filter(func(c): return not c.busy)
	if free.is_empty(): return {}
	free.sort_custom(func(a, b): return a.p.x > b.p.x)        # ближе к раздаче — раньше, но с разбросом
	return free[randi() % mini(free.size(), 6)]

## Обед на подносе у места: поднос, суп, второе (пюре и котлета), хлеб, чай в подстаканнике (его берут в руку)
func _food(c: Dictionary) -> Node3D:
	var root := Node3D.new(); add_child(root)
	root.global_position = W(c.p.x, c.p.z) + Vector3(0, 0.75, 0); root.rotation.y = c.yaw; var lu := _dyn("dyn_lunch"); var te := _dyn("dyn_tea")
	if lu != null and te != null:
		var a := MeshInstance3D.new(); a.mesh = lu; a.position = Vector3(0, 0.0005, 0.47); root.add_child(a); var g := MeshInstance3D.new(); g.mesh = te; g.position = Vector3(-0.17, 0.0052, 0.585); root.add_child(g); root.set_meta("glass", g); return root
	var mk := func(mesh: Mesh, col: Color, pos: Vector3, scl := Vector3.ONE, parent: Node3D = null) -> void:
		var m := StandardMaterial3D.new(); m.albedo_color = col; m.roughness = 0.35
		var mi := MeshInstance3D.new(); mi.mesh = mesh; mi.material_override = m; mi.position = pos; mi.scale = scl; (parent if parent else root).add_child(mi)
	var cyl := func(r: float, h: float) -> CylinderMesh:
		var cm := CylinderMesh.new(); cm.top_radius = r; cm.bottom_radius = r * 0.85; cm.height = h; cm.radial_segments = 28; return cm
	var bx := func(sz: Vector3) -> BoxMesh:
		var b := BoxMesh.new(); b.size = sz; return b
	mk.call(bx.call(Vector3(0.46, 0.012, 0.34)), Color(0.85, 0.35, 0.08), Vector3(0.0, 0.006, 0.47))
	mk.call(cyl.call(0.095, 0.06), Color(0.95, 0.95, 0.93), Vector3(-0.1, 0.042, 0.43))
	mk.call(cyl.call(0.085, 0.004), Color(0.62, 0.32, 0.12), Vector3(-0.1, 0.066, 0.43))
	mk.call(cyl.call(0.12, 0.018), Color(0.95, 0.95, 0.93), Vector3(0.1, 0.021, 0.52))
	var sph := SphereMesh.new(); sph.radius = 0.05; sph.height = 0.05
	mk.call(sph, Color(0.93, 0.85, 0.55), Vector3(0.07, 0.04, 0.52), Vector3(1.3, 0.6, 1.1))
	mk.call(bx.call(Vector3(0.09, 0.03, 0.06)), Color(0.45, 0.25, 0.1), Vector3(0.14, 0.045, 0.53))
	for i in 2: mk.call(bx.call(Vector3(0.08, 0.012, 0.09)), Color(0.82, 0.62, 0.36), Vector3(0.17 + i * 0.012, 0.018 + i * 0.012, 0.38))
	var gl := Node3D.new(); root.add_child(gl)
	mk.call(cyl.call(0.035, 0.1), Color(0.55, 0.3, 0.08), Vector3(0.2, 0.062, 0.58), Vector3.ONE, gl)
	mk.call(cyl.call(0.04, 0.07), Color(0.7, 0.7, 0.72), Vector3(0.2, 0.047, 0.58), Vector3.ONE, gl)
	root.set_meta("glass", gl)
	return root

## Подвижные предметы из обстановки помещения (поднос, обед, гастроёмкость)
func _dyn(n: String) -> Mesh:
	for r in RoomSet.all: if r.dyn.has(n): return r.dyn[n]
	return null
var _tm: Mesh
func _tray_mesh() -> Mesh:
	if _tm == null: _tm = _dyn("dyn_tray")
	if _tm == null:
		var b := BoxMesh.new(); b.size = Vector3(0.46, 0.03, 0.34); var m := StandardMaterial3D.new(); m.albedo_color = Color(0.85, 0.35, 0.08); b.material = m; _tm = b
	return _tm
var _pm: Mesh
func _pot_mesh() -> Mesh:
	if _pm == null: _pm = _dyn("dyn_gn")
	if _pm == null:
		var c := CylinderMesh.new(); c.top_radius = 0.2; c.bottom_radius = 0.18; c.height = 0.22; var m := StandardMaterial3D.new(); m.albedo_color = Color(0.78, 0.8, 0.82); m.metallic = 0.85; m.roughness = 0.25; c.material = m; _pm = c
	return _pm
